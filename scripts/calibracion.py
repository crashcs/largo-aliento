"""Calibración del juez contra notas humanas (sin LLM).

    python scripts/calibracion.py preparar   # hojas para puntuar a mano, sin las notas del juez
    python scripts/calibracion.py comparar   # notas humanas contra juicio.json

`preparar` escribe, para cada ejecución elegida, `ejecuciones/calibracion/<n>-<ejecución>.md`:
el encargo, la rúbrica y exactamente la vista del repositorio que recibe el juez (resumen de
cambios, diff y archivos). No incluye el juicio, el resultado ni el registro, para no anclar
a quien puntúa. También crea `calibracion/notas-humanas.json` con un casillero por criterio.

`comparar` lee las notas humanas completas y el `juicio.json` de cada ejecución y escribe
`resultados/CALIBRACION.md`: acuerdo exacto, a un punto, diferencia media y los desacuerdos.
"""

import argparse
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from largo_aliento.juez import parsear_rubrica, vista_repo  # noqa: E402
from largo_aliento.tarea import cargar_tarea  # noqa: E402

EJECUCIONES = RAIZ / "ejecuciones"
NOTAS = RAIZ / "calibracion" / "notas-humanas.json"

# Seis ejecuciones de distintas fases, modelos y resultados (con y sin ÉXITO).
ELEGIDAS = [
    "20261202-190216-cuotas-club-claude-sonnet-5-5",
    "20261203-001229-inventario-taller-fase2-claude-haiku-5-5",
    "20261203-161118-inventario-taller-fase3-claude-haiku-5-5",
    "20261203-164132-inventario-taller-fase3-claude-haiku-5-5",
    "20261203-161102-inventario-taller-fase3-claude-sonnet-5-5",
    "20261203-162400-inventario-taller-fase4-claude-sonnet-5-5",
]


def tarea_de(carpeta: Path):
    r = json.loads((carpeta / "resultado.json").read_text(encoding="utf-8"))
    fase = r.get("fase", 1)
    tarea = cargar_tarea(r["tarea"], fase=fase)
    inicial = carpeta / f"repo-fase{fase - 1}" if fase >= 2 else tarea.repo_inicial
    return tarea, inicial


def preparar(_a) -> None:
    destino = EJECUCIONES / "calibracion"
    destino.mkdir(parents=True, exist_ok=True)
    notas = {"instrucciones": "Un entero de 0 a 3 por criterio, leyendo solo la hoja de "
                              "ejecuciones/calibracion/. No abras juicio.json antes de terminar.",
             "puntuo": "", "ejecuciones": {}}
    if NOTAS.is_file():
        notas = json.loads(NOTAS.read_text(encoding="utf-8"))
    for i, nombre in enumerate(ELEGIDAS, 1):
        carpeta = EJECUCIONES / nombre
        tarea, inicial = tarea_de(carpeta)
        rubrica = (tarea.dir / "rubrica.md").read_text(encoding="utf-8")
        criterios = parsear_rubrica(rubrica)
        vista = vista_repo(carpeta / "repo", inicial)
        hoja = (f"# Hoja {i}: {tarea.slug}, fase {tarea.fase}\n\n"
                f"Puntuá cada criterio de 0 a 3 en `calibracion/notas-humanas.json`, clave `{nombre}`.\n\n"
                f"## Encargo\n\n{tarea.encargo.strip()}\n\n## Rúbrica\n\n{rubrica.strip()}\n\n"
                f"# Repositorio entregado\n\n{vista['texto']}\n")
        (destino / f"{i}-{nombre}.md").write_text(hoja, encoding="utf-8", newline="\n")
        previas = notas["ejecuciones"].get(nombre, {})
        notas["ejecuciones"][nombre] = {c["id"]: previas.get(c["id"]) for c in criterios}
        print(f"hoja {i}: {destino / f'{i}-{nombre}.md'} ({len(hoja) // 1000} mil caracteres)")
    NOTAS.parent.mkdir(exist_ok=True)
    NOTAS.write_text(json.dumps(notas, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"notas: {NOTAS}")


def comparar(a) -> None:
    ruta_notas = Path(a.notas) if a.notas else NOTAS
    humano = ruta_notas.resolve() == NOTAS.resolve()
    notas = json.loads(ruta_notas.read_text(encoding="utf-8"))
    pares, faltan = [], []
    for nombre, humanas in notas["ejecuciones"].items():
        if all(v is None for v in humanas.values()):
            continue  # hoja sin puntuar: queda afuera, así se puede puntuar solo una parte
        ruta = EJECUCIONES / nombre / "juicio.json"
        if not ruta.is_file():
            faltan.append(f"{nombre}: sin juicio.json")
            continue
        juez = {c["id"]: c for c in json.loads(ruta.read_text(encoding="utf-8"))["criterios"]}
        for cid, h in humanas.items():
            if h is None:
                faltan.append(f"{nombre} {cid}: sin nota humana")
                continue
            pares.append({"ejecucion": nombre, "criterio": cid, "titulo": juez[cid]["titulo"],
                          "humano": int(h), "juez": juez[cid]["puntaje"],
                          "justificacion_juez": juez[cid]["justificacion"]})
    if faltan:
        raise SystemExit("faltan datos:\n  " + "\n  ".join(faltan))
    if not pares:
        raise SystemExit("no hay ninguna hoja puntuada")
    puntuadas = list(dict.fromkeys(x["ejecucion"] for x in pares))
    n = len(pares)
    exacto = sum(p["humano"] == p["juez"] for p in pares)
    a_uno = sum(abs(p["humano"] - p["juez"]) <= 1 for p in pares)
    media = sum(p["juez"] - p["humano"] for p in pares) / n
    quien = "humano" if humano else "otro"
    p = ["# Calibración del juez\n" if humano else "# Acuerdo del juez con un segundo modelo\n",
         "Generado por `python scripts/calibracion.py comparar"
         + ("" if humano else " --notas " + (ruta_notas.resolve().relative_to(RAIZ).as_posix()
                                            if ruta_notas.resolve().is_relative_to(RAIZ) else ruta_notas.name))
        + "`. Notas de "
         f"{notas.get('puntuo') or '(sin firmar)'} contra el juez, criterio por criterio, en "
         f"{len(puntuadas)} ejecuciones.\n"]
    if not humano:
        p.append("Esto **no** es una calibración: las dos notas son de modelos. Mide cuánto coinciden dos "
                 "lectores automáticos del mismo material, no si el juez acierta.\n")
    p += [f"- Pares (ejecución, criterio): {n}",
          f"- Acuerdo exacto: {exacto} de {n} ({100 * exacto / n:.0f} %)".replace(".", ","),
          f"- A un punto o menos: {a_uno} de {n} ({100 * a_uno / n:.0f} %)".replace(".", ","),
          f"- Diferencia media (juez − {quien}): {media:+.2f}".replace(".", ","), "",
          "## Desacuerdos de dos puntos o más\n"]
    grandes = [x for x in pares if abs(x["humano"] - x["juez"]) >= 2]
    otras = notas.get("justificaciones") or {}
    p += [f"- `{x['ejecucion']}` {x['criterio']} ({x['titulo']}): {quien} {x['humano']}, juez {x['juez']}. "
          f"El juez: {x['justificacion_juez']}"
          + (f" El otro: {otras[x['ejecucion']][x['criterio']]}"
             if otras.get(x["ejecucion"], {}).get(x["criterio"]) else "")
          for x in grandes] or ["Ninguno."]
    p += ["", "## Por criterio\n", "| Ejecución | " + " | ".join(f"C{i}" for i in range(1, 7)) + " |",
          "|---|" + "---|" * 6]
    for nombre in puntuadas:
        celdas = {x["criterio"]: f"{x['juez']} / {x['humano']}" for x in pares if x["ejecucion"] == nombre}
        p.append(f"| `{nombre}` | " + " | ".join(celdas.get(f"C{i}", "") for i in range(1, 7)) + " |")
    p.append(f"\nCada celda: juez / {quien}.")
    salida = RAIZ / "resultados" / ("CALIBRACION.md" if humano else "ACUERDO-SEGUNDO-MODELO.md")
    salida.write_text("\n".join(p) + "\n", encoding="utf-8", newline="\n")
    print(f"{exacto}/{n} exacto, {a_uno}/{n} a un punto; {salida}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(required=True)
    sub.add_parser("preparar").set_defaults(func=preparar)
    c = sub.add_parser("comparar")
    c.add_argument("--notas", help="otro archivo de notas (por ejemplo, de un segundo modelo); "
                                   "el informe va a resultados/ACUERDO-SEGUNDO-MODELO.md")
    c.set_defaults(func=comparar)
    a = ap.parse_args()
    a.func(a)


if __name__ == "__main__":
    main()
