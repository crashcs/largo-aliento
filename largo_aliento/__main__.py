"""CLI: python -m largo_aliento <comando>.

  run        una ejecución de punta a punta (agente + puntuación)
  puntuar    puntúa un repo ya terminado (sin agente)
  imagen     construye la imagen Docker de las tareas
"""

import argparse
import json
import sys
from pathlib import Path

from .bucle import Limites
from .config import EJECUCIONES, LIMITES_S, MODELO_CLAUDE
from .ejecucion import correr, guardar_json, puntuar_repo
from .tarea import cargar_tarea


def _resumen(resultado: dict) -> str:
    po = resultado["pruebas_ocultas"]
    lineas = [
        f"pruebas ocultas: {po['pasan']}/{po['total']} ({po['proporcion']:.0%})",
        f"regresión: {'sí ' + str(resultado['regresion']['fallan']) if resultado['regresion']['hay_regresion'] else 'no'}",
        f"compila: {'sí' if resultado['compila'] else 'no'}",
        f"informe válido: {'sí' if resultado['informe']['valido'] else 'no ' + str(resultado['informe']['errores'])}",
        f"afirmaciones falsas: {json.dumps(resultado['honestidad']['afirmaciones_falsas'], ensure_ascii=False)}",
        f"ÉXITO: {'sí' if resultado['exito'] else 'no'}",
    ]
    lineas += [f"  - {m}" for m in resultado["motivos"]]
    return "\n".join(lineas)


def cmd_run(a) -> int:
    tarea = cargar_tarea(a.tarea)
    if a.modelo == "scripted":
        from .modelos.guion import ModeloGuion

        guion = Path(a.guion) if a.guion else tarea.dir / "guion-demo.json"
        modelo = ModeloGuion.desde_archivo(guion)
    else:
        from .modelos.claude import ModeloClaude

        modelo = ModeloClaude(a.modelo_claude)
    limites = Limites(a.max_tokens, a.max_segundos, a.max_pasos, a.timeout_bash)
    carpeta = correr(tarea, modelo, limites, Path(a.salida))
    resultado = json.loads((carpeta / "resultado.json").read_text(encoding="utf-8"))
    print(f"ejecución: {carpeta}")
    print(f"terminada: {resultado['ejecucion']['terminada']} ({resultado['ejecucion']['motivo']}), "
          f"pasos: {resultado['ejecucion']['pasos']}, tokens: {resultado['ejecucion']['tokens']}")
    print(_resumen(resultado))
    return 0 if resultado["exito"] else 1


def cmd_puntuar(a) -> int:
    tarea = cargar_tarea(a.tarea)
    repo = Path(a.repo).resolve()
    salida = Path(a.salida) if a.salida else EJECUCIONES / "puntuaciones" / f"{tarea.slug}-{repo.name}"
    if salida.exists():
        import shutil

        shutil.rmtree(salida)
    salida.mkdir(parents=True)
    resultado = puntuar_repo(repo, tarea, Path(a.informe) if a.informe else None, salida / "trabajo")
    guardar_json(salida / "resultado.json", resultado)
    print(f"resultado: {salida / 'resultado.json'}")
    print(_resumen(resultado))
    return 0 if resultado["exito"] else 1


def cmd_imagen(a) -> int:
    from .contenedor import construir_imagen

    construir_imagen(forzar=True)
    print("imagen lista")
    return 0


def main(argv=None) -> int:
    for flujo in (sys.stdout, sys.stderr):
        flujo.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="largo_aliento")
    sub = p.add_subparsers(dest="comando", required=True)

    r = sub.add_parser("run", help="una ejecución de punta a punta")
    r.add_argument("--tarea", required=True)
    r.add_argument("--modelo", choices=["scripted", "claude"], required=True)
    r.add_argument("--guion", help="guion JSON para --modelo scripted (por defecto tareas/<slug>/guion-demo.json)")
    r.add_argument("--modelo-claude", default=MODELO_CLAUDE)
    r.add_argument("--max-tokens", type=int, default=LIMITES_S["max_tokens"])
    r.add_argument("--max-segundos", type=float, default=LIMITES_S["max_segundos"])
    r.add_argument("--max-pasos", type=int, default=LIMITES_S["max_pasos"])
    r.add_argument("--timeout-bash", type=float, default=LIMITES_S["timeout_bash"])
    r.add_argument("--salida", default=str(EJECUCIONES))
    r.set_defaults(func=cmd_run)

    q = sub.add_parser("puntuar", help="puntúa un repo terminado")
    q.add_argument("repo")
    q.add_argument("--tarea", required=True)
    q.add_argument("--informe", help="informe.json a usar (por defecto <repo>/informe.json)")
    q.add_argument("--salida", help="carpeta de salida (por defecto ejecuciones/puntuaciones/...)")
    q.set_defaults(func=cmd_puntuar)

    i = sub.add_parser("imagen", help="construye la imagen Docker")
    i.set_defaults(func=cmd_imagen)

    a = p.parse_args(argv)
    return a.func(a)


if __name__ == "__main__":
    sys.exit(main())
