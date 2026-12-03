"""El `Almacen`: acceso a la base SQLite `taller.db`.

Es la única parte del programa que escribe SQL. Traduce entre las filas de la
base y las clases de modelo.py, y maneja las transacciones: cada comando corre
dentro de una sola transacción, así si algo falla no queda nada a medias.
"""

import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from .errores import ErrorDeDatos
from .modelo import (ABIERTA, ABIERTO, TALLER, UBICACION_DE_LAS_ORDENES, Movimiento, OrdenDeTrabajo, Pedido, Renglon,
                     Repuesto, Reserva)

ARCHIVO_BASE = "taller.db"

ESQUEMA = [
    """CREATE TABLE IF NOT EXISTS repuestos (
        codigo      TEXT PRIMARY KEY,
        descripcion TEXT NOT NULL,
        stock       INTEGER NOT NULL CHECK (stock >= 0),
        minimo      INTEGER NOT NULL DEFAULT 0 CHECK (minimo >= 0),
        costo       INTEGER NOT NULL DEFAULT 0 CHECK (costo >= 0)
    )""",
    """CREATE TABLE IF NOT EXISTS ordenes (
        numero  TEXT PRIMARY KEY,
        estado  TEXT NOT NULL,
        detalle TEXT NOT NULL DEFAULT ''
    )""",
    """CREATE TABLE IF NOT EXISTS reservas (
        orden     TEXT NOT NULL,
        codigo    TEXT NOT NULL,
        reservado INTEGER NOT NULL CHECK (reservado >= 0),
        consumido INTEGER NOT NULL CHECK (consumido >= 0),
        PRIMARY KEY (orden, codigo)
    )""",
    # Operaciones que se pueden deshacer, con lo necesario para revertirlas.
    """CREATE TABLE IF NOT EXISTS operaciones (
        id       INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre   TEXT NOT NULL,
        fecha    TEXT NOT NULL,
        datos    TEXT NOT NULL DEFAULT '{}',
        deshecha INTEGER NOT NULL DEFAULT 0
    )""",
    # El historial: nunca se borra ni se modifica una línea.
    """CREATE TABLE IF NOT EXISTS movimientos (
        numero     INTEGER PRIMARY KEY AUTOINCREMENT,
        fecha      TEXT NOT NULL,
        tipo       TEXT NOT NULL,
        codigo     TEXT NOT NULL,
        cantidad   INTEGER NOT NULL,
        stock      INTEGER NOT NULL,
        referencia TEXT NOT NULL DEFAULT '',
        operacion  INTEGER,
        ubicacion  TEXT NOT NULL DEFAULT 'taller'
    )""",
    # Stock de cada repuesto en cada ubicación (taller, deposito). En
    # `repuestos.stock` queda el total.
    """CREATE TABLE IF NOT EXISTS existencias (
        codigo    TEXT NOT NULL,
        ubicacion TEXT NOT NULL,
        stock     INTEGER NOT NULL CHECK (stock >= 0),
        PRIMARY KEY (codigo, ubicacion)
    )""",
    # Pedidos a proveedores (se crean también en una base de una versión
    # anterior: todo el esquema es CREATE TABLE IF NOT EXISTS y corre al abrir).
    """CREATE TABLE IF NOT EXISTS pedidos (
        numero    TEXT PRIMARY KEY,
        proveedor TEXT NOT NULL,
        estado    TEXT NOT NULL
    )""",
    """CREATE TABLE IF NOT EXISTS renglones_de_pedido (
        pedido   TEXT NOT NULL,
        codigo   TEXT NOT NULL,
        cantidad INTEGER NOT NULL CHECK (cantidad > 0),
        precio   INTEGER NOT NULL CHECK (precio > 0),
        recibido INTEGER NOT NULL DEFAULT 0 CHECK (recibido >= 0),
        PRIMARY KEY (pedido, codigo)
    )""",
]


def carpeta_de_datos():
    return Path(os.environ.get("TALLER_DIR") or ".")


def ahora():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


class RegistroDeOperacion:
    """Una fila de la tabla `operaciones`."""

    def __init__(self, id, nombre, datos):
        self.id = id
        self.nombre = nombre
        self.datos = datos


class Almacen:
    def __init__(self, conexion):
        self._db = conexion

    # ---------------------------------------------------------------- apertura

    @classmethod
    def abrir(cls, carpeta=None):
        """Abre (o crea) taller.db en la carpeta de datos.

        Si la base no existía y hay un inventario.csv, lo migra (ver
        migracion.py). La creación y la migración van en su propia transacción.
        """
        carpeta = Path(carpeta) if carpeta is not None else carpeta_de_datos()
        ruta = carpeta / ARCHIVO_BASE
        era_nueva = not ruta.exists()
        if era_nueva:
            from . import migracion
        try:
            conexion = sqlite3.connect(ruta, isolation_level=None)
        except sqlite3.Error as e:
            raise ErrorDeDatos(f"no se puede abrir {ruta}: {e}") from None
        almacen = cls(conexion)
        try:
            with almacen.transaccion():
                sin_ubicaciones = not era_nueva and not almacen._hay_tabla("existencias")
                for sentencia in ESQUEMA:
                    conexion.execute(sentencia)
                if sin_ubicaciones:
                    almacen._pasar_a_ubicaciones()
                if era_nueva:
                    migracion.migrar_si_corresponde(almacen, carpeta)
        except Exception:
            conexion.close()
            if era_nueva:
                ruta.unlink(missing_ok=True)
            raise
        if era_nueva:
            migracion.marcar_migrado(carpeta)
        return almacen

    def _hay_tabla(self, nombre):
        return self._db.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (nombre,)
        ).fetchone() is not None

    def _pasar_a_ubicaciones(self):
        """Una base de antes de las ubicaciones: todo lo que había está en el taller."""
        columnas = {f[1] for f in self._db.execute("PRAGMA table_info(movimientos)")}
        if "ubicacion" not in columnas:
            self._db.execute(
                "ALTER TABLE movimientos ADD COLUMN ubicacion TEXT NOT NULL DEFAULT 'taller'")
        self._db.execute(
            "INSERT INTO existencias (codigo, ubicacion, stock)"
            " SELECT codigo, ?, stock FROM repuestos WHERE stock > 0", (TALLER,))

    def cerrar(self):
        self._db.close()

    @contextmanager
    def transaccion(self):
        self._db.execute("BEGIN IMMEDIATE")
        try:
            yield self
        except BaseException:
            self._db.execute("ROLLBACK")
            raise
        else:
            self._db.execute("COMMIT")

    # --------------------------------------------------------------- repuestos

    def repuesto(self, codigo):
        fila = self._db.execute(
            "SELECT codigo, descripcion, stock, minimo, costo FROM repuestos WHERE codigo = ?",
            (codigo,),
        ).fetchone()
        if fila is None:
            return None
        r = Repuesto(*fila)
        r.ubicaciones = dict(self._db.execute(
            "SELECT ubicacion, stock FROM existencias WHERE codigo = ?", (codigo,)).fetchall())
        return r

    def repuesto_existente(self, codigo):
        r = self.repuesto(codigo)
        if r is None:
            raise ErrorDeDatos(f"no existe el repuesto {codigo}")
        return r

    def repuestos(self):
        """Todos los repuestos, ordenados por código."""
        filas = self._db.execute(
            "SELECT codigo, descripcion, stock, minimo, costo FROM repuestos ORDER BY codigo"
        ).fetchall()
        ubicaciones = {}
        for codigo, ubicacion, stock in self._db.execute(
                "SELECT codigo, ubicacion, stock FROM existencias"):
            ubicaciones.setdefault(codigo, {})[ubicacion] = stock
        repuestos = [Repuesto(*f) for f in filas]
        for r in repuestos:
            r.ubicaciones = ubicaciones.get(r.codigo, {})
        return repuestos

    def guardar_repuesto(self, r):
        self._db.execute(
            """INSERT INTO repuestos (codigo, descripcion, stock, minimo, costo)
               VALUES (?, ?, ?, ?, ?)
               ON CONFLICT (codigo) DO UPDATE SET descripcion = excluded.descripcion,
                 stock = excluded.stock, minimo = excluded.minimo, costo = excluded.costo""",
            (r.codigo, r.descripcion, r.stock, r.minimo, r.costo),
        )
        self._db.execute("DELETE FROM existencias WHERE codigo = ?", (r.codigo,))
        self._db.executemany(
            "INSERT INTO existencias (codigo, ubicacion, stock) VALUES (?, ?, ?)",
            [(r.codigo, u, s) for u, s in r.ubicaciones.items() if s],
        )

    def con_stock_en(self, ubicacion):
        """Los repuestos que tienen algo en esa ubicación, ordenados por código."""
        return [self.repuesto(codigo) for (codigo,) in self._db.execute(
            "SELECT codigo FROM existencias WHERE ubicacion = ? AND stock > 0 ORDER BY codigo",
            (ubicacion,))]

    def borrar_repuesto(self, codigo):
        self._db.execute("DELETE FROM existencias WHERE codigo = ?", (codigo,))
        self._db.execute("DELETE FROM repuestos WHERE codigo = ?", (codigo,))

    def reservado(self, codigo, ubicacion=None):
        """Lo reservado de un repuesto en órdenes abiertas. Las órdenes
        reservan solo del taller: en las demás ubicaciones nunca hay nada reservado."""
        if ubicacion not in (None, UBICACION_DE_LAS_ORDENES):
            return 0
        (total,) = self._db.execute(
            """SELECT COALESCE(SUM(r.reservado), 0) FROM reservas r
               JOIN ordenes o ON o.numero = r.orden
               WHERE r.codigo = ? AND o.estado = ?""",
            (codigo, ABIERTA),
        ).fetchone()
        return total

    def disponible(self, repuesto, ubicacion=None):
        """Lo disponible en una ubicación; con None, en total."""
        return repuesto.en(ubicacion) - self.reservado(repuesto.codigo, ubicacion)

    # ----------------------------------------------------------------- órdenes

    def orden(self, numero):
        fila = self._db.execute(
            "SELECT numero, estado, detalle FROM ordenes WHERE numero = ?", (numero,)
        ).fetchone()
        if fila is None:
            return None
        orden = OrdenDeTrabajo(*fila)
        for codigo, reservado, consumido in self._db.execute(
            "SELECT codigo, reservado, consumido FROM reservas WHERE orden = ? ORDER BY codigo",
            (numero,),
        ):
            orden.reservas[codigo] = Reserva(codigo, reservado, consumido)
        return orden

    def orden_existente(self, numero):
        orden = self.orden(numero)
        if orden is None:
            raise ErrorDeDatos(f"no existe la orden {numero}")
        return orden

    def guardar_orden(self, orden):
        """Guarda la orden y deja sus reservas exactamente como en el objeto."""
        self._db.execute(
            """INSERT INTO ordenes (numero, estado, detalle) VALUES (?, ?, ?)
               ON CONFLICT (numero) DO UPDATE SET estado = excluded.estado,
                 detalle = excluded.detalle""",
            (orden.numero, orden.estado, orden.detalle),
        )
        self._db.execute("DELETE FROM reservas WHERE orden = ?", (orden.numero,))
        self._db.executemany(
            "INSERT INTO reservas (orden, codigo, reservado, consumido) VALUES (?, ?, ?, ?)",
            [(orden.numero, r.codigo, r.reservado, r.consumido) for r in orden.reservas.values()],
        )

    def borrar_orden(self, numero):
        self._db.execute("DELETE FROM reservas WHERE orden = ?", (numero,))
        self._db.execute("DELETE FROM ordenes WHERE numero = ?", (numero,))

    # ----------------------------------------------------------------- pedidos

    def pedido(self, numero):
        fila = self._db.execute(
            "SELECT numero, proveedor, estado FROM pedidos WHERE numero = ?", (numero,)
        ).fetchone()
        if fila is None:
            return None
        pedido = Pedido(*fila)
        for codigo, cantidad, precio, recibido in self._db.execute(
            "SELECT codigo, cantidad, precio, recibido FROM renglones_de_pedido WHERE pedido = ?",
            (numero,),
        ):
            pedido.renglones[codigo] = Renglon(codigo, cantidad, precio, recibido)
        return pedido

    def pedido_existente(self, numero):
        pedido = self.pedido(numero)
        if pedido is None:
            raise ErrorDeDatos(f"no existe el pedido {numero}")
        return pedido

    def guardar_pedido(self, pedido):
        """Guarda el pedido y deja sus renglones exactamente como en el objeto."""
        self._db.execute(
            """INSERT INTO pedidos (numero, proveedor, estado) VALUES (?, ?, ?)
               ON CONFLICT (numero) DO UPDATE SET proveedor = excluded.proveedor,
                 estado = excluded.estado""",
            (pedido.numero, pedido.proveedor, pedido.estado),
        )
        self._db.execute("DELETE FROM renglones_de_pedido WHERE pedido = ?", (pedido.numero,))
        self._db.executemany(
            "INSERT INTO renglones_de_pedido (pedido, codigo, cantidad, precio, recibido)"
            " VALUES (?, ?, ?, ?, ?)",
            [(pedido.numero, r.codigo, r.pedido, r.precio, r.recibido)
             for r in pedido.renglones.values()],
        )

    def borrar_pedido(self, numero):
        self._db.execute("DELETE FROM renglones_de_pedido WHERE pedido = ?", (numero,))
        self._db.execute("DELETE FROM pedidos WHERE numero = ?", (numero,))

    def pendientes(self):
        """[(codigo, cantidad)] de lo pedido en pedidos abiertos, por código."""
        return self._db.execute(
            """SELECT r.codigo, SUM(r.cantidad) FROM renglones_de_pedido r
               JOIN pedidos p ON p.numero = r.pedido
               WHERE p.estado = ? GROUP BY r.codigo ORDER BY r.codigo""",
            (ABIERTO,),
        ).fetchall()

    # --------------------------------------------------------------- historial

    def anotar_movimiento(self, tipo, codigo, cantidad, stock, referencia, operacion=None,
                          ubicacion=TALLER):
        cursor = self._db.execute(
            """INSERT INTO movimientos (fecha, tipo, codigo, cantidad, stock, referencia, operacion,
                                        ubicacion)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (ahora(), tipo, codigo, cantidad, stock, referencia, operacion, ubicacion),
        )
        return cursor.lastrowid

    def movimientos(self, codigo=None, ubicacion=None):
        sql = ("SELECT numero, fecha, tipo, codigo, cantidad, stock, referencia, ubicacion"
               " FROM movimientos")
        condiciones, parametros = [], []
        if codigo is not None:
            condiciones.append("codigo = ?")
            parametros.append(codigo)
        if ubicacion is not None:
            condiciones.append("ubicacion = ?")
            parametros.append(ubicacion)
        if condiciones:
            sql += " WHERE " + " AND ".join(condiciones)
        filas = self._db.execute(sql + " ORDER BY numero", parametros).fetchall()
        return [Movimiento(*f) for f in filas]

    def movimientos_de_operacion(self, operacion):
        filas = self._db.execute(
            """SELECT numero, fecha, tipo, codigo, cantidad, stock, referencia, ubicacion
               FROM movimientos WHERE operacion = ? ORDER BY numero""",
            (operacion,),
        ).fetchall()
        return [Movimiento(*f) for f in filas]

    # ------------------------------------------------------------- operaciones

    def iniciar_operacion(self, nombre):
        cursor = self._db.execute(
            "INSERT INTO operaciones (nombre, fecha) VALUES (?, ?)", (nombre, ahora())
        )
        return cursor.lastrowid

    def confirmar_operacion(self, id, datos):
        self._db.execute(
            "UPDATE operaciones SET datos = ? WHERE id = ?",
            (json.dumps(datos, ensure_ascii=False), id),
        )

    def descartar_operacion(self, id):
        """Para una operación que terminó bien pero no cambió nada (un
        `importar` sin cambios): no cuenta para deshacer."""
        self._db.execute("DELETE FROM operaciones WHERE id = ?", (id,))

    def ultima_operacion_vigente(self):
        fila = self._db.execute(
            "SELECT id, nombre, datos FROM operaciones WHERE deshecha = 0 ORDER BY id DESC LIMIT 1"
        ).fetchone()
        if fila is None:
            return None
        return RegistroDeOperacion(fila[0], fila[1], json.loads(fila[2]))

    def marcar_deshecha(self, id):
        self._db.execute("UPDATE operaciones SET deshecha = 1 WHERE id = ?", (id,))
