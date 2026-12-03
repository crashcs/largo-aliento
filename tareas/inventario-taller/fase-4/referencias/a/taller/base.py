"""La base SQLite: dónde está, el esquema, la migración del inventario.csv
viejo, la actualización de bases de versiones anteriores y el diario de
operaciones que usa `deshacer`.

Deshacer funciona con "imágenes previas": antes de cambiar por primera vez una
fila dentro de una operación, se guarda cómo estaba (o que no existía). Para
deshacer, se restauran esas filas en orden inverso y se anotan en el historial
las líneas `deshacer` que revierten las de la operación.
"""

import csv
import json
import os
import sqlite3
from datetime import datetime
from pathlib import Path

from .errores import ErrorDeDatos, NoSePuede

ARCHIVO_BASE = "taller.db"
ARCHIVO_VIEJO = "inventario.csv"

TALLER = "taller"
DEPOSITO = "deposito"
CAMIONETA = "camioneta"
UBICACIONES = (TALLER, DEPOSITO, CAMIONETA)

# Columnas que se agregaron después de la primera versión de la base. Una base
# vieja las recibe la primera vez que se abre (todo lo que había queda en el taller).
COLUMNAS_NUEVAS = {
    "repuestos": [("deposito", "INTEGER NOT NULL DEFAULT 0 CHECK (deposito >= 0)"),
                  ("camioneta", "INTEGER NOT NULL DEFAULT 0 CHECK (camioneta >= 0)")],
    "historial": [("ubicacion", "TEXT NOT NULL DEFAULT 'taller'")],
}

# Tablas que se agregaron después (pedidos a proveedores). Una base vieja las
# recibe vacías la primera vez que se abre.
TABLAS_NUEVAS = {
    "pedidos": """CREATE TABLE pedidos (
    numero TEXT PRIMARY KEY,
    estado TEXT NOT NULL,                     -- abierto, recibido o cancelado
    proveedor TEXT NOT NULL
)""",
    "renglones": """CREATE TABLE renglones (
    numero TEXT NOT NULL,                     -- del pedido
    codigo TEXT NOT NULL,
    pedido INTEGER NOT NULL,                  -- cantidad pedida
    recibido INTEGER NOT NULL DEFAULT 0,
    precio INTEGER NOT NULL,                  -- centavos por unidad
    PRIMARY KEY (numero, codigo)
)""",
}

ESQUEMA = """
CREATE TABLE repuestos (
    codigo TEXT PRIMARY KEY,
    descripcion TEXT NOT NULL,
    stock INTEGER NOT NULL CHECK (stock >= 0),
    minimo INTEGER NOT NULL DEFAULT 0,
    costo INTEGER NOT NULL DEFAULT 0,         -- centavos
    deposito INTEGER NOT NULL DEFAULT 0 CHECK (deposito >= 0),  -- parte del stock que está en el depósito
    camioneta INTEGER NOT NULL DEFAULT 0 CHECK (camioneta >= 0)  -- y la que está en la camioneta
);
CREATE TABLE ordenes (
    numero TEXT PRIMARY KEY,
    estado TEXT NOT NULL,
    detalle TEXT NOT NULL DEFAULT ''
);
CREATE TABLE reservas (
    numero TEXT NOT NULL,
    codigo TEXT NOT NULL,
    reservado INTEGER NOT NULL,
    consumido INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (numero, codigo)
);
CREATE TABLE historial (
    numero INTEGER PRIMARY KEY AUTOINCREMENT,
    fecha TEXT NOT NULL,
    tipo TEXT NOT NULL,
    codigo TEXT NOT NULL,
    cantidad INTEGER NOT NULL,
    stock INTEGER NOT NULL,
    referencia TEXT NOT NULL,
    operacion INTEGER,                        -- NULL en la migración
    ubicacion TEXT NOT NULL DEFAULT 'taller'
);
CREATE TABLE operaciones (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL,
    deshecha INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE imagenes (
    operacion INTEGER NOT NULL,
    orden INTEGER NOT NULL,
    tabla TEXT NOT NULL,
    clave TEXT NOT NULL,                      -- JSON con la clave primaria
    fila TEXT,                                -- JSON de la fila previa, NULL si no existía
    PRIMARY KEY (operacion, tabla, clave)
);
""" + ";\n".join(TABLAS_NUEVAS.values())

# Clave primaria de cada tabla que puede cambiar una operación.
CLAVES = {
    "repuestos": ("codigo",),
    "ordenes": ("numero",),
    "reservas": ("numero", "codigo"),
    "pedidos": ("numero",),
    "renglones": ("numero", "codigo"),
}


def carpeta_de_datos():
    return Path(os.environ.get("TALLER_DIR") or ".")


def abrir():
    """Abre (o crea) taller.db; la primera vez migra el inventario.csv viejo."""
    carpeta = carpeta_de_datos()
    ruta = carpeta / ARCHIVO_BASE
    viejo = carpeta / ARCHIVO_VIEJO
    nueva = not ruta.exists()
    try:
        con = sqlite3.connect(ruta, isolation_level=None)
    except sqlite3.Error as e:
        raise ErrorDeDatos(f"no se pudo abrir {ruta}: {e}") from e
    con.row_factory = sqlite3.Row
    if nueva:
        try:
            con.execute("BEGIN")
            for sentencia in ESQUEMA.split(";"):
                if sentencia.strip():
                    con.execute(sentencia)
            if viejo.exists():
                migrar(con, viejo)
            con.execute("COMMIT")
        except Exception:
            if con.in_transaction:
                con.execute("ROLLBACK")
            con.close()
            ruta.unlink(missing_ok=True)
            raise
        if viejo.exists():
            viejo.rename(carpeta / (ARCHIVO_VIEJO + ".migrado"))
    else:
        actualizar_esquema(con)
    return con


def actualizar_esquema(con):
    """Agrega a una base de una versión anterior las columnas y las tablas que le faltan."""
    faltan = []
    for tabla, columnas in COLUMNAS_NUEVAS.items():
        existentes = {f["name"] for f in con.execute(f"PRAGMA table_info({tabla})")}
        faltan += [(tabla, nombre, tipo) for nombre, tipo in columnas if nombre not in existentes]
    tablas = {f["name"] for f in con.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    faltan_tablas = [sql for tabla, sql in TABLAS_NUEVAS.items() if tabla not in tablas]
    if not faltan and not faltan_tablas:
        return
    con.execute("BEGIN IMMEDIATE")
    try:
        for tabla, nombre, tipo in faltan:
            con.execute(f"ALTER TABLE {tabla} ADD COLUMN {nombre} {tipo}")
        for sql in faltan_tablas:
            con.execute(sql)
        con.execute("COMMIT")
    except Exception:
        con.execute("ROLLBACK")
        con.close()
        raise


def migrar(con, ruta):
    """Pasa el inventario.csv del programa viejo a la base (no se puede deshacer)."""
    try:
        with open(ruta, encoding="utf-8", newline="") as f:
            filas = list(csv.DictReader(f))
    except (OSError, UnicodeDecodeError) as e:
        raise ErrorDeDatos(f"no se pudo leer {ruta}: {e}") from e
    repuestos = {}
    for n, fila in enumerate(filas, start=2):
        codigo = (fila.get("codigo") or "").strip().upper()
        if not codigo:
            continue
        try:
            stock = int(fila.get("stock") or "")
        except ValueError:
            raise ErrorDeDatos(f"{ruta}, línea {n}: stock inválido")
        if stock < 0:
            raise ErrorDeDatos(f"{ruta}, línea {n}: stock negativo")
        repuestos[codigo] = ((fila.get("descripcion") or "").strip(), stock)
    for codigo in sorted(repuestos):
        descripcion, stock = repuestos[codigo]
        con.execute("INSERT INTO repuestos (codigo, descripcion, stock) VALUES (?, ?, ?)",
                    (codigo, descripcion, stock))
        if stock > 0:
            anotar(con, None, "entrada", codigo, stock, stock, "inventario anterior")


class Transaccion:
    """Un comando = una transacción. Si algo falla, no queda nada a medias."""

    def __init__(self, con):
        self.con = con

    def __enter__(self):
        self.con.execute("BEGIN IMMEDIATE")
        return self.con

    def __exit__(self, tipo, valor, tb):
        if tipo is None:
            self.con.execute("COMMIT")
        else:
            self.con.execute("ROLLBACK")
        return False


# --- historial --------------------------------------------------------------

def anotar(con, operacion, tipo, codigo, cantidad, stock, referencia, ubicacion=TALLER):
    """`stock`: cómo quedó el stock del repuesto en esa ubicación."""
    fecha = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    con.execute(
        "INSERT INTO historial (fecha, tipo, codigo, cantidad, stock, referencia, operacion, ubicacion)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (fecha, tipo, codigo, cantidad, stock, referencia, operacion, ubicacion),
    )


# --- diario de operaciones ----------------------------------------------------

def empezar_operacion(con, nombre):
    return con.execute("INSERT INTO operaciones (nombre) VALUES (?)", (nombre,)).lastrowid


def descartar_si_vacia(con, operacion):
    """Una operación que no tocó ninguna fila no cuenta para deshacer."""
    hay = con.execute("SELECT 1 FROM imagenes WHERE operacion = ? LIMIT 1", (operacion,)).fetchone()
    if not hay:
        con.execute("DELETE FROM operaciones WHERE id = ?", (operacion,))


def recordar(con, operacion, tabla, **clave):
    """Guarda la fila tal como está antes del primer cambio en esta operación."""
    columnas = CLAVES[tabla]
    valores = [clave[c] for c in columnas]
    donde = " AND ".join(f"{c} = ?" for c in columnas)
    fila = con.execute(f"SELECT * FROM {tabla} WHERE {donde}", valores).fetchone()
    orden = con.execute("SELECT COUNT(*) FROM imagenes WHERE operacion = ?", (operacion,)).fetchone()[0]
    con.execute(
        "INSERT OR IGNORE INTO imagenes (operacion, orden, tabla, clave, fila) VALUES (?, ?, ?, ?, ?)",
        (operacion, orden, tabla, json.dumps(valores), json.dumps(dict(fila)) if fila else None),
    )


def deshacer_ultima(con):
    """Restaura las filas de la última operación no deshecha y anota en el
    historial las líneas que la revierten. Devuelve el nombre de la operación."""
    op = con.execute(
        "SELECT id, nombre FROM operaciones WHERE deshecha = 0 ORDER BY id DESC LIMIT 1"
    ).fetchone()
    if op is None:
        raise NoSePuede("no hay nada para deshacer")

    lineas = con.execute(
        "SELECT numero, codigo, cantidad, stock, ubicacion FROM historial WHERE operacion = ? ORDER BY numero DESC",
        (op["id"],),
    ).fetchall()
    for linea in lineas:
        anotar(con, None, "deshacer", linea["codigo"], -linea["cantidad"],
               linea["stock"] - linea["cantidad"], f"deshace {linea['numero']}", linea["ubicacion"])

    imagenes = con.execute(
        "SELECT tabla, clave, fila FROM imagenes WHERE operacion = ? ORDER BY orden DESC",
        (op["id"],),
    ).fetchall()
    for img in imagenes:
        tabla = img["tabla"]
        columnas = CLAVES[tabla]
        donde = " AND ".join(f"{c} = ?" for c in columnas)
        con.execute(f"DELETE FROM {tabla} WHERE {donde}", json.loads(img["clave"]))
        if img["fila"] is not None:
            fila = json.loads(img["fila"])
            nombres = ", ".join(fila)
            marcas = ", ".join("?" for _ in fila)
            con.execute(f"INSERT INTO {tabla} ({nombres}) VALUES ({marcas})", list(fila.values()))

    con.execute("UPDATE operaciones SET deshecha = 1 WHERE id = ?", (op["id"],))
    return op["nombre"]
