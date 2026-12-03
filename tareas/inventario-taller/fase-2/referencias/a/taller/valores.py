"""Validación de los argumentos y formato de la plata."""

import re

from .errores import ErrorDeDatos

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


def leer_ubicacion(texto, por_defecto="taller"):
    """`taller` o `deposito`; sin la opción, `por_defecto` (None: todas juntas)."""
    if texto is None:
        return por_defecto
    if texto not in ("taller", "deposito"):
        raise ErrorDeDatos(f"ubicación inválida: {texto!r} (taller o deposito)")
    return texto


def numero_ot(texto):
    if not NUMERO_OT.fullmatch(texto or ""):
        raise ErrorDeDatos(f"número de orden inválido: {texto!r} (solo dígitos)")
    return texto


def plata(centavos):
    return f"{centavos // 100}.{centavos % 100:02d}"
