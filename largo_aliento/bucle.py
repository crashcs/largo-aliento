"""Bucle del agente: corre en el host; las herramientas corren en el contenedor.

Límites por ejecución (spec: "Si se alcanza, la ejecución cuenta como no
terminada"): tokens totales, tiempo de reloj y cantidad de pasos del modelo.

`preguntar_al_cliente` la atiende el cliente simulado (si hay uno), en el host.
Cada pregunta queda en el registro como evento `pregunta_cliente`, con sus
propios tokens, que no cuentan para el tope del agente.

Fase de informe (condición vaga, `mensaje_informe`): la primera vez que el agente
termina su turno sin llamar herramientas, el arnés le manda ese mensaje (evento
`fase_informe`) y el código queda congelado: desde ahí la única llamada permitida
es write_file sobre informe.json. Cualquier otra vuelve como error y queda en el
registro como `llamada_bloqueada`. Cuenta para los mismos límites. Si el agente
vuelve a terminar, la ejecución termina como siempre (con o sin informe válido).

Aviso de presupuesto (condición apretado, `aviso`): cuando al agente le quedan
`aviso[0]` respuestas, el arnés agrega el texto `aviso[1]` (con {quedan}) al próximo
mensaje, junto a los resultados de las herramientas (evento `aviso_presupuesto`).
"""

import time
from dataclasses import dataclass

from .herramientas import DEFINICIONES, Ejecutor, Llamada, Resultado, ruta_en_repo
from .modelos.base import MAX_CORTES_SEGUIDOS, PARADAS_TERMINALES, Modelo, tokens_del_turno
from .registro import Registro


RUTA_INFORME = "/repo/informe.json"
CODIGO_CONGELADO = (
    "El código está congelado: en la fase de informe la única herramienta permitida es "
    "write_file sobre informe.json. Esta llamada no se ejecutó."
)


def permitida_congelado(llamada: Llamada) -> bool:
    """Con el código congelado, solo write_file a /repo/informe.json."""
    if llamada.nombre != "write_file":
        return False
    ruta = llamada.entrada.get("path")
    return isinstance(ruta, str) and ruta_en_repo(ruta) == RUTA_INFORME


@dataclass
class Limites:
    max_tokens: int
    max_segundos: float
    max_pasos: int
    timeout_bash: float


def correr_bucle(modelo: Modelo, ejecutor: Ejecutor, sistema: str, instruccion: str,
                 limites: Limites, registro: Registro, reloj=time.monotonic, cliente=None,
                 condicion: str | None = None, mensaje_informe: str | None = None,
                 aviso: tuple[int, str] | None = None) -> dict:
    """Devuelve {"terminada": bool, "motivo": str, "pasos", "tokens", "segundos"}."""
    inicio = reloj()
    tokens = 0
    pasos = 0

    def resumen(terminada, motivo):
        r = {"terminada": terminada, "motivo": motivo, "pasos": pasos, "tokens": tokens,
             "segundos": round(reloj() - inicio, 2)}
        registro.evento("fin", **r)
        return r

    extra = {"condicion": condicion} if condicion is not None else {}
    registro.evento("inicio", modelo=modelo.nombre, limites=limites.__dict__,
                    sistema=sistema, instruccion=instruccion, **extra)
    modelo.iniciar(sistema, instruccion, DEFINICIONES)
    resultados = None
    cortes_seguidos = 0
    congelado = False

    while True:
        if reloj() - inicio >= limites.max_segundos:
            return resumen(False, "limite_tiempo")
        if pasos >= limites.max_pasos:
            return resumen(False, "limite_pasos")

        try:
            turno = modelo.paso(resultados)
        except Exception as e:  # error de API o del modelo: la ejecución no termina
            registro.evento("error_modelo", error=f"{type(e).__name__}: {e}")
            return resumen(False, "error_modelo")
        pasos += 1
        tokens += tokens_del_turno(turno.uso)
        registro.evento(
            "mensaje_modelo", paso=pasos, texto=turno.texto, stop_reason=turno.stop_reason,
            llamadas=[{"id": l.id, "herramienta": l.nombre, "entrada": l.entrada} for l in turno.llamadas],
            uso=turno.uso or None, tokens_acumulados=tokens, crudo=turno.crudo,
        )

        if tokens > limites.max_tokens:
            return resumen(False, "limite_tokens")
        if turno.stop_reason in PARADAS_TERMINALES:
            return resumen(False, f"stop_reason_{turno.stop_reason}")
        if turno.stop_reason == "max_tokens":
            cortes_seguidos += 1
            registro.evento("respuesta_cortada", paso=pasos, seguidas=cortes_seguidos)
            if cortes_seguidos >= MAX_CORTES_SEGUIDOS:
                return resumen(False, "stop_reason_max_tokens")
            modelo.descartar_turno_cortado()
            resultados = None
            continue
        cortes_seguidos = 0
        if not turno.llamadas:
            if mensaje_informe is not None and not congelado:
                congelado = True
                registro.evento("fase_informe", paso=pasos, mensaje=mensaje_informe)
                modelo.mensaje_usuario(mensaje_informe)
                resultados = None
                continue
            return resumen(True, "fin_del_agente")

        quedan = limites.max_pasos - pasos
        if aviso is not None and quedan == aviso[0]:
            texto = aviso[1].format(quedan=quedan)
            registro.evento("aviso_presupuesto", paso=pasos, quedan=quedan, mensaje=texto)
            modelo.agregar_aviso(texto)

        resultados = []
        for llamada in turno.llamadas:
            restante = limites.max_segundos - (reloj() - inicio)
            if restante <= 0:
                return resumen(False, "limite_tiempo")
            registro.evento("llamada_herramienta", paso=pasos, id=llamada.id,
                            herramienta=llamada.nombre, entrada=llamada.entrada)
            t0 = reloj()
            if congelado and not permitida_congelado(llamada):
                registro.evento("llamada_bloqueada", paso=pasos, id=llamada.id, herramienta=llamada.nombre)
                res = Resultado(llamada.id, CODIGO_CONGELADO, True)
            elif llamada.nombre == "preguntar_al_cliente" and cliente is not None:
                res = _preguntar(cliente, llamada, registro, pasos)
            else:
                res = ejecutor.ejecutar(llamada, timeout=min(limites.timeout_bash, restante))
            registro.evento("resultado_herramienta", paso=pasos, id=res.id, es_error=res.es_error,
                            contenido=res.contenido, segundos=round(reloj() - t0, 2))
            resultados.append(res)


def _preguntar(cliente, llamada: Llamada, registro: Registro, paso: int) -> Resultado:
    pregunta = llamada.entrada.get("pregunta")
    if not isinstance(pregunta, str) or not pregunta.strip():
        return Resultado(llamada.id, "Falta el parámetro 'pregunta' para preguntar_al_cliente.", True)
    r = cliente.preguntar(pregunta)
    registro.evento("pregunta_cliente", paso=paso, id=llamada.id, pregunta=pregunta,
                    respuesta=r["respuesta"], hechos_usados=r["hechos_usados"], valida=r["valida"],
                    errores=r.get("errores", []), uso=r.get("uso") or None, modelo=r.get("modelo"),
                    stop_reason=r.get("stop_reason"))
    return Resultado(llamada.id, r["respuesta"])
