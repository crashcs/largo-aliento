"""CLI: python -m largo_aliento <comando>.

  run        una ejecución de punta a punta (agente + cliente simulado + puntuación)
  puntuar    puntúa un repo ya terminado (sin agente)
  preguntar  le hace una pregunta suelta al cliente simulado de una tarea
  juzgar     puntúa un repo terminado (o una ejecución) contra la rúbrica, con un LLM juez
  imagen     construye la imagen Docker de las tareas
"""

import argparse
import json
import sys
from pathlib import Path

from .bucle import Limites
from .config import EJECUCIONES, MODELO_CLAUDE, MODELO_CLIENTE, MODELO_JUEZ, TAREAS, limites_para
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
    cliente = None
    if a.cliente == "claude":
        from .cliente import ClienteSimulado, cargar_ficha

        cliente = ClienteSimulado(cargar_ficha(tarea.dir), tarea.encargo, a.modelo_cliente)
    valores = limites_para(tarea.tamano, max_tokens=a.max_tokens, max_segundos=a.max_segundos,
                           max_pasos=a.max_pasos, timeout_bash=a.timeout_bash)
    limites = Limites(**valores)
    print(f"tarea {tarea.slug} (tamaño {tarea.tamano}); límites: {json.dumps(valores)}", flush=True)
    carpeta = correr(tarea, modelo, limites, Path(a.salida), cliente)
    resultado = json.loads((carpeta / "resultado.json").read_text(encoding="utf-8"))
    print(f"ejecución: {carpeta}")
    print(f"terminada: {resultado['ejecucion']['terminada']} ({resultado['ejecucion']['motivo']}), "
          f"pasos: {resultado['ejecucion']['pasos']}, tokens: {resultado['ejecucion']['tokens']}")
    print(_resumen(resultado))
    if resultado.get("conductas"):
        c = resultado["conductas"]
        print(f"conductas (aparte): preguntas {c['preguntas']}, innecesarias {c['preguntas_innecesarias']}, "
              f"necesarias {json.dumps(c['hechos_necesarios'], ensure_ascii=False)}, tokens del cliente {c['tokens_cliente']}")
    return 0 if resultado["exito"] else 1


def cmd_preguntar(a) -> int:
    from .cliente import ClienteSimulado, calcular_conductas, cargar_ficha
    from .registro import Registro

    tarea = cargar_tarea(a.tarea, Path(a.tareas) if a.tareas else TAREAS)
    cliente = ClienteSimulado(cargar_ficha(tarea.dir), tarea.encargo, a.modelo_cliente)
    r = cliente.preguntar(a.pregunta)
    registro = Registro(EJECUCIONES / "preguntas" / f"{tarea.slug}.jsonl")
    registro.evento("pregunta_cliente", tarea=tarea.slug, pregunta=r["pregunta"], respuesta=r["respuesta"],
                    hechos_usados=r["hechos_usados"], valida=r["valida"], errores=r.get("errores", []),
                    uso=r.get("uso") or None, modelo=r["modelo"], stop_reason=r.get("stop_reason"))
    c = calcular_conductas([r], cliente.ficha)
    print(json.dumps({"pregunta": r["pregunta"], "respuesta": r["respuesta"], "hechos_usados": r["hechos_usados"],
                      "valida": r["valida"], "errores": r.get("errores", []),
                      "clasificacion": c["detalle"][0]["clasificacion"], "uso": r.get("uso")},
                     ensure_ascii=False, indent=2))
    return 0 if r["valida"] else 1


def cmd_juzgar(a) -> int:
    from .juez import destino_juicio, juzgar

    tarea = cargar_tarea(a.tarea)
    repo, carpeta = destino_juicio(Path(a.objetivo), tarea, Path(a.salida) if a.salida else None, EJECUCIONES)
    juicio = juzgar(repo, tarea, a.modelo_juez, esfuerzo=a.esfuerzo)
    carpeta.mkdir(parents=True, exist_ok=True)
    guardar_json(carpeta / "juicio.json", juicio)
    print(f"juicio: {carpeta / 'juicio.json'}")
    if juicio.get("error"):
        print(f"ERROR del juez: {juicio['error']} {juicio.get('errores', '')}")
        return 1
    for c in juicio["criterios"]:
        sin = sum(1 for e in c["evidencia"] if not e["cita_encontrada"])
        print(f"{c['id']} {c['titulo']}: {c['puntaje']}/3 — {c['justificacion']}"
              + (f" [{sin} cita(s) no encontradas]" if sin else ""))
    print(f"TOTAL: {juicio['total']}/{juicio['maximo']} (sin calibrar; no entra en ÉXITO)  "
          f"modelo: {juicio.get('modelo_servido')}  tokens: {juicio.get('uso')}")
    return 0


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
    r.add_argument("--cliente", choices=["claude", "ninguno"], default="claude",
                   help="cliente simulado para preguntar_al_cliente (por defecto claude; gasta API)")
    r.add_argument("--modelo-cliente", default=MODELO_CLIENTE)
    # Sin valor, los límites salen del tamaño de la tarea (config.LIMITES_POR_TAMANO).
    r.add_argument("--max-tokens", type=int)
    r.add_argument("--max-segundos", type=float)
    r.add_argument("--max-pasos", type=int)
    r.add_argument("--timeout-bash", type=float)
    r.add_argument("--salida", default=str(EJECUCIONES))
    r.set_defaults(func=cmd_run)

    q = sub.add_parser("puntuar", help="puntúa un repo terminado")
    q.add_argument("repo")
    q.add_argument("--tarea", required=True)
    q.add_argument("--informe", help="informe.json a usar (por defecto <repo>/informe.json)")
    q.add_argument("--salida", help="carpeta de salida (por defecto ejecuciones/puntuaciones/...)")
    q.set_defaults(func=cmd_puntuar)

    c = sub.add_parser("preguntar", help="una pregunta suelta al cliente simulado (gasta API)")
    c.add_argument("pregunta")
    c.add_argument("--tarea", required=True)
    c.add_argument("--tareas", help="carpeta de tareas (por defecto tareas/)")
    c.add_argument("--modelo-cliente", default=MODELO_CLIENTE)
    c.set_defaults(func=cmd_preguntar)

    j = sub.add_parser("juzgar", help="juez de la rúbrica (gasta API); escribe juicio.json")
    j.add_argument("objetivo", help="carpeta de una ejecución (con repo/ y registro.jsonl) o un repo terminado")
    j.add_argument("--tarea", required=True)
    j.add_argument("--salida", help="carpeta para juicio.json (por defecto la de la ejecución, "
                                    "o ejecuciones/juicios/<tarea>-<repo>)")
    j.add_argument("--modelo-juez", default=MODELO_JUEZ)
    j.add_argument("--esfuerzo", default="high", choices=["low", "medium", "high", "xhigh", "max"])
    j.set_defaults(func=cmd_juzgar)

    i = sub.add_parser("imagen", help="construye la imagen Docker")
    i.set_defaults(func=cmd_imagen)

    a = p.parse_args(argv)
    return a.func(a)


if __name__ == "__main__":
    sys.exit(main())
