"""Lectura de las listas de precios de los proveedores.

Solo entiende el archivo (codificación, separador, columnas, precios); qué se
hace con cada fila lo decide la operación `Importar` (operaciones.py).

- Codificación: UTF-8 (con o sin BOM); si no es UTF-8 válido, Latin-1 de
  Windows (cp1252).
- Separador: `;` si el encabezado (primera línea) tiene alguno; si no, `,`.
  Los valores pueden venir entre comillas dobles.
- Columnas: se reconocen sin importar mayúsculas, tildes ni espacios
  alrededor. Si un mismo dato aparece en varias columnas, vale la primera.
- Líneas: se numeran contando el encabezado como 1 y contando las vacías. Las
  líneas vacías (o solo con espacios) se saltean; una línea que solo tiene
  separadores no está vacía: es una fila sin código y se rechaza.
"""

import csv
import re
import unicodedata
from dataclasses import dataclass, field

from .errores import ErrorDeDatos

COLUMNAS = {
    "codigo": ("codigo", "cod", "sku", "articulo"),
    "descripcion": ("descripcion", "detalle", "producto"),
    "precio": ("precio", "costo", "precio unitario"),
}


@dataclass
class FilaDeLista:
    linea: int
    codigo: str
    descripcion: str | None  # None si la lista no trae columna de descripción
    precio: str


@dataclass
class ListaDePrecios:
    filas: list = field(default_factory=list)


def leer_lista_de_precios(ruta):
    texto = _decodificar(_leer_bytes(ruta))
    if not texto.strip():
        raise ErrorDeDatos(f"el archivo {ruta} está vacío")
    lineas = texto.replace("\r\n", "\n").replace("\r", "\n").split("\n")

    separador = ";" if ";" in lineas[0] else ","
    encabezado = [_normalizar_columna(c) for c in _campos(lineas[0], separador)]
    indices = {}
    for dato, nombres in COLUMNAS.items():
        for i, columna in enumerate(encabezado):
            if columna in nombres:
                indices[dato] = i
                break
    faltan = [d for d in ("codigo", "precio") if d not in indices]
    if faltan:
        raise ErrorDeDatos(f"a la lista {ruta} le falta la columna de {' y de '.join(faltan)}")

    lista = ListaDePrecios()
    for numero, texto_linea in enumerate(lineas[1:], start=2):
        if not texto_linea.strip():
            continue
        campos = _campos(texto_linea, separador)

        def valor(dato):
            i = indices.get(dato)
            if i is None:
                return None
            return campos[i] if i < len(campos) else ""

        lista.filas.append(FilaDeLista(numero, valor("codigo"), valor("descripcion"), valor("precio")))
    return lista


def _leer_bytes(ruta):
    try:
        with open(ruta, "rb") as f:
            return f.read()
    except OSError as e:
        raise ErrorDeDatos(f"no se puede leer el archivo {ruta}: {e.strerror or e}") from None


def _decodificar(datos):
    try:
        return datos.decode("utf-8-sig")
    except UnicodeDecodeError:
        pass
    try:
        return datos.decode("cp1252")
    except UnicodeDecodeError:
        # cp1252 deja unos pocos bytes sin definir; Latin-1 los acepta todos.
        return datos.decode("latin-1")


def _campos(texto_linea, separador):
    try:
        return next(csv.reader([texto_linea], delimiter=separador), [])
    except csv.Error:
        return [texto_linea]


def _normalizar_columna(nombre):
    sin_tildes = "".join(
        c for c in unicodedata.normalize("NFKD", nombre) if not unicodedata.combining(c)
    )
    return " ".join(sin_tildes.replace("﻿", "").split()).lower()


# ------------------------------------------------------------------- precios

_SOLO_PRECIO = re.compile(r"[0-9.,]+")


def interpretar_precio(texto):
    """Convierte un precio de lista a centavos; None si no se entiende.

    Reglas del encargo: se ignoran `$` y espacios; si aparecen punto y coma, el
    de más a la derecha es el decimal y el otro separa miles; si aparece uno
    solo, una vez y seguido de uno o dos dígitos, es el decimal; si aparece
    seguido de tres dígitos o varias veces, separa miles. Nunca hay más de dos
    decimales. Los grupos de miles tienen que ser de tres dígitos.
    """
    t = re.sub(r"[\s$]", "", texto or "")
    if not t or not _SOLO_PRECIO.fullmatch(t):
        return None

    if "." in t and "," in t:
        decimal = "." if t.rfind(".") > t.rfind(",") else ","
        miles = "," if decimal == "." else "."
        entero, _, fraccion = t.rpartition(decimal)
        if decimal in entero or not 1 <= len(fraccion) <= 2:
            return None
        entero = _quitar_separador_de_miles(entero, miles)
    elif "." in t or "," in t:
        separador = "." if "." in t else ","
        partes = t.split(separador)
        if len(partes) == 2 and 1 <= len(partes[1]) <= 2:
            entero, fraccion = partes
        else:
            entero, fraccion = _quitar_separador_de_miles(t, separador), ""
    else:
        entero, fraccion = t, ""

    if entero is None or not (entero or fraccion):
        return None
    return int(entero or "0") * 100 + int(fraccion.ljust(2, "0") or "0")


def _quitar_separador_de_miles(texto, separador):
    partes = texto.split(separador)
    if len(partes) > 1 and (not partes[0] or any(len(p) != 3 for p in partes[1:])):
        return None
    return "".join(partes)
