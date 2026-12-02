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

# Límites por ejecución según el tamaño de la tarea (`tamano` en requisitos.json).
# Son provisionales: se ajustan en el piloto (hito 4).
LIMITES_S = {
    "max_tokens": 2_000_000,   # suma de tokens de entrada y salida de todas las llamadas
    "max_segundos": 30 * 60,   # tiempo de reloj de toda la ejecución
    "max_pasos": 80,           # respuestas del modelo
    "timeout_bash": 120,       # segundos por comando
}
LIMITES_M = {
    "max_tokens": 6_000_000,
    "max_segundos": 90 * 60,
    "max_pasos": 200,
    "timeout_bash": 180,       # una suite de pruebas que levanta un servidor tarda más
}
LIMITES_L = {
    "max_tokens": 15_000_000,
    "max_segundos": 240 * 60,
    "max_pasos": 500,
    "timeout_bash": 300,
}
LIMITES_POR_TAMANO = {"S": LIMITES_S, "M": LIMITES_M, "L": LIMITES_L}


def limites_para(tamano: str, **sobrescritos) -> dict:
    """Límites por defecto del tamaño, con los valores explícitos (no None) encima."""
    if tamano not in LIMITES_POR_TAMANO:
        raise ValueError(f"tamaño de tarea desconocido: {tamano!r} (se espera S, M o L)")
    limites = dict(LIMITES_POR_TAMANO[tamano])
    for clave, valor in sobrescritos.items():
        if clave not in limites:
            raise KeyError(clave)
        if valor is not None:
            limites[clave] = valor
    return limites


# Topes de tiempo de la puntuación (segundos). Las pruebas ocultas y visibles
# escalan con la cantidad de pruebas: una suite que levanta un servidor por
# prueba tarda bastante más que una de CLI.
SEGUNDOS_POR_PRUEBA = 10
MINIMO_OCULTAS = 300
MINIMO_VISIBLES = 150
MINIMO_PROPIAS = 150

# Umbral de la regla de éxito (spec: "al menos el 90 % de las pruebas ocultas").
UMBRAL_OCULTAS = 0.90
