"""Acceso a la base SQLite de la tienda."""

import sqlite3

from .licencias.repositorio import ESQUEMA as ESQUEMA_LICENCIAS

ESQUEMA = """
CREATE TABLE IF NOT EXISTS productos (
    codigo TEXT PRIMARY KEY,
    nombre TEXT NOT NULL,
    precio INTEGER NOT NULL
);
"""


class YaExiste(Exception):
    """Se intentó crear algo con una clave que ya está en la base."""


def conectar(ruta):
    con = sqlite3.connect(ruta, timeout=10)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con


def preparar(ruta):
    """Crea las tablas que falten. Se llama una vez al arrancar."""
    con = conectar(ruta)
    try:
        con.executescript(ESQUEMA)
        con.executescript(ESQUEMA_LICENCIAS)
        con.commit()
    finally:
        con.close()


def listar_productos(con):
    filas = con.execute("SELECT codigo, nombre, precio FROM productos ORDER BY codigo").fetchall()
    return [dict(f) for f in filas]


def buscar_producto(con, codigo):
    fila = con.execute("SELECT codigo, nombre, precio FROM productos WHERE codigo = ?", (codigo,)).fetchone()
    return dict(fila) if fila else None


def crear_producto(con, codigo, nombre, precio):
    try:
        with con:
            con.execute("INSERT INTO productos (codigo, nombre, precio) VALUES (?, ?, ?)", (codigo, nombre, precio))
    except sqlite3.IntegrityError as e:
        raise YaExiste(codigo) from e
    return {"codigo": codigo, "nombre": nombre, "precio": precio}
