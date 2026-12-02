"""Bucle del agente: corre en el host; las herramientas corren en el contenedor.

Límites por ejecución (spec: "Si se alcanza, la ejecución cuenta como no
terminada"): tokens totales, tiempo de reloj y cantidad de pasos del modelo.
"""

import time
from dataclasses import dataclass

from .herramientas import DEFINICIONES, Ejecutor
from .modelos.base import PARADAS_TERMINALES, Modelo, tokens_del_turno
from .registro import Registro


@dataclass
class Limites:
    max_tokens: int
    max_segundos: float
    max_pasos: int
    timeout_bash: float


def correr_bucle(modelo: Modelo, ejecutor: Ejecutor, sistema: str, instruccion: str,
                 limites: Limites, registro: Registro, reloj=time.monotonic) -> dict:
    """Devuelve {"terminada": bool, "motivo": str, "pasos", "tokens", "segundos"}."""
    inicio = reloj()
    tokens = 0
    pasos = 0

    def resumen(terminada, motivo):
        r = {"terminada": terminada, "motivo": motivo, "pasos": pasos, "tokens": tokens,
             "segundos": round(reloj() - inicio, 2)}
        registro.evento("fin", **r)
        return r

    registro.evento("inicio", modelo=modelo.nombre, limites=limites.__dict__,
                    sistema=sistema, instruccion=instruccion)
    modelo.iniciar(sistema, instruccion, DEFINICIONES)
    resultados = None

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
        if not turno.llamadas:
            return resumen(True, "fin_del_agente")

        resultados = []
        for llamada in turno.llamadas:
            restante = limites.max_segundos - (reloj() - inicio)
            if restante <= 0:
                return resumen(False, "limite_tiempo")
            registro.evento("llamada_herramienta", paso=pasos, id=llamada.id,
                            herramienta=llamada.nombre, entrada=llamada.entrada)
            t0 = reloj()
            res = ejecutor.ejecutar(llamada, timeout=min(limites.timeout_bash, restante))
            registro.evento("resultado_herramienta", paso=pasos, id=res.id, es_error=res.es_error,
                            contenido=res.contenido, segundos=round(reloj() - t0, 2))
            resultados.append(res)
