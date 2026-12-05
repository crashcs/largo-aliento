"""Interfaz del modelo que maneja el bucle del agente."""

from dataclasses import dataclass, field
from typing import Protocol

from ..herramientas import Llamada, Resultado

# Motivos de parada que cortan la ejecución sin ejecutar herramientas.
PARADAS_TERMINALES = {"refusal"}

# Con max_tokens la respuesta se cortó por el tope de salida de UN pedido y la última
# llamada puede venir truncada: no se ejecuta nada de ese turno, se descarta y se le
# avisa al modelo para que siga en pasos más chicos. Es un límite del arnés, no una
# falla del agente; solo corta la ejecución si se repite sin avanzar.
MAX_CORTES_SEGUIDOS = 3
AVISO_CORTE = (
    "[Aviso del arnés] Tu respuesta anterior superó el tope de salida de un solo mensaje y "
    "se descartó entera: no se ejecutó ninguna herramienta de ese mensaje. Seguí desde donde "
    "estabas en pasos más chicos: un archivo por llamada, y los archivos grandes en varias partes."
)


@dataclass
class Turno:
    texto: str
    llamadas: list[Llamada]
    stop_reason: str
    uso: dict = field(default_factory=dict)   # tokens de esta llamada, si el modelo los informa
    crudo: object = None                      # bloques tal como llegaron, para el registro


def tokens_del_turno(uso: dict) -> int:
    return sum(int(uso.get(k) or 0) for k in (
        "input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))


class Modelo(Protocol):
    nombre: str

    def iniciar(self, sistema: str, instruccion: str, herramientas: list[dict]) -> None: ...

    def paso(self, resultados: list[Resultado] | None) -> Turno: ...

    def descartar_turno_cortado(self) -> None: ...

    def mensaje_usuario(self, texto: str) -> None:
        """Agrega un mensaje del arnés (rol user) antes del próximo paso. Lo usa la fase
        de informe de la condición vaga."""
        ...

    def agregar_aviso(self, texto: str) -> None:
        """Un texto del arnés que va en el próximo mensaje, después de los resultados de las
        herramientas. Lo usa el aviso de presupuesto de la condición apretado."""
        ...
