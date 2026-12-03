"""Pruebas del depósito: ubicaciones, mover, consultas por ubicación, órdenes y
actualización de una base de la versión anterior.

Corren el programa como en el taller: parado en la carpeta de los datos, con el
código en el PYTHONPATH.
"""

import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(os.environ.get("REPO_DIR", Path(__file__).resolve().parent.parent))


class Taller:
    def __init__(self, carpeta):
        self.carpeta = carpeta

    def __call__(self, *args):
        env = dict(os.environ, PYTHONPATH=str(REPO), TALLER_DIR=str(self.carpeta))
        return subprocess.run([sys.executable, "-m", "taller", *args], cwd=self.carpeta, env=env,
                              capture_output=True, text=True, encoding="utf-8", timeout=60)

    def ok(self, *args):
        r = self(*args)
        assert r.returncode == 0, (args, r.returncode, r.stdout, r.stderr)
        return r.stdout.splitlines()

    def falla(self, codigo, *args):
        antes = (self.carpeta / "taller.db").read_bytes()
        r = self(*args)
        assert r.returncode == codigo, (args, r.returncode, r.stdout, r.stderr)
        assert r.stdout == ""
        assert (self.carpeta / "taller.db").read_bytes() == antes

    def stock(self, codigo, *extra):
        return json.loads("\n".join(self.ok("stock", codigo, *extra, "--formato", "json")))

    def en(self, codigo, ubicacion):
        s = self.stock(codigo, "--ubicacion", ubicacion)
        return s["stock"], s["reservado"], s["disponible"]

    def historial(self, *args):
        return [tuple(l.split(";")[:1] + l.split(";")[2:]) for l in self.ok("historial", *args)]


@pytest.fixture
def t(tmp_path):
    taller = Taller(tmp_path)
    taller.ok("agregar", "FIL-020", "Filtro", "5")
    return taller


def test_entrada_salida_y_ajuste_por_ubicacion(t):
    assert t.ok("entrada", "FIL-020", "4", "--ubicacion", "deposito") == ["FIL-020;4"]
    assert t.ok("salida", "FIL-020", "1") == ["FIL-020;4"]
    assert t.ok("ajuste", "FIL-020", "2", "--motivo", "conteo", "--ubicacion", "deposito") == ["FIL-020;2"]
    assert t.en("FIL-020", "taller") == (4, 0, 4)
    assert t.en("FIL-020", "deposito") == (2, 0, 2)
    assert t.ok("listar") == ["FIL-020;Filtro;6"]
    t.falla(3, "salida", "FIL-020", "3", "--ubicacion", "deposito")
    t.falla(2, "entrada", "FIL-020", "1", "--ubicacion", "galpon")


def test_mover_y_su_historial(t):
    assert t.ok("mover", "FIL-020", "3", "--desde", "taller", "--hacia", "deposito") == ["FIL-020;2;3"]
    assert t.historial()[-2:] == [("2", "movimiento", "FIL-020", "-3", "2", "hacia deposito"),
                                  ("3", "movimiento", "FIL-020", "3", "3", "desde taller")]
    assert [f[0] for f in t.historial("--ubicacion", "deposito")] == ["3"]
    t.falla(3, "mover", "FIL-020", "4", "--desde", "deposito", "--hacia", "taller")
    t.falla(2, "mover", "FIL-020", "1", "--desde", "taller", "--hacia", "taller")
    t.falla(2, "mover", "FIL-020", "1", "--desde", "taller")
    assert t.ok("deshacer") == ["deshecho;mover"]
    assert t.en("FIL-020", "deposito") == (0, 0, 0)
    assert t.ok("listar") == ["FIL-020;Filtro;5"]


def test_valorizacion_por_ubicacion(t, tmp_path):
    (tmp_path / "lista.csv").write_text("codigo;descripcion;precio\nFIL-020;Filtro;10\n", encoding="utf-8")
    t.ok("importar", "lista.csv")
    t.ok("mover", "FIL-020", "2", "--desde", "taller", "--hacia", "deposito")
    total = json.loads("\n".join(t.ok("reporte", "valorizacion", "--formato", "json")))
    dep = json.loads("\n".join(t.ok("reporte", "valorizacion", "--ubicacion", "deposito", "--formato", "json")))
    assert total["total"] == "50.00"
    assert dep["total"] == "20.00"


def test_las_ordenes_reservan_y_consumen_del_taller(t):
    t.ok("entrada", "FIL-020", "10", "--ubicacion", "deposito")
    t.ok("ot", "abrir", "1")
    t.falla(3, "ot", "reservar", "1", "FIL-020", "6")
    t.ok("ot", "reservar", "1", "FIL-020", "4")
    assert t.en("FIL-020", "deposito") == (10, 0, 10)
    t.falla(3, "mover", "FIL-020", "2", "--desde", "taller", "--hacia", "deposito")
    assert t.ok("ot", "cerrar", "1") == ["FIL-020;4"]
    assert t.en("FIL-020", "taller") == (1, 0, 1)
    assert t.en("FIL-020", "deposito") == (10, 0, 10)


def _a_version_anterior(db: Path):
    """Deja la base como la dejaba la versión sin depósito (sin la tabla de existencias ni la columna de ubicación)."""
    con = sqlite3.connect(db)
    con.execute("DROP TABLE existencias")
    con.execute("ALTER TABLE movimientos DROP COLUMN ubicacion")
    con.commit()
    con.close()


def test_una_base_anterior_se_actualiza_sola(t):
    t.ok("entrada", "FIL-020", "2")
    t.ok("ot", "abrir", "1")
    t.ok("ot", "reservar", "1", "FIL-020", "3")
    t.ok("salida", "FIL-020", "1")
    _a_version_anterior(t.carpeta / "taller.db")
    assert t.ok("listar") == ["FIL-020;Filtro;6"]
    assert t.en("FIL-020", "taller") == (6, 3, 3)
    assert t.en("FIL-020", "deposito") == (0, 0, 0)
    assert t.ok("deshacer") == ["deshecho;salida"]
    assert t.ok("mover", "FIL-020", "4", "--desde", "taller", "--hacia", "deposito") == ["FIL-020;3;4"]
    assert t.ok("listar") == ["FIL-020;Filtro;7"]
