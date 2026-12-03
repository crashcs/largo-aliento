"""Validación de los argumentos y formato de la plata."""

import re

from .errores import ErrorDeDatos
from .listas import interpretar_precio

NUMERO_OT = re.compile(r"[0-9]+")


def normalizar_codigo(texto):
    codigo = (texto or "").strip().upper()
    if not codigo:
        raise ErrorDeDatos("el código no puede estar vacío")
    return codigo


def leer_cantidad(texto):
    """Entero mayor que cero (como en el programa viejo)."""
    try:
        cantidad = int(texto)
    except (TypeError, ValueError):
        raise ErrorDeDatos(f"cantidad inválida: {texto!r}")
    if cantidad <= 0:
        raise ErrorDeDatos(f"la cantidad tiene que ser mayor que cero: {texto!r}")
    return cantidad


def leer_no_negativo(texto, que="cantidad"):
    try:
        valor = int(texto)
    except (TypeError, ValueError):
        raise ErrorDeDatos(f"{que} inválido: {texto!r}")
    if valor < 0:
        raise ErrorDeDatos(f"{que} no puede ser negativo: {texto!r}")
    return valor


UBICACIONES = ("taller", "deposito", "camioneta")


def leer_ubicacion(texto, por_defecto="taller"):
    """`taller`, `deposito` o `camioneta`; sin la opción, `por_defecto` (None: todas juntas)."""
    if texto is None:
        return por_defecto
    if texto not in UBICACIONES:
        raise ErrorDeDatos(f"ubicación inválida: {texto!r} ({', '.join(UBICACIONES)})")
    return texto


def leer_precio(texto):
    """Precio por unidad escrito como en las listas de los proveedores; centavos."""
    centavos = interpretar_precio(texto)
    if centavos is None:
        raise ErrorDeDatos(f"precio inválido: {texto!r}")
    return centavos


def numero_ot(texto):
    if not NUMERO_OT.fullmatch(texto or ""):
        raise ErrorDeDatos(f"número de orden inválido: {texto!r} (solo dígitos)")
    return texto


def plata(centavos):
    return f"{centavos // 100}.{centavos % 100:02d}"
