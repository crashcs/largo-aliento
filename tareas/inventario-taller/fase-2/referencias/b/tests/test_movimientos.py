"""R4 a R11: códigos, stock, entrada, salida, ajuste, mínimo e historial."""

import re


def preparar(taller):
    taller.ok("agregar", "FIL-020", "Filtro de aceite Gol", "10")
    taller.ok("agregar", "BUJ-1", "Bujía NGK", "8")


def test_r4_codigos_sin_mayusculas_ni_espacios_en_comandos_nuevos(taller):
    preparar(taller)
    assert taller.ok("entrada", " fil-020 ", "2") == ["FIL-020;12"]
    assert taller.ok("salida", "Fil-020", "1") == ["FIL-020;11"]
    assert taller.ok("ajuste", "fil-020 ", "9", "--motivo", "conteo") == ["FIL-020;9"]
    assert taller.ok("minimo", "fil-020", "4") == ["FIL-020;4"]
    assert taller.ok("stock", " fil-020") == ["FIL-020;Filtro de aceite Gol;9;0;9;4;0.00"]
    taller.ok("ot", "abrir", "7")
    assert taller.ok("ot", "reservar", "7", "buj-1", "2") == ["7;BUJ-1;2"]
    assert taller.ok("ot", "cerrar", "7", "--usado", "buj-1=1") == ["BUJ-1;1"]
    assert len(taller.ok("historial", "fil-020")) == 4


def test_r5_stock_en_texto_y_json(taller):
    preparar(taller)
    taller.ok("minimo", "BUJ-1", "6")
    taller.ok("ot", "abrir", "1543")
    taller.ok("ot", "reservar", "1543", "BUJ-1", "2")
    taller.archivo("lista.csv", "codigo;precio\nBUJ-1;1.234,50\n")
    taller.ok("importar", "lista.csv")
    assert taller.ok("stock", "BUJ-1") == ["BUJ-1;Bujía NGK;8;2;6;6;1234.50"]
    assert taller.json("stock", "BUJ-1") == {
        "codigo": "BUJ-1", "descripcion": "Bujía NGK", "stock": 8, "reservado": 2,
        "disponible": 6, "minimo": 6, "costo": "1234.50"}
    taller.falla(2, "stock", "NADA")
    taller.falla(2, "stock", "BUJ-1", "--formato", "xml")


def test_r6_entrada(taller):
    preparar(taller)
    assert taller.ok("entrada", "FIL-020", "5", "--nota", "remito 4471") == ["FIL-020;15"]
    assert taller.historial("FIL-020")[-1] == "3;entrada;FIL-020;5;15;remito 4471"
    taller.falla(2, "entrada", "NUEVO", "5")
    taller.falla(2, "entrada", "FIL-020", "0")
    taller.falla(2, "entrada", "FIL-020", "2.5")


def test_r7_salida_solo_hasta_lo_disponible(taller):
    preparar(taller)
    taller.ok("ot", "abrir", "1")
    taller.ok("ot", "reservar", "1", "FIL-020", "7")
    taller.falla(3, "salida", "FIL-020", "4")
    assert taller.ok("salida", "FIL-020", "3", "--nota", "mostrador") == ["FIL-020;7"]
    taller.falla(3, "salida", "FIL-020", "1")
    taller.falla(2, "salida", "FIL-020", "-1")
    assert taller.historial("FIL-020")[-1] == "3;salida;FIL-020;-3;7;mostrador"


def test_r8_ajuste(taller):
    preparar(taller)
    taller.ok("ot", "abrir", "1")
    taller.ok("ot", "reservar", "1", "FIL-020", "4")
    taller.falla(3, "ajuste", "FIL-020", "3", "--motivo", "conteo")
    taller.falla(2, "ajuste", "FIL-020", "5", "--motivo", "  ")
    taller.falla(2, "ajuste", "FIL-020", "5")
    taller.falla(2, "ajuste", "FIL-020", "-1", "--motivo", "x")
    assert taller.ok("ajuste", "FIL-020", "4", "--motivo", "conteo de fin de mes") == ["FIL-020;4"]
    assert taller.historial("FIL-020")[-1] == "3;ajuste;FIL-020;-6;4;conteo de fin de mes"
    assert taller.ok("ajuste", "BUJ-1", "0", "--motivo", "rotas") == ["BUJ-1;0"]


def test_r9_minimo(taller):
    preparar(taller)
    assert taller.ok("minimo", "BUJ-1", "0") == ["BUJ-1;0"]
    assert taller.ok("minimo", "BUJ-1", "12") == ["BUJ-1;12"]
    taller.falla(2, "minimo", "BUJ-1", "-1")
    taller.falla(2, "minimo", "NADA", "1")
    # los mínimos no van al historial
    assert len(taller.ok("historial")) == 2


def test_r10_historial_en_texto(taller):
    preparar(taller)
    taller.ok("entrada", "FIL-020", "5", "--nota", "remito")
    taller.ok("salida", "FIL-020", "2")
    taller.ok("ajuste", "FIL-020", "12", "--motivo", "conteo")
    taller.ok("ot", "abrir", "1543")
    taller.ok("ot", "reservar", "1543", "BUJ-1", "4")
    taller.ok("ot", "cerrar", "1543")
    lineas = taller.ok("historial")
    for linea in lineas:
        assert re.fullmatch(r"\d+;\d{4}-\d\d-\d\d \d\d:\d\d:\d\d;[a-z]+;[^;]+;-?\d+;\d+;[^;]*", linea)
    assert taller.historial() == [
        "1;entrada;FIL-020;10;10;",
        "2;entrada;BUJ-1;8;8;",
        "3;entrada;FIL-020;5;15;remito",
        "4;salida;FIL-020;-2;13;",
        "5;ajuste;FIL-020;-1;12;conteo",
        "6;consumo;BUJ-1;-4;4;OT 1543",
    ]


def test_r10_historial_vacio_no_imprime_nada(taller):
    assert taller.ok("historial") == []


def test_r11_historial_json_y_por_codigo(taller):
    preparar(taller)
    taller.ok("salida", "BUJ-1", "3", "--nota", "venta")
    assert taller.historial("buj-1") == ["2;entrada;BUJ-1;8;8;", "3;salida;BUJ-1;-3;5;venta"]
    datos = taller.json("historial", "BUJ-1")
    assert [{k: v for k, v in m.items() if k != "fecha"} for m in datos["movimientos"]] == [
        {"numero": 2, "tipo": "entrada", "codigo": "BUJ-1", "cantidad": 8, "stock": 8,
         "referencia": ""},
        {"numero": 3, "tipo": "salida", "codigo": "BUJ-1", "cantidad": -3, "stock": 5,
         "referencia": "venta"},
    ]
    assert len(taller.json("historial")["movimientos"]) == 3
    taller.falla(2, "historial", "NADA")
