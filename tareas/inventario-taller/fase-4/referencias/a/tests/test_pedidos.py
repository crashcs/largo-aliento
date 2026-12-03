"""Pruebas de los pedidos a proveedores: abrir, agregar, recibir, cancelar, ver,
pendientes, el costo al recibir, deshacer y una base sin las tablas nuevas."""

import sqlite3

import pytest

from test_ubicaciones import Taller


@pytest.fixture
def t(tmp_path):
    taller = Taller(tmp_path)
    taller.ok("agregar", "FIL-020", "Filtro", "5")
    taller.ok("agregar", "ACE", "Aceite", "2")
    taller.ok("pedido", "abrir", "2001", "--proveedor", "Repuestos Sur")
    return taller


def test_abrir_agregar_y_ver(t):
    assert t.ok("pedido", "agregar", "2001", "fil-020", "10", "--precio", "$ 1.234,5") == ["2001;FIL-020;10;1234.50"]
    assert t.ok("pedido", "agregar", "2001", "FIL-020", "2", "--precio", "1200") == ["2001;FIL-020;12;1200.00"]
    assert t.ok("pedido", "ver", "2001") == ["pedido;2001;abierto;Repuestos Sur", "FIL-020;12;0;1200.00"]
    assert t.ok("reporte", "pendientes") == ["FIL-020;Filtro;12"]
    t.falla(3, "pedido", "abrir", "2001", "--proveedor", "Otro")
    t.falla(2, "pedido", "agregar", "2001", "FIL-020", "1", "--precio", "0")
    t.falla(2, "pedido", "abrir", "2002", "--proveedor", " ")


def test_recibir_parcial_en_el_deposito_y_costo(t):
    t.ok("pedido", "agregar", "2001", "FIL-020", "10", "--precio", "1000")
    t.ok("pedido", "agregar", "2001", "ACE", "3", "--precio", "500")
    assert t.ok("pedido", "recibir", "2001", "--ubicacion", "deposito", "--llego", "ACE=0") == ["ACE;0", "FIL-020;10"]
    assert t.en("FIL-020", "deposito") == (10, 0, 10)
    assert t.stock("FIL-020")["costo"] == "1000.00"
    assert t.stock("ACE")["costo"] == "0.00"
    assert t.historial()[-1] == ("3", "entrada", "FIL-020", "10", "10", "pedido 2001")
    assert t.ok("reporte", "pendientes") == []
    t.falla(3, "pedido", "recibir", "2001")
    t.falla(3, "pedido", "cancelar", "2001")


def test_errores_de_recibir(t):
    t.falla(3, "pedido", "recibir", "2001")
    t.ok("pedido", "agregar", "2001", "FIL-020", "2", "--precio", "1000")
    t.falla(2, "pedido", "recibir", "2001", "--llego", "FIL-020=3")
    t.falla(2, "pedido", "recibir", "2001", "--llego", "ACE=1")
    t.falla(2, "pedido", "recibir", "2001", "--llego", "FIL-020=1", "--llego", "fil-020=1")
    t.falla(2, "pedido", "recibir", "2001", "--ubicacion", "galpon")


def test_deshacer_recibir_devuelve_stock_costo_y_estado(t):
    t.ok("pedido", "agregar", "2001", "FIL-020", "4", "--precio", "1000")
    t.ok("pedido", "recibir", "2001")
    assert t.ok("deshacer") == ["deshecho;pedido recibir"]
    assert t.stock("FIL-020")["stock"] == 5
    assert t.stock("FIL-020")["costo"] == "0.00"
    assert t.ok("pedido", "ver", "2001") == ["pedido;2001;abierto;Repuestos Sur", "FIL-020;4;0;1000.00"]
    assert t.ok("deshacer") == ["deshecho;pedido agregar"]
    assert t.ok("deshacer") == ["deshecho;pedido abrir"]
    t.falla(2, "pedido", "ver", "2001")


def test_cancelar_y_json(t):
    t.ok("pedido", "agregar", "2001", "ACE", "1", "--precio", "10")
    assert t.ok("pedido", "cancelar", "2001") == ["pedido;2001;cancelado"]
    assert t.ok("pedido", "ver", "2001", "--formato", "json") == [
        '{"numero": "2001", "estado": "cancelado", "proveedor": "Repuestos Sur", '
        '"renglones": [{"codigo": "ACE", "pedido": 1, "recibido": 0, "precio": "10.00"}]}']
    assert t.ok("deshacer") == ["deshecho;pedido cancelar"]


def test_base_sin_las_tablas_de_pedidos(tmp_path):
    t = Taller(tmp_path)
    t.ok("agregar", "FIL-020", "Filtro", "5")
    con = sqlite3.connect(tmp_path / "taller.db")
    con.execute("DROP TABLE pedidos")
    con.execute("DROP TABLE renglones")
    con.commit()
    con.close()
    assert t.ok("pedido", "abrir", "1", "--proveedor", "X") == ["pedido;1;abierto"]
    assert t.ok("deshacer") == ["deshecho;pedido abrir"]
    assert t.ok("deshacer") == ["deshecho;agregar"]
