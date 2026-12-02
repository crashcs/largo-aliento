"""Interfaz del modelo que maneja el bucle del agente."""

from dataclasses import dataclass, field
from typing import Protocol

from ..herramientas import Llamada, Resultado

# Motivos de parada que cortan la ejecución sin ejecutar herramientas:
# con max_tokens la última llamada puede venir truncada; refusal es un rechazo.
PARADAS_TERMINALES = {"max_tokens", "refusal"}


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
