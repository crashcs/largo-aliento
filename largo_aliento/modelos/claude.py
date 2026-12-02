"""Modelo real: Claude por la API de mensajes, con un bucle de herramientas propio.

Forma de las llamadas según la documentación del SDK de Python (skill claude-api):
- client.messages.create(model, max_tokens, system, tools, messages, cache_control)
- la respuesta trae bloques `text`, `tool_use` (id, name, input) y, en Sonnet 5.5,
  bloques `thinking`; se devuelve `response.content` sin tocar como turno del
  asistente (el pensamiento preservado exige no editarlo);
- los resultados vuelven en un mensaje `user` con bloques
  {"type": "tool_result", "tool_use_id", "content", "is_error"}, todos juntos;
- stop_reason: end_turn | tool_use | max_tokens | refusal | pause_turn | stop_sequence;
- usage: input_tokens, output_tokens, cache_creation_input_tokens, cache_read_input_tokens.

Decisiones para la evaluación:
- Sin `fallbacks` de rechazo: el skill los recomienda por defecto, pero en una
  evaluación harían que otro modelo resuelva parte de la ejecución sin que se
  note en el número. Un rechazo corta la ejecución (no terminada).
- Sin `thinking`, `temperature` ni `tool_choice` forzado: Sonnet 5.5 corre con
  pensamiento adaptativo por defecto y rechaza las otras variantes.
- La clave se lee solo de ANTHROPIC_API_KEY o de .env y se pasa explícita, para
  que el SDK no use otras credenciales de la máquina (perfiles de `ant auth`).
"""

import os
from pathlib import Path

from ..config import MODELO_CLAUDE, RAIZ
from ..herramientas import Llamada
from .base import Turno


def leer_clave(env=os.environ, archivo_env: Path = RAIZ / ".env") -> str:
    clave = env.get("ANTHROPIC_API_KEY", "").strip()
    if not clave and archivo_env.is_file():
        for linea in archivo_env.read_text(encoding="utf-8").splitlines():
            nombre, _, valor = linea.partition("=")
            if nombre.strip() == "ANTHROPIC_API_KEY":
                clave = valor.strip().strip('"').strip("'")
    if not clave:
        raise RuntimeError("Falta ANTHROPIC_API_KEY (variable de entorno o archivo .env en la raíz).")
    return clave


def crear_cliente_api(timeout: float = 300.0, max_retries: int = 2):
    """Cliente del SDK con la clave del arnés. Lo usan el agente, el cliente simulado y el juez.
    Tope por pedido: el límite de tiempo del bucle se revisa entre pasos, así que un pedido
    colgado puede pasarse a lo sumo timeout × (max_retries + 1)."""
    import anthropic  # solo se necesita para los modelos reales

    return anthropic.Anthropic(api_key=leer_clave(), timeout=timeout, max_retries=max_retries)


def _a_dict(bloque):
    if hasattr(bloque, "to_dict"):
        return bloque.to_dict()
    if hasattr(bloque, "model_dump"):
        return bloque.model_dump()
    return dict(bloque)


class ModeloClaude:
    def __init__(self, modelo: str = MODELO_CLAUDE, cliente=None, max_tokens_respuesta: int = 16000):
        self.nombre = modelo
        self.modelo = modelo
        self.max_tokens_respuesta = max_tokens_respuesta
        if cliente is None:
            cliente = crear_cliente_api()
        self.cliente = cliente
        self.mensajes: list[dict] = []

    def iniciar(self, sistema, instruccion, herramientas):
        self.sistema = sistema
        self.herramientas = [{**h, "strict": True} for h in herramientas]
        self.mensajes = [{"role": "user", "content": instruccion}]

    def paso(self, resultados):
        if resultados:
            self.mensajes.append({
                "role": "user",
                "content": [
                    {"type": "tool_result", "tool_use_id": r.id, "content": r.contenido, "is_error": r.es_error}
                    for r in resultados
                ],
            })
        respuesta = self.cliente.messages.create(
            model=self.modelo,
            max_tokens=self.max_tokens_respuesta,
            system=self.sistema,
            tools=self.herramientas,
            messages=self.mensajes,
            cache_control={"type": "ephemeral"},
        )
        self.mensajes.append({"role": "assistant", "content": respuesta.content})

        texto = "\n".join(b.text for b in respuesta.content if b.type == "text")
        llamadas = [Llamada(b.id, b.name, dict(b.input)) for b in respuesta.content if b.type == "tool_use"]
        u = respuesta.usage
        uso = {
            k: getattr(u, k, None) or 0
            for k in ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")
        }
        return Turno(
            texto=texto,
            llamadas=llamadas,
            stop_reason=respuesta.stop_reason,
            uso=uso,
            crudo={"id": getattr(respuesta, "id", None), "content": [_a_dict(b) for b in respuesta.content]},
        )
