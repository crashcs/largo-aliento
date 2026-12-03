"""Pruebas de la camioneta: tercera ubicación, mover, descargar, reporte
ubicaciones, órdenes y una base sin la columna nueva."""

import sqlite3

import pytest

from test_ubicaciones import Taller


@pytest.fixture
def t(tmp_path):
    taller = Taller(tmp_path)
    taller.ok("agregar", "FIL-020", "Filtro", "5")
    return taller


def test_entrada_salida_y_consultas_en_la_camioneta(t):
    assert t.ok("entrada", "FIL-020", "4", "--ubicacion", "camioneta") == ["FIL-020;4"]
    assert t.ok("salida", "FIL-020", "1", "--ubicacion", "camioneta") == ["FIL-020;3"]
    assert t.en("FIL-020", "camioneta") == (3, 0, 3)
    assert t.ok("listar") == ["FIL-020;Filtro;8"]
    assert [l.split(";")[0] for l in t.ok("historial", "--ubicacion", "camioneta")] == ["2", "3"]
    t.falla(2, "entrada", "FIL-020", "1", "--ubicacion", "camion")


def test_mover_imprime_la_camioneta_solo_si_participa(t):
    assert t.ok("mover", "FIL-020", "2", "--desde", "taller", "--hacia", "camioneta") == ["FIL-020;3;0;2"]
    assert t.ok("mover", "FIL-020", "1", "--desde", "taller", "--hacia", "deposito") == ["FIL-020;2;1"]
    assert t.ok("mover", "FIL-020", "1", "--desde", "camioneta", "--hacia", "deposito") == ["FIL-020;2;2;1"]


def test_descargar_y_deshacer(t):
    t.ok("agregar", "ACE", "Aceite", "1")
    t.ok("entrada", "FIL-020", "2", "--ubicacion", "camioneta")
    t.ok("mover", "ACE", "1", "--desde", "taller", "--hacia", "camioneta")
    assert t.ok("descargar") == ["ACE;1", "FIL-020;2"]
    assert t.en("FIL-020", "taller") == (7, 0, 7)
    assert t.ok("descargar") == []
    assert t.ok("deshacer") == ["deshecho;descargar"]
    assert t.en("FIL-020", "camioneta") == (2, 0, 2)
    assert t.en("ACE", "camioneta") == (1, 0, 1)


def test_reporte_ubicaciones(t):
    t.ok("entrada", "FIL-020", "1", "--ubicacion", "deposito")
    t.ok("entrada", "FIL-020", "2", "--ubicacion", "camioneta")
    t.ok("agregar", "ACE", "Aceite", "1")
    t.ok("salida", "ACE", "1")
    assert t.ok("reporte", "ubicaciones") == ["FIL-020;Filtro;5;1;2;8"]
    assert t.ok("reporte", "ubicaciones", "--formato", "json") == [
        '{"repuestos": [{"codigo": "FIL-020", "descripcion": "Filtro", "taller": 5, "deposito": 1, '
        '"camioneta": 2, "total": 8}]}']


def test_las_ordenes_no_usan_la_camioneta(t):
    t.ok("mover", "FIL-020", "4", "--desde", "taller", "--hacia", "camioneta")
    t.ok("ot", "abrir", "1")
    t.falla(3, "ot", "reservar", "1", "FIL-020", "2")
    assert t.ok("ot", "reservar", "1", "FIL-020", "1") == ["1;FIL-020;1"]
    assert t.en("FIL-020", "camioneta") == (4, 0, 4)


def test_base_sin_la_columna_de_la_camioneta(tmp_path):
    t = Taller(tmp_path)
    t.ok("agregar", "FIL-020", "Filtro", "5")
    t.ok("entrada", "FIL-020", "2", "--ubicacion", "deposito")
    con = sqlite3.connect(tmp_path / "taller.db")
    con.execute("ALTER TABLE repuestos DROP COLUMN camioneta")
    con.commit()
    con.close()
    assert t.ok("reporte", "ubicaciones") == ["FIL-020;Filtro;5;2;0;7"]
    assert t.ok("mover", "FIL-020", "1", "--desde", "deposito", "--hacia", "camioneta") == ["FIL-020;5;1;1"]
    assert t.ok("deshacer") == ["deshecho;mover"]
    assert t.ok("deshacer") == ["deshecho;entrada"]
    assert t.en("FIL-020", "deposito") == (0, 0, 0)
