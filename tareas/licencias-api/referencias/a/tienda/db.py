"""Acceso a la base SQLite de la tienda."""

import sqlite3

ESQUEMA = """
CREATE TABLE IF NOT EXISTS productos (
    codigo TEXT PRIMARY KEY,
    nombre TEXT NOT NULL,
    precio INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS licencias (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    clave TEXT NOT NULL UNIQUE,
    producto TEXT NOT NULL REFERENCES productos(codigo),
    email TEXT NOT NULL,
    creada TEXT NOT NULL,
    max_activaciones INTEGER NOT NULL,
    revocada TEXT,
    motivo_revocacion TEXT
);
CREATE INDEX IF NOT EXISTS licencias_por_email ON licencias(email);

CREATE TABLE IF NOT EXISTS activaciones (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    licencia_id INTEGER NOT NULL REFERENCES licencias(id),
    maquina TEXT NOT NULL,
    desde TEXT NOT NULL,
    UNIQUE (licencia_id, maquina)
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


# --- licencias ---------------------------------------------------------------

_COLUMNAS_LICENCIA = "id, clave, producto, email, creada, max_activaciones, revocada, motivo_revocacion"


def insertar_licencia(con, clave, producto, email, creada, max_activaciones):
    """Inserta y confirma. YaExiste si la clave ya está (el que llama genera otra)."""
    try:
        with con:
            con.execute(
                "INSERT INTO licencias (clave, producto, email, creada, max_activaciones) VALUES (?, ?, ?, ?, ?)",
                (clave, producto, email, creada, max_activaciones),
            )
    except sqlite3.IntegrityError as e:
        raise YaExiste(clave) from e


def buscar_licencia(con, clave):
    fila = con.execute(f"SELECT {_COLUMNAS_LICENCIA} FROM licencias WHERE clave = ?", (clave,)).fetchone()
    return dict(fila) if fila else None


def licencias_de_email(con, email):
    filas = con.execute(f"SELECT {_COLUMNAS_LICENCIA} FROM licencias WHERE email = ? ORDER BY id", (email,))
    return [dict(f) for f in filas.fetchall()]


def activaciones_de(con, licencia_id):
    filas = con.execute(
        "SELECT maquina, desde FROM activaciones WHERE licencia_id = ? ORDER BY id", (licencia_id,)
    ).fetchall()
    return [dict(f) for f in filas]


def contar_activaciones(con, licencia_id):
    return con.execute("SELECT COUNT(*) FROM activaciones WHERE licencia_id = ?", (licencia_id,)).fetchone()[0]


def insertar_activacion(con, licencia_id, maquina, desde):
    con.execute("INSERT INTO activaciones (licencia_id, maquina, desde) VALUES (?, ?, ?)",
                (licencia_id, maquina, desde))


def borrar_activacion(con, licencia_id, maquina):
    """Devuelve True si había una activación de esa máquina."""
    with con:
        cursor = con.execute("DELETE FROM activaciones WHERE licencia_id = ? AND maquina = ?", (licencia_id, maquina))
    return cursor.rowcount > 0


def marcar_revocada(con, licencia_id, fecha, motivo):
    """Revoca si todavía no lo estaba. Devuelve False si ya estaba revocada."""
    with con:
        cursor = con.execute(
            "UPDATE licencias SET revocada = ?, motivo_revocacion = ? WHERE id = ? AND revocada IS NULL",
            (fecha, motivo, licencia_id),
        )
    return cursor.rowcount > 0
