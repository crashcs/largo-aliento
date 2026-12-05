"""Modelo de reemplazo que reproduce una lista fija de llamadas a herramientas.

No llama a ninguna API. Sirve para las pruebas y para la demo de punta a punta.

Formato del guion (JSON):

    {
      "uso_por_turno": {"input_tokens": 0, "output_tokens": 0},   # opcional
      "turnos": [
        {"texto": "...", "llamadas": [{"herramienta": "bash", "entrada": {"command": "ls"}}]},
        {"texto": "Terminé."}
      ]
    }

Dentro de "entrada", un valor {"desde_archivo": "ruta"} se reemplaza por el
contenido de ese archivo (ruta relativa al archivo del guion). El guion vive en
el host, fuera del contenedor: es el "modelo", no el agente.
"""

import json
from pathlib import Path

from ..herramientas import Llamada, Resultado
from .base import Turno


def _resolver(valor, base: Path):
    if isinstance(valor, dict):
        if set(valor) == {"desde_archivo"}:
            return (base / valor["desde_archivo"]).read_text(encoding="utf-8")
        return {k: _resolver(v, base) for k, v in valor.items()}
    if isinstance(valor, list):
        return [_resolver(v, base) for v in valor]
    return valor


class ModeloGuion:
    nombre = "guion"

    def __init__(self, turnos: list[dict], uso_por_turno: dict | None = None, base: Path = Path(".")):
        self.turnos = turnos
        self.uso_por_turno = uso_por_turno or {}
        self.base = base
        self.i = 0
        self.resultados_recibidos: list[list[Resultado]] = []
        self.mensajes_recibidos: list[str] = []   # mensajes del arnés (fase de informe)
        self.avisos_recibidos: list[str] = []     # avisos de presupuesto (condición apretado)

    @classmethod
    def desde_archivo(cls, ruta: Path) -> "ModeloGuion":
        datos = json.loads(Path(ruta).read_text(encoding="utf-8"))
        return cls(datos["turnos"], datos.get("uso_por_turno"), Path(ruta).parent)

    def iniciar(self, sistema, instruccion, herramientas):
        self.i = 0

    def mensaje_usuario(self, texto):
        self.mensajes_recibidos.append(texto)

    def agregar_aviso(self, texto):
        self.avisos_recibidos.append(texto)

    def descartar_turno_cortado(self):
        self.cortes = getattr(self, "cortes", 0) + 1

    def paso(self, resultados):
        if resultados:
            self.resultados_recibidos.append(resultados)
        if self.i >= len(self.turnos):
            return Turno("(guion agotado)", [], "end_turn", dict(self.uso_por_turno))
        t = self.turnos[self.i]
        n = self.i
        self.i += 1
        llamadas = [
            Llamada(f"guion-{n}-{k}", c["herramienta"], _resolver(c.get("entrada", {}), self.base))
            for k, c in enumerate(t.get("llamadas", []))
        ]
        stop = t.get("stop_reason", "tool_use" if llamadas else "end_turn")
        return Turno(t.get("texto", ""), llamadas, stop, dict(self.uso_por_turno))
