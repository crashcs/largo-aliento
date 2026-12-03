"""Errores del programa y el código de salida que corresponde a cada uno.

- ErrorDeDatos (sale con 2): el pedido está mal (argumento inválido, repuesto u
  orden que no existe, archivo que no se puede usar).
- ErrorDeEstado (sale con 3): el pedido está bien pero no se puede hacer por
  cómo están las cosas (no alcanza el disponible, orden no abierta, etc.).

En ambos casos el comando no cambia nada: la transacción se deshace.
"""


class ErrorDelTaller(Exception):
    codigo_de_salida = 1


class ErrorDeDatos(ErrorDelTaller):
    """Un dato de entrada no es válido o se refiere a algo que no existe."""

    codigo_de_salida = 2


class ErrorDeEstado(ErrorDelTaller):
    """El pedido es válido pero el estado actual no permite hacerlo."""

    codigo_de_salida = 3
