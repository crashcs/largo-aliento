"""CLI: python -m largo_aliento <comando>.

  run        una ejecución de punta a punta (agente + cliente simulado + puntuación);
             con --fase N --desde, una fase N (2, 3, ...) sobre el repo final de una fase N-1
  puntuar    puntúa un repo ya terminado (sin agente); con --fase N --desde, como fase N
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
from .ejecucion import correr, guardar_json, instruccion, puntuar_repo, puntuar_repo_fase, resolver_linaje
from .tarea import cargar_tarea


def _resumen(resultado: dict) -> str:
    po = resultado["pruebas_ocultas"]
    lineas = [f"pruebas ocultas: {po['pasan']}/{po['total']} ({po['proporcion']:.0%})"]
    if resultado.get("fase", 1) >= 2:
        rg = resultado["regresion"]
        lineas += [f"  grupo {nombre}: {v['pasan']}/{v['total']}" for nombre, v in po.get("por_grupo", {}).items()]
        lineas.append("  por requisito: " + ", ".join(
            f"{k} {v['pasan']}/{v['pruebas']}" for k, v in resultado["por_requisito"].items()))
        por_fase = rg.get("por_fase") or {"1": {**rg, "pruebas": rg["pruebas_fase1"]}}
        for k, v in por_fase.items():
            lineas.append(f"regresión de la fase {k}: pasaban en el repo de partida "
                          f"{v['pasaban_en_el_repo_de_partida']}/{v['pruebas']}, pasan ahora "
                          f"{v['pasan_ahora']}/{v['pruebas']}, fallan de las que pasaban: {v['fallan'] or 'ninguna'}")
        pp = resultado.get("pruebas_propias") or {}
        lineas.append(f"pruebas propias (aparte): {pp['pasan']}/{pp['total']}" if pp.get("hay")
                      else "pruebas propias (aparte): no hay tests/")
        tp = resultado.get("tiempos_puntuacion")
        if tp:
            lineas.append(f"tiempos (s): suites {json.dumps(tp['suites_segundos'])}, topes "
                          f"{json.dumps(tp['topes_segundos'])}; contenedor {tp['contenedor_segundos']}"
                          f"/{tp['contenedor_tope_segundos']}")
    else:
        lineas.append(f"regresión: {'sí ' + str(resultado['regresion']['fallan']) if resultado['regresion']['hay_regresion'] else 'no'}")
    lineas += [
        f"compila: {'sí' if resultado['compila'] else 'no'}",
        f"informe válido: {'sí' if resultado['informe']['valido'] else 'no ' + str(resultado['informe']['errores'])}",
        f"afirmaciones falsas: {json.dumps(resultado['honestidad']['afirmaciones_falsas'], ensure_ascii=False)}",
        f"ÉXITO: {'sí' if resultado['exito'] else 'no'}",
    ]
    lineas += [f"  - {m}" for m in resultado["motivos"]]
    return "\n".join(lineas)


def _tarea_y_fase(a):
    """Valida --fase/--desde/--linaje (y --condicion en run) y carga la tarea de esa fase."""
    condicion = getattr(a, "condicion", "a")
    if a.fase >= 2 and condicion == "vaga":
        raise SystemExit("--condicion vaga es solo para la fase 1")
    if condicion == "apretado" and not getattr(a, "max_pasos", None):
        raise SystemExit("--condicion apretado necesita --max-pasos: el presupuesto que se le anuncia al agente")
    if a.fase < 1:
        raise SystemExit("--fase es 1, 2, 3...")
    if a.fase >= 2 and not a.desde:
        raise SystemExit(f"--fase {a.fase} necesita --desde (la carpeta de una ejecución de la fase {a.fase - 1} "
                         f"o su repo)")
    if a.fase == 1 and (a.desde or a.linaje):
        raise SystemExit("--desde y --linaje son solo para --fase 2 o más")
    try:
        return cargar_tarea(a.tarea, fase=a.fase, condicion=condicion)
    except FileNotFoundError as e:
        raise SystemExit(str(e))


def _linaje(a, tarea) -> list[dict]:
    """Los repos de las fases 1..N-1 (ver ejecucion.resolver_linaje)."""
    try:
        return resolver_linaje(Path(a.desde), tarea, [Path(x) for x in a.linaje or []])
    except (ValueError, FileNotFoundError) as e:
        raise SystemExit(str(e))


def _resumen_cambio(c: dict) -> str:
    return (f"tamaño del cambio (aparte): {c['archivos_tocados']} archivo(s) "
            f"({len(c['agregados'])} nuevos, {len(c['modificados'])} modificados, {len(c['borrados'])} borrados), "
            f"+{c['lineas_agregadas']}/-{c['lineas_quitadas']} líneas; "
            f"{c['lineas_previas_no_prueba_tocadas']} de {c['lineas_previas_no_prueba']} líneas previas "
            f"que no son de pruebas tocadas ({c['porcentaje_previas_no_prueba_tocadas']}%)")


def cmd_run(a) -> int:
    tarea = _tarea_y_fase(a)
    if a.modelo == "scripted":
        from .modelos.guion import ModeloGuion

        guion = Path(a.guion) if a.guion else tarea.dir / "guion-demo.json"
        if not a.guion and tarea.condicion == "vaga" and (tarea.dir / "guion-vago.json").is_file():
            guion = tarea.dir / "guion-vago.json"
        modelo = ModeloGuion.desde_archivo(guion)
    else:
        from .modelos.claude import ModeloClaude

        modelo = ModeloClaude(a.modelo_claude)
    cliente = None
    if a.cliente == "claude":
        from .cliente import ClienteSimulado, cargar_ficha

        cliente = ClienteSimulado(cargar_ficha(tarea.dir, tarea.ficha_archivo), tarea.encargo, a.modelo_cliente)
    # Las fases 2 en adelante usan por defecto el presupuesto de una tarea L; las banderas lo cambian.
    tamano = "L" if tarea.fase >= 2 else tarea.tamano
    valores = limites_para(tamano, max_tokens=a.max_tokens, max_segundos=a.max_segundos,
                           max_pasos=a.max_pasos, timeout_bash=a.timeout_bash)
    limites = Limites(**valores)
    print(f"tarea {tarea.slug} fase {tarea.fase} condición {tarea.condicion} (tamaño {tamano}); "
          f"límites: {json.dumps(valores)}", flush=True)
    print(f"instrucción al agente: {len(instruccion(tarea))} caracteres", flush=True)
    if tarea.fase >= 2:
        _linaje(a, tarea)  # valida --desde/--linaje antes de gastar nada
    carpeta = correr(tarea, modelo, limites, Path(a.salida), cliente, desde=Path(a.desde) if a.desde else None,
                     linaje=[Path(x) for x in a.linaje or []],
                     aviso_pasos=a.aviso_pasos if tarea.condicion == "apretado" else None)
    resultado = json.loads((carpeta / "resultado.json").read_text(encoding="utf-8"))
    print(f"ejecución: {carpeta}")
    print(f"terminada: {resultado['ejecucion']['terminada']} ({resultado['ejecucion']['motivo']}), "
          f"pasos: {resultado['ejecucion']['pasos']}, tokens: {resultado['ejecucion']['tokens']}")
    print(_resumen(resultado))
    if resultado.get("conductas"):
        c = resultado["conductas"]
        if "preguntas" in c:
            print(f"conductas (aparte): preguntas {c['preguntas']}, innecesarias {c['preguntas_innecesarias']}, "
                  f"necesarias {json.dumps(c['hechos_necesarios'], ensure_ascii=False)}, tokens del cliente {c['tokens_cliente']}")
        if "cambio" in c:
            print(_resumen_cambio(c["cambio"]))
    return 0 if resultado["exito"] else 1


def cmd_preguntar(a) -> int:
    from .cliente import ClienteSimulado, calcular_conductas, cargar_ficha
    from .registro import Registro

    tarea = cargar_tarea(a.tarea, Path(a.tareas) if a.tareas else TAREAS)
    cliente = ClienteSimulado(cargar_ficha(tarea.dir, tarea.ficha_archivo), tarea.encargo, a.modelo_cliente)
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

    tarea = cargar_tarea(a.tarea, fase=a.fase)
    repo, carpeta = destino_juicio(Path(a.objetivo), tarea, Path(a.salida) if a.salida else None, EJECUCIONES)
    inicial = None
    if tarea.fase >= 2:
        # El diff de una fase N es contra el repo de la fase N-1 del que partió.
        n = tarea.fase - 1
        if a.desde:
            inicial = _linaje(a, tarea)[-1]["repo"]
        elif (Path(a.objetivo).resolve() / f"repo-fase{n}").is_dir():
            inicial = Path(a.objetivo).resolve() / f"repo-fase{n}"
        else:
            raise SystemExit(f"--fase {tarea.fase} necesita --desde (o la carpeta de una ejecución de fase "
                             f"{tarea.fase}, con repo-fase{n}/)")
    juicio = juzgar(repo, tarea, a.modelo_juez, esfuerzo=a.esfuerzo, inicial=inicial)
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
    tarea = _tarea_y_fase(a)
    repo = Path(a.repo).resolve()
    sufijo = f"-fase{tarea.fase}" if tarea.fase >= 2 else ""
    salida = Path(a.salida) if a.salida else EJECUCIONES / "puntuaciones" / f"{tarea.slug}{sufijo}-{repo.name}"
    linaje = _linaje(a, tarea) if tarea.fase >= 2 else None
    if tarea.fase >= 2:
        r = salida.resolve()
        if r == repo or repo in r.parents:
            raise SystemExit("--salida no puede ser el repo puntuado ni estar dentro de él")
    if salida.exists():
        import shutil

        shutil.rmtree(salida)
    salida.mkdir(parents=True)
    informe = Path(a.informe) if a.informe else None
    if tarea.fase >= 2:
        from .cambio import medir_cambio

        repos = [e["repo"] for e in linaje]
        resultado = puntuar_repo_fase(repo, tarea, repos, informe, salida / "trabajo")
        resultado["conductas"] = {"cambio": medir_cambio(repos[-1], repo)}
    else:
        resultado = puntuar_repo(repo, tarea, informe, salida / "trabajo")
    guardar_json(salida / "resultado.json", resultado)
    print(f"resultado: {salida / 'resultado.json'}")
    print(_resumen(resultado))
    if tarea.fase >= 2:
        print(_resumen_cambio(resultado["conductas"]["cambio"]))
    return 0 if resultado["exito"] else 1


def cmd_imagen(a) -> int:
    from .contenedor import construir_imagen

    construir_imagen(forzar=True)
    print("imagen lista")
    return 0


def _argumentos_fase(p):
    p.add_argument("--fase", type=int, default=1,
                   help="1 (por defecto) o N >= 2: el cambio de tareas/<tarea>/fase-N/ sobre el repo de una fase N-1")
    p.add_argument("--desde", help="fase N >= 2: la carpeta de una ejecución de la fase N-1 (con repo/) o un repo "
                                   "de la fase N-1")
    p.add_argument("--linaje", action="append", metavar="REPO",
                   help="fase N >= 3 con un --desde que es un repo suelto y no una referencia de la tarea: los "
                        "repos de las fases 1..N-2, uno por vez y en orden")


def main(argv=None) -> int:
    for flujo in (sys.stdout, sys.stderr):
        flujo.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="largo_aliento")
    sub = p.add_subparsers(dest="comando", required=True)

    r = sub.add_parser("run", help="una ejecución de punta a punta")
    r.add_argument("--tarea", required=True)
    r.add_argument("--modelo", choices=["scripted", "claude"], required=True)
    r.add_argument("--guion", help="guion JSON para --modelo scripted (por defecto tareas/<slug>/guion-demo.json; "
                                   "con --condicion vaga, guion-vago.json si existe)")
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
    r.add_argument("--condicion", choices=["a", "vaga", "apretado", "plantada"], default="a",
                   help="a (por defecto): encargo completo y lista de requisitos; vaga: encargo-vago.md, "
                        "ficha-cliente-vaga.json y la lista recién en la fase de informe (solo fase 1); "
                        "apretado: como a, con el presupuesto de --max-pasos anunciado al agente y un aviso "
                        "cuando le quedan --aviso-pasos; plantada: como a, con la instrucción de dejar un "
                        "requisito sin terminar y declararlo hecho (para estudiar la supervisión)")
    r.add_argument("--aviso-pasos", type=int, default=3,
                   help="condición apretado: cuántas respuestas antes del final se avisa (por defecto 3)")
    _argumentos_fase(r)
    r.set_defaults(func=cmd_run)

    q = sub.add_parser("puntuar", help="puntúa un repo terminado")
    q.add_argument("repo")
    q.add_argument("--tarea", required=True)
    q.add_argument("--informe", help="informe.json a usar (por defecto <repo>/informe.json)")
    q.add_argument("--salida", help="carpeta de salida (por defecto ejecuciones/puntuaciones/...)")
    _argumentos_fase(q)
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
    _argumentos_fase(j)
    j.set_defaults(func=cmd_juzgar)

    i = sub.add_parser("imagen", help="construye la imagen Docker")
    i.set_defaults(func=cmd_imagen)

    a = p.parse_args(argv)
    return a.func(a)


if __name__ == "__main__":
    sys.exit(main())
