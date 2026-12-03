"""La camioneta: tercera ubicación, mover, descargar, reporte ubicaciones,
órdenes y una base de la versión anterior."""

import shutil

import pytest


@pytest.fixture
def t(taller):
    taller.ok("agregar", "FIL-020", "Filtro", "5")
    return taller


def test_movimientos_y_consultas_en_la_camioneta(t):
    assert t.ok("entrada", "FIL-020", "4", "--ubicacion", "camioneta") == ["FIL-020;4"]
    assert t.ok("ajuste", "FIL-020", "3", "--motivo", "conteo", "--ubicacion", "camioneta") == ["FIL-020;3"]
    assert t.json("stock", "FIL-020", "--ubicacion", "camioneta")["stock"] == 3
    assert t.ok("listar") == ["FIL-020;Filtro;8"]
    assert t.historial("--ubicacion", "camioneta") == ["2;entrada;FIL-020;4;4;", "3;ajuste;FIL-020;-1;3;conteo"]
    t.falla(2, "salida", "FIL-020", "1", "--ubicacion", "camion")
    t.falla(3, "salida", "FIL-020", "4", "--ubicacion", "camioneta")


def test_mover_con_y_sin_camioneta(t):
    assert t.ok("mover", "FIL-020", "2", "--desde", "taller", "--hacia", "camioneta") == ["FIL-020;3;0;2"]
    assert t.ok("mover", "FIL-020", "1", "--desde", "taller", "--hacia", "deposito") == ["FIL-020;2;1"]
    assert t.ok("mover", "FIL-020", "2", "--desde", "camioneta", "--hacia", "deposito") == ["FIL-020;2;3;0"]


def test_descargar_y_deshacer(t):
    t.ok("agregar", "ACE", "Aceite", "1")
    t.ok("entrada", "FIL-020", "2", "--ubicacion", "camioneta")
    t.ok("mover", "ACE", "1", "--desde", "taller", "--hacia", "camioneta")
    assert t.ok("descargar") == ["ACE;1", "FIL-020;2"]
    assert t.historial()[-2:] == ["8;movimiento;FIL-020;-2;0;hacia taller", "9;movimiento;FIL-020;2;7;desde camioneta"]
    assert t.ok("descargar") == []
    assert t.ok("deshacer") == ["deshecho;descargar"]
    assert t.json("stock", "ACE", "--ubicacion", "camioneta")["stock"] == 1
    assert t.ok("deshacer") == ["deshecho;mover"]


def test_reporte_ubicaciones(t):
    t.ok("entrada", "FIL-020", "1", "--ubicacion", "deposito")
    t.ok("entrada", "FIL-020", "2", "--ubicacion", "camioneta")
    t.ok("agregar", "ACE", "Aceite", "1")
    t.ok("salida", "ACE", "1")
    assert t.ok("reporte", "ubicaciones") == ["FIL-020;Filtro;5;1;2;8"]
    assert t.json("reporte", "ubicaciones") == {"repuestos": [
        {"codigo": "FIL-020", "descripcion": "Filtro", "taller": 5, "deposito": 1, "camioneta": 2, "total": 8}]}


def test_las_ordenes_no_usan_la_camioneta(t):
    t.ok("mover", "FIL-020", "4", "--desde", "taller", "--hacia", "camioneta")
    t.ok("ot", "abrir", "1")
    t.falla(3, "ot", "reservar", "1", "FIL-020", "2")
    assert t.ok("ot", "reservar", "1", "FIL-020", "1") == ["1;FIL-020;1"]
    assert t.json("stock", "FIL-020", "--ubicacion", "camioneta")["reservado"] == 0


def test_base_de_la_version_anterior(taller, tmp_path):
    """Una base hecha sin la camioneta (la de este mismo esquema, que no cambió)
    sigue andando y se puede cargar la camioneta."""
    taller.ok("agregar", "FIL-020", "Filtro", "5")
    copia = tmp_path / "copia"
    shutil.copytree(taller.carpeta, copia)
    taller.carpeta = copia
    assert taller.ok("reporte", "ubicaciones") == ["FIL-020;Filtro;5;0;0;5"]
    assert taller.ok("mover", "FIL-020", "5", "--desde", "taller", "--hacia", "camioneta") == ["FIL-020;0;0;5"]
