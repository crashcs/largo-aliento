"""Guardado de licencias en SQLite. Sin reglas de negocio: eso está en servicio.py."""

import sqlite3

from .modelo import Activacion, Licencia

# Las revocaciones van en su propia tabla: una licencia revocada tiene una fila ahí.
ESQUEMA = """
CREATE TABLE IF NOT EXISTS licencia (
    clave TEXT PRIMARY KEY,
    producto TEXT NOT NULL REFERENCES productos(codigo),
    email TEXT NOT NULL,
    creada TEXT NOT NULL,
    orden INTEGER NOT NULL UNIQUE
);
CREATE INDEX IF NOT EXISTS licencia_email ON licencia(email, orden);

CREATE TABLE IF NOT EXISTS activacion (
    clave TEXT NOT NULL REFERENCES licencia(clave),
    maquina TEXT NOT NULL,
    desde TEXT NOT NULL,
    orden INTEGER NOT NULL,
    PRIMARY KEY (clave, maquina)
);

CREATE TABLE IF NOT EXISTS revocacion (
    clave TEXT PRIMARY KEY REFERENCES licencia(clave),
    fecha TEXT NOT NULL,
    motivo TEXT NOT NULL
);
"""


class ClaveRepetida(Exception):
    pass


class RepositorioLicencias:
    def __init__(self, con: sqlite3.Connection):
        self.con = con

    def existe_producto(self, codigo):
        return self.con.execute("SELECT 1 FROM productos WHERE codigo = ?", (codigo,)).fetchone() is not None

    def agregar(self, licencia: Licencia):
        try:
            with self.con:
                self.con.execute(
                    "INSERT INTO licencia (clave, producto, email, creada, orden) "
                    "VALUES (?, ?, ?, ?, (SELECT COALESCE(MAX(orden), 0) + 1 FROM licencia))",
                    (licencia.clave, licencia.producto, licencia.email, licencia.creada),
                )
        except sqlite3.IntegrityError as e:
            raise ClaveRepetida(licencia.clave) from e

    def obtener(self, clave) -> Licencia | None:
        fila = self.con.execute(
            "SELECT l.clave, l.producto, l.email, l.creada, r.fecha, r.motivo "
            "FROM licencia l LEFT JOIN revocacion r ON r.clave = l.clave WHERE l.clave = ?",
            (clave,),
        ).fetchone()
        return self._armar(fila) if fila else None

    def de_email(self, email) -> list[Licencia]:
        filas = self.con.execute(
            "SELECT l.clave, l.producto, l.email, l.creada, r.fecha, r.motivo "
            "FROM licencia l LEFT JOIN revocacion r ON r.clave = l.clave WHERE l.email = ? ORDER BY l.orden",
            (email,),
        ).fetchall()
        return [self._armar(f) for f in filas]

    def guardar_activacion(self, clave, activacion: Activacion):
        with self.con:
            self.con.execute(
                "INSERT INTO activacion (clave, maquina, desde, orden) "
                "VALUES (?, ?, ?, (SELECT COALESCE(MAX(orden), 0) + 1 FROM activacion WHERE clave = ?))",
                (clave, activacion.maquina, activacion.desde, clave),
            )

    def borrar_activacion(self, clave, maquina):
        with self.con:
            self.con.execute("DELETE FROM activacion WHERE clave = ? AND maquina = ?", (clave, maquina))

    def guardar_revocacion(self, clave, fecha, motivo):
        with self.con:
            self.con.execute("INSERT INTO revocacion (clave, fecha, motivo) VALUES (?, ?, ?)", (clave, fecha, motivo))

    def _armar(self, fila) -> Licencia:
        clave, producto, email, creada, revocada, motivo = tuple(fila)
        activaciones = [
            Activacion(maquina, desde)
            for maquina, desde in self.con.execute(
                "SELECT maquina, desde FROM activacion WHERE clave = ? ORDER BY orden", (clave,)
            )
        ]
        return Licencia(clave, producto, email, creada, revocada, motivo, activaciones)
