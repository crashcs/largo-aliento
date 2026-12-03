"""Los dos tipos de error del encargo, con su código de salida."""


class ErrorDeDatos(Exception):
    """El pedido está mal o se refiere a algo que no existe (código 2)."""

    codigo_salida = 2


class NoSePuede(Exception):
    """El pedido está bien, pero el estado no lo permite (código 3)."""

    codigo_salida = 3
