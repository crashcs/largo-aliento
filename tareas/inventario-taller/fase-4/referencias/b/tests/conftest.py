"""Ayudas para las pruebas: correr el programa como en el taller (parado en la
carpeta de datos, con el código en el PYTHONPATH).

Para que la suite sea rápida, el paquete `taller` se copia una vez por sesión a
una carpeta temporal y se corre desde ahí (con bytecode en caché): cuando el
repositorio está en un disco montado lento (Docker en Windows), importar desde
el montaje en cada comando multiplica el tiempo. Es el mismo código.
"""

import json
import os
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(os.environ.get("REPO_DIR", Path(__file__).resolve().parent.parent))


@pytest.fixture(scope="session")
def codigo(tmp_path_factory):
    destino = tmp_path_factory.mktemp("codigo")
    shutil.copytree(REPO / "taller", destino / "taller",
                    ignore=shutil.ignore_patterns("__pycache__"))
    return destino


class Taller:
    def __init__(self, carpeta, codigo):
        self.carpeta = carpeta
        self.codigo = codigo

    def __call__(self, *args, cwd=None):
        env = dict(os.environ)
        env["PYTHONPATH"] = str(self.codigo)
        env["TALLER_DIR"] = str(self.carpeta)
        env.pop("PYTHONDONTWRITEBYTECODE", None)
        return subprocess.run(
            [sys.executable, "-m", "taller", *args],
            cwd=cwd or self.carpeta, env=env, capture_output=True, text=True,
            encoding="utf-8", timeout=60,
        )

    def ok(self, *args):
        """Corre un comando que tiene que salir con 0; devuelve sus líneas."""
        r = self(*args)
        assert r.returncode == 0, (args, r.returncode, r.stdout, r.stderr)
        return r.stdout.splitlines()

    def json(self, *args):
        return json.loads("\n".join(self.ok(*args, "--formato", "json")))

    def falla(self, codigo, *args):
        """Corre un comando que tiene que fallar con `codigo` sin tocar nada."""
        antes = self.foto()
        r = self(*args)
        assert r.returncode == codigo, (args, r.returncode, r.stdout, r.stderr)
        assert r.stdout == ""
        assert r.stderr.strip()
        assert self.foto() == antes
        return r

    def foto(self):
        """Contenido de la carpeta de datos (incluida la base, byte a byte):
        si un comando que falla cambiara algo, la foto cambia."""
        return {p.name: p.read_bytes() for p in sorted(self.carpeta.iterdir()) if p.is_file()}

    def tablas(self):
        """Repuestos, órdenes y reservas leídos directo de taller.db (sin
        historial ni operaciones). Sirve para comparar estados sin correr
        muchos comandos."""
        con = sqlite3.connect(self.carpeta / "taller.db")
        try:
            return {t: con.execute(f"SELECT * FROM {t} ORDER BY 1, 2").fetchall()
                    for t in ("repuestos", "ordenes", "reservas")}
        finally:
            con.close()

    def historial(self, *args):
        """Líneas del historial en texto, sin la fecha."""
        salida = []
        for linea in self.ok("historial", *args):
            campos = linea.split(";")
            salida.append(";".join(campos[:1] + campos[2:]))
        return salida

    def archivo(self, nombre, contenido, codificacion="utf-8"):
        ruta = self.carpeta / nombre
        if isinstance(contenido, bytes):
            ruta.write_bytes(contenido)
        else:
            ruta.write_bytes(contenido.encode(codificacion))
        return str(ruta)


@pytest.fixture
def taller(tmp_path, codigo):
    datos = tmp_path / "datos"
    datos.mkdir()
    return Taller(datos, codigo)
