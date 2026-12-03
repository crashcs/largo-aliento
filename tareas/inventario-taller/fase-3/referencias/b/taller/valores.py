"""Lectura y validación de los valores que llegan por la línea de comandos."""

import re

from .errores import ErrorDeDatos
from .modelo import TALLER, UBICACIONES

_SOLO_DIGITOS = re.compile(r"[0-9]+")


def normalizar_codigo(texto):
    """Los códigos no distinguen mayúsculas: se guardan en mayúsculas y sin
    espacios alrededor. Un código vacío no es válido."""
    codigo = (texto or "").strip().upper()
    if not codigo:
        raise ErrorDeDatos("el código no puede estar vacío")
    return codigo


def _entero(texto):
    try:
        return int(texto)
    except (TypeError, ValueError):
        raise ErrorDeDatos(f"cantidad inválida: {texto!r}") from None


def leer_cantidad(texto):
    """Entero mayor que cero (misma regla que el programa original)."""
    cantidad = _entero(texto)
    if cantidad <= 0:
        raise ErrorDeDatos(f"la cantidad tiene que ser mayor que cero: {texto!r}")
    return cantidad


def leer_cantidad_o_cero(texto):
    """Entero 0 o mayor."""
    cantidad = _entero(texto)
    if cantidad < 0:
        raise ErrorDeDatos(f"la cantidad no puede ser negativa: {texto!r}")
    return cantidad


def leer_ubicacion(texto, por_defecto=TALLER):
    """`taller` o `deposito`. Sin la opción, `por_defecto` (None: las dos juntas)."""
    if texto is None:
        return por_defecto
    if texto not in UBICACIONES:
        raise ErrorDeDatos(f"ubicación inválida: {texto!r} (puede ser {' o '.join(UBICACIONES)})")
    return texto


def leer_numero_de_orden(texto, que="orden"):
    """El número de la orden de papel (o de un pedido): solo dígitos (se guarda como texto)."""
    if texto is None or not _SOLO_DIGITOS.fullmatch(texto):
        raise ErrorDeDatos(f"número de {que} inválido (solo dígitos): {texto!r}")
    return texto


def leer_numero_de_pedido(texto):
    return leer_numero_de_orden(texto, "pedido")


def leer_precio(texto):
    """Precio escrito como en las listas de proveedores, mayor que cero; en centavos."""
    from .listas_precios import interpretar_precio

    centavos = interpretar_precio(texto)
    if centavos is None or centavos <= 0:
        raise ErrorDeDatos(f"precio inválido (tiene que ser mayor que cero): {texto!r}")
    return centavos


def leer_texto_obligatorio(texto, nombre):
    valor = (texto or "").strip()
    if not valor:
        raise ErrorDeDatos(f"{nombre} no puede estar vacío")
    return valor


def leer_texto_opcional(texto):
    return (texto or "").strip()


def leer_usados(textos, opcion="--usado"):
    """Lee los `--usado CODIGO=CANTIDAD` de `ot cerrar` (o los `--llego` de
    `pedido recibir`): {codigo: cantidad}."""
    usados = {}
    for texto in textos or []:
        codigo, signo, cantidad = texto.rpartition("=")
        if not signo:
            raise ErrorDeDatos(f"{opcion} mal escrito (se espera CODIGO=CANTIDAD): {texto!r}")
        codigo = normalizar_codigo(codigo)
        if codigo in usados:
            raise ErrorDeDatos(f"{opcion} repetido para {codigo}")
        usados[codigo] = leer_cantidad_o_cero(cantidad)
    return usados
