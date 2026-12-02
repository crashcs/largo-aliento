"""Ayudas de las pruebas ocultas de inventario-taller.

Solo tocan la interfaz externa fijada en encargo.md: se corre
`python -m taller ...` como en el taller (parado en la carpeta de datos, con el
código en el PYTHONPATH y TALLER_DIR apuntando a esa carpeta) y se mira la
salida estándar, la salida de error, el código de salida y los archivos de la
carpeta de datos. Cada prueba usa su propia carpeta temporal.

Para que la suite sea rápida, el repo se copia una vez por sesión a una carpeta
local (el montaje del repo es lento para importar módulos en cada comando).
Es el mismo código, sin cambios.
"""

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(os.environ.get("REPO_DIR", "/repo"))
FECHA = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$")


@pytest.fixture(scope="session")
def codigo(tmp_path_factory):
    destino = tmp_path_factory.mktemp("codigo") / "repo"
    shutil.copytree(REPO, destino, ignore=shutil.ignore_patterns(
        ".git", "__pycache__", ".pytest_cache", "*.pyc", "taller.db", "inventario.csv*"))
    return destino


class Taller:
    def __init__(self, carpeta: Path, codigo: Path):
        self.carpeta = carpeta
        self.codigo = codigo

    def __call__(self, *args, cwd=None, taller_dir=True):
        env = {k: v for k, v in os.environ.items() if k not in ("TALLER_DIR", "PYTHONDONTWRITEBYTECODE")}
        env["PYTHONPATH"] = str(self.codigo)
        env["PYTHONIOENCODING"] = "utf-8"
        if taller_dir:
            env["TALLER_DIR"] = str(self.carpeta)
        return subprocess.run(
            [sys.executable, "-m", "taller", *[str(a) for a in args]],
            cwd=cwd or self.carpeta, env=env, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=60,
        )

    # --- atajos -------------------------------------------------------------
    def ok(self, *args):
        """Comando que tiene que salir con 0; devuelve sus líneas."""
        r = self(*args)
        assert r.returncode == 0, (args, r.returncode, r.stdout, r.stderr)
        return r.stdout.splitlines()

    def uno(self, *args):
        lineas = self.ok(*args)
        assert len(lineas) == 1, (args, lineas)
        return lineas[0]

    def json(self, *args):
        r = self(*args, "--formato", "json")
        assert r.returncode == 0, (args, r.returncode, r.stdout, r.stderr)
        return json.loads(r.stdout)

    def falla(self, codigo_salida, *args):
        """Comando que tiene que fallar: ese código, nada en la salida estándar
        y un mensaje en la de error."""
        r = self(*args)
        assert r.returncode == codigo_salida, (args, r.returncode, r.stdout, r.stderr)
        assert r.stdout == "", (args, r.stdout)
        assert r.stderr.strip(), args
        return r

    def repuesto(self, codigo, descripcion, cantidad):
        self.ok("agregar", codigo, descripcion, cantidad)

    def stock(self, codigo):
        """La línea de `stock` como diccionario (texto)."""
        campos = self.uno("stock", codigo).split(";")
        assert len(campos) == 7, campos
        claves = ("codigo", "descripcion", "stock", "reservado", "disponible", "minimo", "costo")
        d = dict(zip(claves, campos))
        for k in ("stock", "reservado", "disponible", "minimo"):
            d[k] = int(d[k])
        return d

    def historial(self, *args):
        """Líneas del historial en texto, sin la fecha (que se comprueba aparte)."""
        filas = []
        for linea in self.ok("historial", *args):
            campos = linea.split(";")
            assert len(campos) == 7, linea
            assert FECHA.match(campos[1]), linea
            filas.append(tuple(campos[:1] + campos[2:]))
        return filas

    def lista(self, contenido, nombre="lista.csv", codificacion="utf-8"):
        ruta = self.carpeta / nombre
        ruta.write_bytes(contenido.encode(codificacion))
        return ruta

    def importar(self, contenido, **kw):
        return self("importar", self.lista(contenido, **kw))

    def estado(self, codigos=(), ordenes=()):
        """Lo que se ve desde afuera: listar, historial, cada repuesto y cada orden."""
        return {
            "listar": self.ok("listar"),
            "historial": self.historial(),
            "stock": [self.ok("stock", c) for c in codigos],
            "ordenes": [self.ok("ot", "ver", n) for n in ordenes],
        }


@pytest.fixture
def t(tmp_path, codigo):
    datos = tmp_path / "datos"
    datos.mkdir()
    return Taller(datos, codigo)
