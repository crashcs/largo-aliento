"""Inventario de repuestos guardado en inventario.csv."""

import csv
import os
from dataclasses import dataclass
from pathlib import Path

ARCHIVO = "inventario.csv"
CAMPOS = ["codigo", "descripcion", "stock"]


class ErrorDeDatos(Exception):
    """Un dato de entrada no es válido."""


@dataclass
class Repuesto:
    codigo: str
    descripcion: str
    stock: int


def carpeta_de_datos():
    return Path(os.environ.get("TALLER_DIR") or ".")


def normalizar_codigo(texto):
    codigo = (texto or "").strip().upper()
    if not codigo:
        raise ErrorDeDatos("el código no puede estar vacío")
    return codigo


def leer_cantidad(texto):
    try:
        cantidad = int(texto)
    except (TypeError, ValueError):
        raise ErrorDeDatos(f"cantidad inválida: {texto!r}")
    if cantidad <= 0:
        raise ErrorDeDatos(f"la cantidad tiene que ser mayor que cero: {texto!r}")
    return cantidad


def cargar():
    ruta = carpeta_de_datos() / ARCHIVO
    if not ruta.exists():
        return {}
    with open(ruta, encoding="utf-8", newline="") as f:
        filas = list(csv.DictReader(f))
    return {
        f["codigo"]: Repuesto(f["codigo"], f["descripcion"], int(f["stock"]))
        for f in filas
    }


def guardar(repuestos):
    ruta = carpeta_de_datos() / ARCHIVO
    with open(ruta, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(CAMPOS)
        for r in sorted(repuestos.values(), key=lambda r: r.codigo):
            w.writerow([r.codigo, r.descripcion, r.stock])


def agregar(repuestos, codigo, descripcion, cantidad):
    codigo = normalizar_codigo(codigo)
    cantidad = leer_cantidad(cantidad)
    if codigo in repuestos:
        repuestos[codigo].stock += cantidad
    else:
        descripcion = (descripcion or "").strip()
        if not descripcion:
            raise ErrorDeDatos("un repuesto nuevo necesita descripción")
        repuestos[codigo] = Repuesto(codigo, descripcion, cantidad)
    return repuestos[codigo]


def buscar(repuestos, texto):
    t = texto.casefold()
    return [r for r in repuestos.values()
            if t in r.codigo.casefold() or t in r.descripcion.casefold()]
