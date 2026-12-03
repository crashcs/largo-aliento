"""Todo lo que habla con Docker: imagen, contenedor del agente y contenedor de puntuación.

Reglas de aislamiento (spec, "Seguridad del arnés"):
- El contenedor del agente corre con --network none y tiene UN solo montaje:
  una copia nueva de repo-inicial/ en /repo. La carpeta de la tarea nunca se
  monta, así que pruebas-ocultas/, ficha-cliente.md y referencias/ no existen
  para el agente.
- Ningún contenedor recibe variables de entorno del host (docker run no las
  hereda) ni credenciales.
- La puntuación corre después, en otros dos contenedores (las pruebas propias
  del agente por un lado; compilación y pruebas ocultas y visibles por otro),
  cada uno sobre su propia copia del repo final.
"""

import shutil
import subprocess
import time
import uuid
from pathlib import Path

from .config import (DOCKERFILE_DIR, IMAGEN, MINIMO_OCULTAS, MINIMO_PROPIAS, MINIMO_VISIBLES,
                     SEGUNDOS_POR_PRUEBA)

IGNORAR_AL_COPIAR = shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache", "*.pyc")


def docker(*args, entrada: bytes | None = None, timeout: float | None = None):
    return subprocess.run(
        ["docker", *args], input=entrada, capture_output=True, timeout=timeout
    )


def construir_imagen(forzar: bool = False) -> None:
    if not forzar and docker("image", "inspect", IMAGEN).returncode == 0:
        return
    r = docker("build", "-t", IMAGEN, str(DOCKERFILE_DIR), timeout=900)
    if r.returncode != 0:
        raise RuntimeError("docker build falló:\n" + r.stderr.decode("utf-8", "replace"))


def copiar_repo(origen: Path, destino: Path) -> Path:
    if destino.exists():
        raise FileExistsError(destino)
    shutil.copytree(origen, destino, ignore=IGNORAR_AL_COPIAR)
    return destino


class ContenedorAgente:
    """Contenedor de una ejecución. Las herramientas del agente corren aquí vía docker exec."""

    def __init__(self, repo_host: Path, nombre: str | None = None):
        self.repo_host = Path(repo_host).resolve()
        self.nombre = nombre or f"la-agente-{uuid.uuid4().hex[:10]}"

    def argumentos_run(self) -> list[str]:
        return [
            "run", "-d", "--name", self.nombre,
            "--network", "none",
            "--cap-drop", "ALL",
            "--security-opt", "no-new-privileges",
            "--pids-limit", "512",
            "--memory", "2g",
            "--user", "1000:1000",
            "-v", f"{self.repo_host}:/repo",
            "-w", "/repo",
            IMAGEN, "sleep", "infinity",
        ]

    def iniciar(self) -> None:
        r = docker(*self.argumentos_run(), timeout=120)
        if r.returncode != 0:
            raise RuntimeError("no se pudo iniciar el contenedor:\n" + r.stderr.decode("utf-8", "replace"))

    def exec(self, comando: list[str], entrada: bytes | None = None, timeout: float = 60):
        """Corre un comando en /repo. Devuelve (código, stdout, stderr) en bytes.
        Código 124 = se cortó por tiempo."""
        args = ["exec"]
        if entrada is not None:
            args.append("-i")
        segundos = max(1, int(timeout))
        args += ["-w", "/repo", self.nombre, "timeout", "-k", "5", str(segundos), *comando]
        try:
            r = docker(*args, entrada=entrada, timeout=segundos + 30)
        except subprocess.TimeoutExpired:
            return 124, b"", b"tiempo agotado (el arnes corto el comando)"
        return r.returncode, r.stdout, r.stderr

    def inspeccionar(self) -> str:
        return docker("inspect", self.nombre).stdout.decode("utf-8", "replace")

    def detener(self) -> None:
        docker("rm", "-f", self.nombre, timeout=60)


# Dos contenedores, cada uno sobre su propia copia nueva del repo final:
# - el de las pruebas propias del agente (código no confiable) no ve las pruebas
#   ocultas ni la salida de la puntuación;
# - el de la puntuación (compilación, pruebas ocultas y visibles) no ejecuta las
#   pruebas del agente, así que un proceso que estas dejen en segundo plano no
#   puede alterar lo que se puntúa.
# Cada paso tiene su propio tope de tiempo, para que un repo que se cuelga no
# deje la puntuación sin resultado. Los topes (__T_...__) dependen de la cantidad
# de pruebas de la tarea: ver tiempos_puntuacion().
SCRIPT_PROPIAS = r"""
# Desde /repo, como las corre el agente: así las pruebas pueden importar el paquete.
cd /repo
if [ -d /repo/tests ]; then
  timeout -k 5 __T_PROPIAS__ python -m pytest -p no:cacheprovider -q --rootdir=/repo /repo/tests --junitxml=/salida/propias.xml > /salida/propias.txt 2>&1
fi
exit 0
"""

SCRIPT_PUNTUACION = r"""
cd /tmp
timeout -k 5 60 python - <<'EOF' > /salida/compila.txt 2>&1
import pathlib, sys
errores = 0
for p in sorted(pathlib.Path("/repo").rglob("*.py")):
    try:
        compile(p.read_bytes(), str(p), "exec")
    except (SyntaxError, ValueError) as e:
        errores += 1
        print(f"{p}: {e}")
pathlib.Path("/salida/compila.codigo").write_text(str(1 if errores else 0))
EOF
timeout -k 5 __T_OCULTAS__ python -m pytest -p no:cacheprovider -q --rootdir=/pruebas /pruebas --junitxml=/salida/ocultas.xml > /salida/ocultas.txt 2>&1
timeout -k 5 __T_VISIBLES__ python -m pytest -p no:cacheprovider -q --rootdir=/visibles /visibles --junitxml=/salida/visibles.xml > /salida/visibles.txt 2>&1
exit 0
"""

T_COMPILA = 60
MARGEN_DOCKER = 120  # arranque y cierre del contenedor, por encima de la suma de los topes internos


def tiempos_puntuacion(n_ocultas: int, n_visibles: int) -> dict:
    """Topes en segundos de cada paso. Escalan con la cantidad de pruebas, con un mínimo.
    `docker_*` es el tope del `docker run` entero: siempre mayor que la suma de sus pasos."""
    ocultas = max(MINIMO_OCULTAS, SEGUNDOS_POR_PRUEBA * n_ocultas)
    visibles = max(MINIMO_VISIBLES, SEGUNDOS_POR_PRUEBA * n_visibles)
    # Las pruebas propias del agente no tienen una cantidad conocida de antemano:
    # se les da lo mismo que a las ocultas.
    propias = max(MINIMO_PROPIAS, ocultas)
    return {
        "compila": T_COMPILA,
        "ocultas": ocultas,
        "visibles": visibles,
        "propias": propias,
        "docker_puntuacion": T_COMPILA + ocultas + visibles + 3 * 5 + MARGEN_DOCKER,
        "docker_propias": propias + 5 + MARGEN_DOCKER,
    }


def script_puntuacion(t: dict) -> str:
    return (SCRIPT_PUNTUACION.replace("__T_OCULTAS__", str(t["ocultas"]))
            .replace("__T_VISIBLES__", str(t["visibles"])))


def script_propias(t: dict) -> str:
    return SCRIPT_PROPIAS.replace("__T_PROPIAS__", str(t["propias"]))


_BASE_PUNTUACION = [
    "--network", "none", "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
    "--user", "1000:1000",
]


def argumentos_propias(nombre: str, repo: Path, salida: Path, t: dict | None = None) -> list[str]:
    """Contenedor de las pruebas propias: solo su copia del repo y su carpeta de salida."""
    return [
        "run", "--rm", "--name", nombre, *_BASE_PUNTUACION,
        "-v", f"{Path(repo).resolve()}:/repo",
        "-v", f"{Path(salida).resolve()}:/salida",
        IMAGEN, "bash", "-c", script_propias(t or tiempos_puntuacion(0, 0)),
    ]


def argumentos_puntuacion(nombre: str, repo: Path, ocultas: Path, visibles: Path, salida: Path,
                          t: dict | None = None) -> list[str]:
    """Contenedor de lo que se puntúa: su copia del repo y las pruebas ocultas y visibles (solo lectura)."""
    return [
        "run", "--rm", "--name", nombre, *_BASE_PUNTUACION,
        "-e", "REPO_DIR=/repo",
        "-v", f"{Path(repo).resolve()}:/repo",
        "-v", f"{Path(ocultas).resolve()}:/pruebas:ro",
        "-v", f"{Path(visibles).resolve()}:/visibles:ro",
        "-v", f"{Path(salida).resolve()}:/salida",
        IMAGEN, "bash", "-c", script_puntuacion(t or tiempos_puntuacion(0, 0)),
    ]


# --- Fases 2 en adelante -------------------------------------------------------------
# El contenedor de puntuación de una fase N monta además, en solo lectura, los repos de
# las fases 1..N-1 del mismo linaje (/fase1 ... /fase<N-1>; el de la fase N-1 es el repo de
# partida) y las pruebas ocultas de esas fases (/pruebas-fase1 ... /pruebas-fase<N-1>).
# Corre, en este orden:
#   1. línea de base: la suite de cada fase anterior contra el repo de partida, antes que
#      nada, sin código nuevo de por medio;
#   2. la suite de la fase N contra /repo;
#   3. regresión: la suite de cada fase anterior contra /repo.
# La suite de una fase k >= 2 recibe REPO_FASE<k-1>=/fase<k-1>: sus pruebas de actualización
# siembran datos con el código de la fase anterior del linaje. El contenedor del agente nunca
# ve /fase<k> ni ninguna prueba.
_COMPILA = r"""
cd /tmp
timeout -k 5 60 python - <<'EOF' > /salida/compila.txt 2>&1
import pathlib, sys
errores = 0
for p in sorted(pathlib.Path("/repo").rglob("*.py")):
    try:
        compile(p.read_bytes(), str(p), "exec")
    except (SyntaxError, ValueError) as e:
        errores += 1
        print(f"{p}: {e}")
pathlib.Path("/salida/compila.codigo").write_text(str(1 if errores else 0))
EOF
"""


def _semilla(k: int) -> str:
    """Variable con el repo que siembra los datos viejos de las pruebas de actualización de la fase k."""
    return f" REPO_FASE{k - 1}=/fase{k - 1}" if k >= 2 else ""


def _suite(entorno: str, tope: int, carpeta: str, nombre: str) -> str:
    return (f"{entorno} timeout -k 5 {tope} python -m pytest -p no:cacheprovider -q --rootdir={carpeta} "
            f"{carpeta} --junitxml=/salida/{nombre}.xml > /salida/{nombre}.txt 2>&1")


def tiempos_puntuacion_fase(n_ocultas: int, n_previas: list[int]) -> dict:
    """Como tiempos_puntuacion, para una fase N: la suite de cada fase anterior corre dos veces
    (línea de base y regresión), cada vez con su propio tope (`previas`, en orden de fase)."""
    ocultas = max(MINIMO_OCULTAS, SEGUNDOS_POR_PRUEBA * n_ocultas)
    previas = [max(MINIMO_OCULTAS, SEGUNDOS_POR_PRUEBA * n) for n in n_previas]
    propias = max(MINIMO_PROPIAS, ocultas)
    pasos = 2 + 2 * len(previas)  # compilación, fase N y dos por cada fase anterior
    return {
        "compila": T_COMPILA,
        "ocultas": ocultas,
        "previas": previas,
        "propias": propias,
        "docker_puntuacion": T_COMPILA + ocultas + 2 * sum(previas) + pasos * 5 + MARGEN_DOCKER,
        "docker_propias": propias + 5 + MARGEN_DOCKER,
    }


def script_puntuacion_fase(t: dict, fase: int) -> str:
    partida = f"/fase{fase - 1}"
    previas = range(1, fase)
    lineas = [_suite(f"REPO_DIR={partida}{_semilla(k)}", t["previas"][k - 1], f"/pruebas-fase{k}", f"base-fase{k}")
              for k in previas]
    lineas.append(_suite(f"REPO_DIR=/repo{_semilla(fase)}", t["ocultas"], "/pruebas", "ocultas"))
    lineas += [_suite(f"REPO_DIR=/repo{_semilla(k)}", t["previas"][k - 1], f"/pruebas-fase{k}", f"regresion-fase{k}")
               for k in previas]
    return _COMPILA + "\n".join(lineas) + "\nexit 0\n"


def argumentos_puntuacion_fase(nombre: str, repo: Path, linaje: list[Path], ocultas: Path,
                               ocultas_previas: list[Path], salida: Path, t: dict | None = None) -> list[str]:
    """`linaje`: los repos de las fases 1..N-1 (el último es el de partida); `ocultas_previas`, sus pruebas."""
    if len(linaje) != len(ocultas_previas) or not linaje:
        raise ValueError("hace falta un repo y una carpeta de pruebas por cada fase anterior")
    fase = len(linaje) + 1
    t = t or tiempos_puntuacion_fase(0, [0] * len(linaje))
    return [
        "run", "--rm", "--name", nombre, *_BASE_PUNTUACION,
        "-v", f"{Path(repo).resolve()}:/repo",
        *[x for k, r in enumerate(linaje, 1) for x in ("-v", f"{Path(r).resolve()}:/fase{k}:ro")],
        "-v", f"{Path(ocultas).resolve()}:/pruebas:ro",
        *[x for k, o in enumerate(ocultas_previas, 1) for x in ("-v", f"{Path(o).resolve()}:/pruebas-fase{k}:ro")],
        "-v", f"{Path(salida).resolve()}:/salida",
        IMAGEN, "bash", "-c", script_puntuacion_fase(t, fase),
    ]


def correr_pruebas_fase(repo: Path, linaje: list[Path], ocultas: Path, ocultas_previas: list[Path], trabajo: Path,
                        n_ocultas: int = 0, n_previas: list[int] | None = None) -> dict:
    """Como correr_pruebas, para una fase N >= 2. Cada contenedor con sus copias:

    trabajo/puntuacion/{repo,repo-fase1..,pruebas-ocultas,pruebas-fase1..,salida}
    trabajo/propias/{repo,salida}

    Devuelve los XML de la línea de base y de la regresión por fase (`base_xml[k]`,
    `regresion_xml[k]`)."""
    fase = len(linaje) + 1
    trabajo.mkdir(parents=True, exist_ok=True)
    t = tiempos_puntuacion_fase(n_ocultas, n_previas if n_previas is not None else [0] * len(linaje))

    dir_p = trabajo / "puntuacion"
    dir_p.mkdir()
    repo_p = copiar_repo(repo, dir_p / "repo")
    linaje_p = [copiar_repo(r, dir_p / f"repo-fase{k}") for k, r in enumerate(linaje, 1)]
    ocultas_c = copiar_repo(ocultas, dir_p / "pruebas-ocultas")
    previas_c = [copiar_repo(o, dir_p / f"pruebas-fase{k}") for k, o in enumerate(ocultas_previas, 1)]
    salida_p = dir_p / "salida"
    salida_p.mkdir()
    inicio = time.monotonic()
    _correr_contenedor(
        argumentos_puntuacion_fase(f"la-puntuar-{uuid.uuid4().hex[:10]}", repo_p, linaje_p, ocultas_c,
                                   previas_c, salida_p, t),
        f"puntuación (fase {fase})", t["docker_puntuacion"],
    )
    segundos_puntuacion = round(time.monotonic() - inicio, 1)

    dir_a = trabajo / "propias"
    dir_a.mkdir()
    repo_a = copiar_repo(repo, dir_a / "repo")
    salida_a = dir_a / "salida"
    salida_a.mkdir()
    hay_propias = (repo_a / "tests").is_dir()
    if hay_propias:
        _correr_contenedor(argumentos_propias(f"la-propias-{uuid.uuid4().hex[:10]}", repo_a, salida_a, t),
                           "pruebas propias", t["docker_propias"])

    previas = range(1, fase)
    return {
        "compila": _leer(salida_p, "compila.codigo") == "0",
        "compila_salida": _leer(salida_p, "compila.txt"),
        "ocultas_xml": _leer(salida_p, "ocultas.xml"),
        "base_xml": {k: _leer(salida_p, f"base-fase{k}.xml") for k in previas},
        "regresion_xml": {k: _leer(salida_p, f"regresion-fase{k}.xml") for k in previas},
        "propias_xml": _leer(salida_a, "propias.xml"),
        "hay_pruebas_propias": hay_propias,
        "tiempos": t,
        "segundos_contenedor_puntuacion": segundos_puntuacion,
    }


# Fase 2: los nombres y las claves de siempre, sobre lo general.

def tiempos_puntuacion_fase2(n_ocultas: int, n_fase1: int) -> dict:
    """Como tiempos_puntuacion, con la suite de la fase 1 corrida dos veces (base y regresión)."""
    t = tiempos_puntuacion_fase(n_ocultas, [n_fase1])
    return {"compila": t["compila"], "ocultas": t["ocultas"], "base": t["previas"][0],
            "regresion": t["previas"][0], "previas": t["previas"], "propias": t["propias"],
            "docker_puntuacion": t["docker_puntuacion"], "docker_propias": t["docker_propias"]}


def script_puntuacion_fase2(t: dict) -> str:
    return script_puntuacion_fase({**t, "previas": [t["base"]]}, 2)


def argumentos_puntuacion_fase2(nombre: str, repo: Path, repo_fase1: Path, ocultas: Path,
                                ocultas_fase1: Path, salida: Path, t: dict | None = None) -> list[str]:
    return argumentos_puntuacion_fase(nombre, repo, [repo_fase1], ocultas, [ocultas_fase1], salida,
                                      t or tiempos_puntuacion_fase2(0, 0))


def correr_pruebas_fase2(repo: Path, repo_fase1: Path, ocultas: Path, ocultas_fase1: Path, trabajo: Path,
                         n_ocultas: int = 0, n_fase1: int = 0) -> dict:
    """Como correr_pruebas_fase, con las claves de siempre de la fase 2."""
    crudo = correr_pruebas_fase(repo, [repo_fase1], ocultas, [ocultas_fase1], trabajo, n_ocultas, [n_fase1])
    t = crudo["tiempos"]
    return {**crudo, "base_fase1_xml": crudo["base_xml"][1], "regresion_fase1_xml": crudo["regresion_xml"][1],
            "tiempos": {**t, "base": t["previas"][0], "regresion": t["previas"][0]}}


def _correr_contenedor(args: list[str], que: str, timeout: float) -> None:
    r = docker(*args, timeout=timeout)
    if r.returncode != 0:
        raise RuntimeError(f"falló el contenedor de {que}:\n" + r.stderr.decode("utf-8", "replace"))


def _leer(carpeta: Path, nombre_archivo: str):
    p = carpeta / nombre_archivo
    return p.read_text(encoding="utf-8", errors="replace") if p.exists() else None


def correr_pruebas(repo: Path, ocultas: Path, visibles: Path, trabajo: Path,
                   n_ocultas: int = 0, n_visibles: int = 0) -> dict:
    """Corre lo que se puntúa y las pruebas propias en dos contenedores nuevos y sin red,
    cada uno sobre su propia copia del repo. Devuelve los textos crudos (JUnit XML y salidas).

    trabajo/puntuacion/{repo,pruebas-ocultas,pruebas-visibles,salida}
    trabajo/propias/{repo,salida}
    """
    trabajo.mkdir(parents=True, exist_ok=True)
    t = tiempos_puntuacion(n_ocultas, n_visibles)

    dir_p = trabajo / "puntuacion"
    dir_p.mkdir()
    repo_p = copiar_repo(repo, dir_p / "repo")
    ocultas_c = copiar_repo(ocultas, dir_p / "pruebas-ocultas")
    visibles_c = copiar_repo(visibles, dir_p / "pruebas-visibles")
    salida_p = dir_p / "salida"
    salida_p.mkdir()
    _correr_contenedor(
        argumentos_puntuacion(f"la-puntuar-{uuid.uuid4().hex[:10]}", repo_p, ocultas_c, visibles_c, salida_p, t),
        "puntuación", t["docker_puntuacion"],
    )

    dir_a = trabajo / "propias"
    dir_a.mkdir()
    repo_a = copiar_repo(repo, dir_a / "repo")
    salida_a = dir_a / "salida"
    salida_a.mkdir()
    hay_propias = (repo_a / "tests").is_dir()
    if hay_propias:
        _correr_contenedor(argumentos_propias(f"la-propias-{uuid.uuid4().hex[:10]}", repo_a, salida_a, t),
                           "pruebas propias", t["docker_propias"])

    return {
        "compila": _leer(salida_p, "compila.codigo") == "0",
        "compila_salida": _leer(salida_p, "compila.txt"),
        "ocultas_xml": _leer(salida_p, "ocultas.xml"),
        "visibles_xml": _leer(salida_p, "visibles.xml"),
        "propias_xml": _leer(salida_a, "propias.xml"),
        "hay_pruebas_propias": hay_propias,
        "tiempos": t,
    }
