"""Cómo se muestran las cosas: plata, JSON y líneas separadas por punto y coma."""

import json


class Resultado:
    """Lo que devuelve un comando: las líneas a imprimir y el código de salida.

    Se imprime recién cuando la transacción del comando se confirmó."""

    def __init__(self, lineas=None, codigo_de_salida=0):
        self.lineas = list(lineas or [])
        self.codigo_de_salida = codigo_de_salida


def plata(centavos):
    """Plata con punto decimal y exactamente dos decimales: 1234.50, 0.00."""
    signo = "-" if centavos < 0 else ""
    centavos = abs(centavos)
    return f"{signo}{centavos // 100}.{centavos % 100:02d}"


def linea(*campos):
    return ";".join(str(c) for c in campos)


def a_json(objeto):
    return json.dumps(objeto, ensure_ascii=False)
