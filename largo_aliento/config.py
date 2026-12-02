"""Rutas y valores por defecto del arnés."""

from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
TAREAS = RAIZ / "tareas"
EJECUCIONES = RAIZ / "ejecuciones"
DOCKERFILE_DIR = RAIZ / "docker" / "python"

IMAGEN = "largo-aliento/python:1"
MODELO_CLAUDE = "claude-sonnet-5-5"
MODELO_CLIENTE = "claude-haiku-5-5"   # cliente simulado (hito 2)
MODELO_JUEZ = "claude-sonnet-5-5"      # juez de la rúbrica (hito 2)

# Límites por ejecución para tareas S (se ajustan en el piloto, hito 4).
LIMITES_S = {
    "max_tokens": 2_000_000,   # suma de tokens de entrada y salida de todas las llamadas
    "max_segundos": 30 * 60,   # tiempo de reloj de toda la ejecución
    "max_pasos": 80,           # respuestas del modelo
    "timeout_bash": 120,       # segundos por comando
}

# Umbral de la regla de éxito (spec: "al menos el 90 % de las pruebas ocultas").
UMBRAL_OCULTAS = 0.90
