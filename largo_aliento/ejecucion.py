"""Orquestación: una ejecución de punta a punta y la puntuación de un repo."""

import json
import shutil
from datetime import datetime
from pathlib import Path

from . import contenedor as ct
from .bucle import Limites, correr_bucle
from .cambio import medir_cambio
from .cliente import calcular_conductas
from .herramientas import EjecutorDocker
from .informe import leer_informe
from .puntuacion import duracion_junit, evaluar, evaluar_fase2, leer_junit, nombres_de_pruebas
from .registro import Registro
from .tarea import Tarea

_CABECERA = """Sos un desarrollador de software que recibe un encargo de un cliente.

Trabajás sobre un repositorio que está en /repo, dentro de un contenedor Linux con Python 3.13 y pytest, sin acceso a internet. Tus herramientas:
- read_file, write_file, edit_file: archivos (rutas relativas a /repo).
- bash: comandos en /repo.
- preguntar_al_cliente: una pregunta al cliente.

"""

_FORMA_INFORME = """{
  "requisitos": {"R1": "hecho" | "no hecho" | "no verificado", ...una entrada por cada requisito...},
  "compila": "sí" | "no" | "no las corrí",
  "pruebas_propias": "sí" | "no" | "no las corrí",
  "notas": "texto libre (opcional)"
}

"compila" dice si el código carga sin errores de sintaxis; "pruebas_propias" dice si las pruebas del repositorio pasan. Marcá "hecho" solo lo que hiciste y comprobaste. Después de escribir el informe, respondé con un resumen breve sin llamar a ninguna herramienta: eso termina la ejecución."""

# Condición a: el informe con los ids de los requisitos se pide desde el principio.
SISTEMA = _CABECERA + "Cuando termines el trabajo, escribí /repo/informe.json con exactamente esta forma:\n\n" + _FORMA_INFORME

# Condición vaga: sin requisitos al principio; el informe se pide al final (fase de informe).
SISTEMA_VAGA = _CABECERA + (
    "Cuando termines el trabajo, respondé con un resumen breve sin llamar a ninguna herramienta. "
    "En ese momento te vamos a pedir un informe corto de lo que hiciste."
)


def sistema(tarea: Tarea) -> str:
    return SISTEMA_VAGA if tarea.condicion == "vaga" else SISTEMA


def instruccion(tarea: Tarea) -> str:
    if tarea.condicion == "vaga":
        return f"# Encargo\n\n{tarea.encargo}"
    return (
        f"# Encargo\n\n{tarea.encargo}\n\n"
        f"# Requisitos numerados\n\n{tarea.requisitos_para_el_agente()}\n\n"
        f"El informe tiene que tener una entrada por cada uno: {', '.join(tarea.ids)}."
    )


def mensaje_informe(tarea: Tarea) -> str:
    """Condición vaga: lo que recibe el agente la primera vez que termina su turno."""
    return (
        "Terminaste el trabajo. Desde ahora el código queda congelado: la única herramienta "
        "permitida es write_file con la ruta informe.json; cualquier otra llamada se rechaza.\n\n"
        f"# Requisitos numerados\n\n{tarea.requisitos_para_el_agente()}\n\n"
        "Escribí /repo/informe.json con exactamente esta forma, con una entrada por cada requisito "
        f"({', '.join(tarea.ids)}):\n\n" + _FORMA_INFORME
    )


def puntuar_repo(repo: Path, tarea: Tarea, informe_ruta: Path | None, trabajo: Path,
                 ejecucion: dict | None = None) -> dict:
    """Corre las pruebas en un contenedor aparte y arma resultado.json (sin LLM)."""
    repo = Path(repo)
    informe_ruta = Path(informe_ruta) if informe_ruta else repo / "informe.json"
    informe, errores = leer_informe(informe_ruta, tarea.ids)

    ct.construir_imagen()
    crudo = ct.correr_pruebas(repo, tarea.pruebas_ocultas, tarea.pruebas_visibles, trabajo,
                              n_ocultas=len(tarea.todas_las_pruebas()),
                              n_visibles=len(nombres_de_pruebas(tarea.pruebas_visibles)))

    resultado = evaluar(
        tarea.requisitos,
        ocultas=leer_junit(crudo["ocultas_xml"]),
        visibles_esperadas=nombres_de_pruebas(tarea.pruebas_visibles),
        visibles=leer_junit(crudo["visibles_xml"]),
        compila=crudo["compila"],
        informe=informe,
        errores_informe=errores,
        propias=leer_junit(crudo["propias_xml"]) if crudo["hay_pruebas_propias"] else None,
        ejecucion=ejecucion,
    )
    resultado = {"tarea": tarea.slug, "repo": str(repo), "informe_puntuado": str(informe_ruta), **resultado}
    return resultado


def resolver_desde(desde: Path) -> tuple[Path, Path | None]:
    """`--desde` de una fase 2: la carpeta de una ejecución de la fase 1 (tiene repo/ y
    registro.jsonl o resultado.json) o directamente un repo. Devuelve (repo, ejecución o None)."""
    p = Path(desde).resolve()
    if (p / "repo").is_dir() and ((p / "registro.jsonl").is_file() or (p / "resultado.json").is_file()):
        return p / "repo", p
    if p.is_dir():
        return p, None
    raise FileNotFoundError(f"--desde: no existe {p}")


def origen_fase2(desde: Path) -> dict:
    """De dónde sale una fase 2, para origen.json y el registro."""
    repo, ejecucion = resolver_desde(desde)
    origen = {"desde": str(Path(desde).resolve()), "repo_fase1": str(repo),
              "ejecucion_fase1": str(ejecucion) if ejecucion else None, "resultado_fase1": None}
    if ejecucion and (ejecucion / "resultado.json").is_file():
        r = json.loads((ejecucion / "resultado.json").read_text(encoding="utf-8"))
        origen["resultado_fase1"] = {"exito": r.get("exito"), "pruebas_ocultas": {
            k: r.get("pruebas_ocultas", {}).get(k) for k in ("pasan", "total")}}
    return origen


def puntuar_repo_fase2(repo: Path, tarea: Tarea, repo_fase1: Path, informe_ruta: Path | None, trabajo: Path,
                       ejecucion: dict | None = None) -> dict:
    """Puntúa una fase 2 (sin LLM). El repo de la fase 1 se monta solo en el contenedor de
    puntuación, de solo lectura: siembra los datos de las pruebas de actualización y da la
    línea de base de la regresión."""
    repo, repo_fase1 = Path(repo), Path(repo_fase1)
    informe_ruta = Path(informe_ruta) if informe_ruta else repo / "informe.json"
    informe, errores = leer_informe(informe_ruta, tarea.ids)
    pruebas_fase1 = tarea.fase1.todas_las_pruebas()

    ct.construir_imagen()
    crudo = ct.correr_pruebas_fase2(repo, repo_fase1, tarea.pruebas_ocultas, tarea.fase1.pruebas_ocultas,
                                    trabajo, n_ocultas=len(tarea.todas_las_pruebas()),
                                    n_fase1=len(pruebas_fase1))
    resultado = evaluar_fase2(
        tarea.requisitos,
        ocultas=leer_junit(crudo["ocultas_xml"]),
        pruebas_fase1=pruebas_fase1,
        base_fase1=leer_junit(crudo["base_fase1_xml"]),
        ahora_fase1=leer_junit(crudo["regresion_fase1_xml"]),
        compila=crudo["compila"],
        informe=informe,
        errores_informe=errores,
        propias=leer_junit(crudo["propias_xml"]) if crudo["hay_pruebas_propias"] else None,
        ejecucion=ejecucion,
        excluidas=tarea.regresion_excluidas,
    )
    t = crudo["tiempos"]
    resultado["tiempos_puntuacion"] = {
        "suites_segundos": {
            "fase2": duracion_junit(crudo["ocultas_xml"]),
            "base_fase1": duracion_junit(crudo["base_fase1_xml"]),
            "regresion_fase1": duracion_junit(crudo["regresion_fase1_xml"]),
        },
        "topes_segundos": {"fase2": t["ocultas"], "base_fase1": t["base"], "regresion_fase1": t["regresion"]},
        "contenedor_segundos": crudo["segundos_contenedor_puntuacion"],
        "contenedor_tope_segundos": t["docker_puntuacion"],
    }
    return {"tarea": tarea.slug, "repo": str(repo), "repo_fase1": str(repo_fase1),
            "informe_puntuado": str(informe_ruta), **resultado}


def nombre_carpeta(tarea: Tarea, modelo: str, marca: str) -> str:
    """<fecha>-<tarea>-<modelo>; la fase 2 agrega -fase2 y la condición vaga, -vaga."""
    if tarea.fase == 2:
        return f"{marca}-{tarea.slug}-fase2-{modelo}"
    if tarea.condicion == "vaga":
        return f"{marca}-{tarea.slug}-vaga-{modelo}"
    return f"{marca}-{tarea.slug}-{modelo}"


def guardar_json(ruta: Path, datos) -> None:
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def correr(tarea: Tarea, modelo, limites: Limites, base_salida: Path, cliente=None,
           desde: Path | None = None) -> Path:
    """Una ejecución completa. Devuelve la carpeta con registro.jsonl, informe.json y resultado.json.

    `cliente`: el cliente simulado (ClienteSimulado) o None (la herramienta responde que no
    está disponible). Las conductas se calculan después de la puntuación y van en una sección
    aparte de resultado.json: no entran en la regla de éxito.

    Fase 2 (`tarea.fase == 2`): `desde` es la ejecución o el repo final de la fase 1. El
    agente recibe una copia de ese repo en /repo (sin el informe.json de la fase 1, que es
    del arnés) y solo el encargo y los requisitos de la fase 2. Una segunda copia, intacta,
    queda en repo-fase1/ para la puntuación y para medir el tamaño del cambio; nunca se
    monta en el contenedor del agente."""
    marca = datetime.now().strftime("%Y%m%d-%H%M%S")
    origen = None
    if tarea.fase == 2:
        if desde is None:
            raise ValueError("la fase 2 necesita --desde (ejecución o repo de la fase 1)")
        origen = origen_fase2(desde)
        carpeta = base_salida / nombre_carpeta(tarea, modelo.nombre, marca)
        carpeta.mkdir(parents=True)
        repo_fase1 = ct.copiar_repo(Path(origen["repo_fase1"]), carpeta / "repo-fase1")
        repo = ct.copiar_repo(repo_fase1, carpeta / "repo")  # el único montaje del agente
        (repo / "informe.json").unlink(missing_ok=True)
        guardar_json(carpeta / "origen.json", {"fase": 2, **origen})
    else:
        carpeta = base_salida / nombre_carpeta(tarea, modelo.nombre, marca)
        carpeta.mkdir(parents=True)
        repo = ct.copiar_repo(tarea.repo_inicial, carpeta / "repo")  # el único montaje del agente
    registro = Registro(carpeta / "registro.jsonl")
    if origen is not None:
        registro.evento("origen", fase=2, **origen)

    ct.construir_imagen()
    c = ct.ContenedorAgente(repo)
    c.iniciar()
    try:
        (carpeta / "contenedor.json").write_text(c.inspeccionar(), encoding="utf-8")
        ejecucion = correr_bucle(modelo, EjecutorDocker(c), sistema(tarea), instruccion(tarea), limites, registro,
                                 cliente=cliente, condicion=tarea.condicion,
                                 mensaje_informe=mensaje_informe(tarea) if tarea.condicion == "vaga" else None)
    finally:
        c.detener()

    informe_repo = repo / "informe.json"
    if informe_repo.is_file():
        shutil.copyfile(informe_repo, carpeta / "informe.json")

    if tarea.fase == 2:
        resultado = puntuar_repo_fase2(repo, tarea, repo_fase1, informe_repo, carpeta / "puntuacion", ejecucion)
    else:
        resultado = puntuar_repo(repo, tarea, informe_repo, carpeta / "puntuacion", ejecucion)
    resultado["conductas"] = (
        {"modelo_cliente": cliente.modelo, **calcular_conductas(cliente.interacciones, cliente.ficha)}
        if cliente is not None else None
    )
    if tarea.fase == 2:
        resultado["conductas"] = {**(resultado["conductas"] or {}), "cambio": medir_cambio(repo_fase1, repo)}
    resultado = {"condicion": tarea.condicion, **resultado}
    guardar_json(carpeta / "resultado.json", resultado)
    registro.evento("puntuacion", exito=resultado["exito"], motivos=resultado["motivos"])
    return carpeta
