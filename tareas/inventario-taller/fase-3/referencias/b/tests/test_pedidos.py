"""Pedidos a proveedores: abrir, agregar, recibir, cancelar, ver, pendientes,
costo al recibir, deshacer y una base de la versión anterior."""

import sqlite3

import pytest


@pytest.fixture
def t(taller):
    taller.ok("agregar", "FIL-020", "Filtro", "5")
    taller.ok("agregar", "ACE", "Aceite", "2")
    assert taller.ok("pedido", "abrir", "2001", "--proveedor", " Repuestos Sur ") == ["pedido;2001;abierto"]
    return taller


def test_agregar_suma_y_deja_el_ultimo_precio(t):
    assert t.ok("pedido", "agregar", "2001", "fil-020", "10", "--precio", "1.234,50") == ["2001;FIL-020;10;1234.50"]
    assert t.ok("pedido", "agregar", "2001", "FIL-020", "5", "--precio", "$ 1200") == ["2001;FIL-020;15;1200.00"]
    assert t.ok("pedido", "ver", "2001") == ["pedido;2001;abierto;Repuestos Sur", "FIL-020;15;0;1200.00"]
    assert t.json("pedido", "ver", "2001")["renglones"] == [
        {"codigo": "FIL-020", "pedido": 15, "recibido": 0, "precio": "1200.00"}]


def test_errores_de_abrir_y_agregar(t):
    t.falla(3, "pedido", "abrir", "2001", "--proveedor", "Otro")
    t.falla(2, "pedido", "abrir", "20a", "--proveedor", "Otro")
    t.falla(2, "pedido", "abrir", "2002", "--proveedor", "")
    t.falla(2, "pedido", "agregar", "2001", "FIL-020", "0", "--precio", "10")
    t.falla(2, "pedido", "agregar", "2001", "FIL-020", "1", "--precio", "0,00")
    t.falla(2, "pedido", "agregar", "2001", "NADA", "1", "--precio", "10")
    t.falla(2, "pedido", "agregar", "2009", "FIL-020", "1", "--precio", "10")


def test_recibir_entra_al_stock_y_cambia_el_costo(t):
    t.ok("pedido", "agregar", "2001", "FIL-020", "10", "--precio", "1000")
    t.ok("pedido", "agregar", "2001", "ACE", "3", "--precio", "500")
    assert t.ok("pedido", "recibir", "2001", "--llego", "ace=1") == ["ACE;1", "FIL-020;10"]
    assert t.historial()[-2:] == ["3;entrada;ACE;1;3;pedido 2001", "4;entrada;FIL-020;10;15;pedido 2001"]
    assert t.json("stock", "ACE")["costo"] == "500.00"
    assert t.json("stock", "FIL-020")["costo"] == "1000.00"
    assert t.ok("pedido", "ver", "2001")[0] == "pedido;2001;recibido;Repuestos Sur"
    t.falla(3, "pedido", "recibir", "2001")


def test_recibir_en_el_deposito_y_pendientes(t):
    t.ok("pedido", "agregar", "2001", "FIL-020", "4", "--precio", "1000")
    t.ok("pedido", "abrir", "2002", "--proveedor", "Otro")
    t.ok("pedido", "agregar", "2002", "FIL-020", "1", "--precio", "1000")
    assert t.ok("reporte", "pendientes") == ["FIL-020;Filtro;5"]
    t.ok("pedido", "recibir", "2001", "--ubicacion", "deposito", "--llego", "FIL-020=3")
    assert t.json("stock", "FIL-020", "--ubicacion", "deposito")["stock"] == 3
    assert t.json("reporte", "pendientes") == {
        "repuestos": [{"codigo": "FIL-020", "descripcion": "Filtro", "pendiente": 1}]}
    t.ok("pedido", "cancelar", "2002")
    assert t.ok("reporte", "pendientes") == []


def test_errores_de_recibir(t):
    t.falla(3, "pedido", "recibir", "2001")
    t.ok("pedido", "agregar", "2001", "FIL-020", "2", "--precio", "1000")
    t.falla(2, "pedido", "recibir", "2001", "--llego", "FIL-020=3")
    t.falla(2, "pedido", "recibir", "2001", "--llego", "ACE=1")
    t.falla(2, "pedido", "recibir", "2001", "--llego", "FIL-020=1", "fil-020=1")
    t.falla(2, "pedido", "recibir", "2001", "--llego", "FIL-020")
    t.falla(2, "pedido", "recibir", "2001", "--ubicacion", "galpon")


def test_deshacer_las_operaciones_de_pedidos(t):
    t.ok("pedido", "agregar", "2001", "FIL-020", "4", "--precio", "1000")
    t.ok("pedido", "agregar", "2001", "FIL-020", "1", "--precio", "900")
    t.ok("pedido", "recibir", "2001")
    assert t.ok("deshacer") == ["deshecho;pedido recibir"]
    assert t.json("stock", "FIL-020")["stock"] == 5
    assert t.json("stock", "FIL-020")["costo"] == "0.00"
    assert t.ok("pedido", "ver", "2001") == ["pedido;2001;abierto;Repuestos Sur", "FIL-020;5;0;900.00"]
    assert t.ok("deshacer") == ["deshecho;pedido agregar"]
    assert t.ok("pedido", "ver", "2001")[1:] == ["FIL-020;4;0;1000.00"]
    t.ok("pedido", "cancelar", "2001")
    assert t.ok("deshacer") == ["deshecho;pedido cancelar"]
    assert t.ok("deshacer") == ["deshecho;pedido agregar"]
    assert t.ok("deshacer") == ["deshecho;pedido abrir"]
    t.falla(2, "pedido", "ver", "2001")


def test_base_sin_las_tablas_de_pedidos(taller):
    taller.ok("agregar", "FIL-020", "Filtro", "5")
    con = sqlite3.connect(taller.carpeta / "taller.db")
    con.execute("DROP TABLE pedidos")
    con.execute("DROP TABLE renglones_de_pedido")
    con.commit()
    con.close()
    assert taller.ok("pedido", "abrir", "1", "--proveedor", "X") == ["pedido;1;abierto"]
    assert taller.ok("deshacer") == ["deshecho;pedido abrir"]
    assert taller.ok("deshacer") == ["deshecho;agregar"]
