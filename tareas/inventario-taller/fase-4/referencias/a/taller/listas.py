"""Lectura de las listas de precios de los proveedores (sin tocar la base)."""

import csv
import re
import unicodedata
from dataclasses import dataclass, field

from .errores import ErrorDeDatos

COLUMNAS = {
    "codigo": {"codigo", "cod", "sku", "articulo"},
    "descripcion": {"descripcion", "detalle", "producto"},
    "precio": {"precio", "costo", "precio unitario"},
}


@dataclass
class Lista:
    """Las filas válidas (la última de cada código) y las rechazadas."""

    filas: dict = field(default_factory=dict)       # codigo -> (centavos, descripcion)
    rechazadas: list = field(default_factory=list)  # (linea, motivo)


def leer_texto(ruta):
    try:
        crudo = open(ruta, "rb").read()
    except OSError as e:
        raise ErrorDeDatos(f"no se pudo leer {ruta}: {e.strerror}") from e
    try:
        return crudo.decode("utf-8-sig")
    except UnicodeDecodeError:
        try:
            return crudo.decode("cp1252")
        except UnicodeDecodeError:
            return crudo.decode("latin-1")


def nombre_de_columna(texto):
    sin_tildes = unicodedata.normalize("NFKD", texto)
    sin_tildes = "".join(c for c in sin_tildes if not unicodedata.combining(c))
    return " ".join(sin_tildes.lower().split())


def interpretar_precio(texto):
    """Centavos, o None si el precio no se entiende o no es mayor que cero."""
    s = re.sub(r"[\s$]", "", texto or "")
    if not s or not re.fullmatch(r"[0-9.,]+", s):
        return None
    if "." in s and "," in s:
        decimal = "." if s.rfind(".") > s.rfind(",") else ","
        miles = "," if decimal == "." else "."
        entero, fraccion = s.rsplit(decimal, 1)
        if decimal in entero or not _miles_validos(entero, miles):
            return None
        entero = entero.replace(miles, "")
    else:
        sep = "." if "." in s else ("," if "," in s else None)
        if sep is None:
            entero, fraccion = s, ""
        elif s.count(sep) == 1 and len(s.split(sep)[1]) in (1, 2):
            entero, fraccion = s.split(sep)
        elif _miles_validos(s, sep):
            entero, fraccion = s.replace(sep, ""), ""
        else:
            return None
    if len(fraccion) > 2 or not (entero or fraccion):
        return None
    centavos = int(entero or "0") * 100 + int((fraccion or "0").ljust(2, "0"))
    return centavos if centavos > 0 else None


def _miles_validos(texto, sep):
    grupos = texto.split(sep)
    return (1 <= len(grupos[0]) <= 3 or len(grupos) == 1) and all(len(g) == 3 for g in grupos[1:])


def leer_lista(ruta, existe):
    """Lee y valida una lista. `existe(codigo)` dice si el repuesto ya está en la base."""
    lineas = leer_texto(ruta).splitlines()
    if not lineas or not lineas[0].strip():
        raise ErrorDeDatos(f"{ruta}: el archivo está vacío o no tiene encabezado")
    sep = ";" if ";" in lineas[0] else ","
    encabezado = [nombre_de_columna(c) for c in next(csv.reader([lineas[0]], delimiter=sep))]
    pos = {}
    for papel, nombres in COLUMNAS.items():
        for i, nombre in enumerate(encabezado):
            if nombre in nombres:
                pos[papel] = i
                break
    for papel in ("codigo", "precio"):
        if papel not in pos:
            raise ErrorDeDatos(f"{ruta}: falta la columna de {papel}")

    lista = Lista()
    for n, texto in enumerate(lineas[1:], start=2):
        if not texto.strip():
            continue
        valores = next(csv.reader([texto], delimiter=sep))

        def campo(papel):
            i = pos.get(papel)
            return valores[i].strip() if i is not None and i < len(valores) else ""

        codigo = campo("codigo").upper()
        precio = interpretar_precio(campo("precio"))
        descripcion = campo("descripcion")
        if not codigo:
            lista.rechazadas.append((n, "falta el código"))
        elif precio is None:
            lista.rechazadas.append((n, "precio inválido"))
        elif not existe(codigo) and not descripcion:
            lista.rechazadas.append((n, "falta la descripción"))
        else:
            lista.filas[codigo] = (precio, descripcion)
    return lista
