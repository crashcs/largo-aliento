"""Migración del inventario.csv del programa anterior a taller.db.

Solo corre cuando se crea la base (no había taller.db). Los repuestos pasan con
costo 0 y mínimo 0, y por cada uno con stock se anota una `entrada` con la
referencia `inventario anterior`, en orden de código. No es una operación que
se pueda deshacer (no se registra en `operaciones`). Después de confirmar la
transacción, el archivo se renombra a inventario.csv.migrado.
"""

import csv

from .errores import ErrorDeDatos
from .modelo import Repuesto

ARCHIVO_VIEJO = "inventario.csv"
SUFIJO_MIGRADO = ".migrado"
REFERENCIA = "inventario anterior"


def migrar_si_corresponde(almacen, carpeta):
    ruta = carpeta / ARCHIVO_VIEJO
    if not ruta.is_file():
        return
    repuestos = {}
    try:
        with open(ruta, encoding="utf-8", newline="") as f:
            for fila in csv.DictReader(f):
                codigo = (fila.get("codigo") or "").strip().upper()
                if not codigo:
                    continue
                stock = int(fila.get("stock") or 0)
                if stock < 0:
                    raise ValueError(f"stock negativo en {codigo}")
                # Si un código aparece dos veces, vale la última fila (como el
                # programa viejo, que cargaba el archivo en un diccionario).
                repuestos[codigo] = Repuesto(codigo, fila.get("descripcion") or "", stock)
    except (OSError, UnicodeDecodeError, ValueError, csv.Error) as e:
        raise ErrorDeDatos(f"no se pudo migrar {ruta}: {e}") from None

    for codigo in sorted(repuestos):
        r = repuestos[codigo]
        almacen.guardar_repuesto(r)
        if r.stock > 0:
            almacen.anotar_movimiento("entrada", r.codigo, r.stock, r.stock, REFERENCIA)


def marcar_migrado(carpeta):
    ruta = carpeta / ARCHIVO_VIEJO
    if ruta.is_file():
        ruta.replace(ruta.with_name(ARCHIVO_VIEJO + SUFIJO_MIGRADO))
