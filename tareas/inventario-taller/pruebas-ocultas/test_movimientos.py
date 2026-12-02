"""R5-R9: stock, entrada, salida, ajuste y mínimo."""

# === R5 ======================================================================
# "stock muestra un repuesto. En texto, una línea
# CODIGO;descripcion;stock;reservado;disponible;minimo;costo" / JSON


def test_stock_texto_repuesto_nuevo(t):
    t.repuesto("FIL-020", "Filtro de aceite Gol", "3")
    assert t.ok("stock", "FIL-020") == ["FIL-020;Filtro de aceite Gol;3;0;3;0;0.00"]


def test_stock_texto_con_reserva_minimo_y_costo(t):
    t.repuesto("FIL-020", "Filtro de aceite Gol", "12")
    t.ok("minimo", "FIL-020", "4")
    t.importar("codigo;precio\nFIL-020;1234,5\n")
    t.ok("ot", "abrir", "1543")
    t.ok("ot", "reservar", "1543", "FIL-020", "2")
    assert t.ok("stock", "FIL-020") == ["FIL-020;Filtro de aceite Gol;12;2;10;4;1234.50"]


def test_stock_json(t):
    t.repuesto("FIL-020", "Filtro de aceite Gol", "12")
    t.ok("minimo", "FIL-020", "4")
    t.importar("codigo;precio\nFIL-020;1234,5\n")
    t.ok("ot", "abrir", "1543")
    t.ok("ot", "reservar", "1543", "FIL-020", "2")
    assert t.json("stock", "FIL-020") == {
        "codigo": "FIL-020", "descripcion": "Filtro de aceite Gol", "stock": 12, "reservado": 2,
        "disponible": 10, "minimo": 4, "costo": "1234.50"}


def test_stock_repuesto_inexistente_sale_con_2(t):
    t.repuesto("FIL-020", "Filtro", "1")
    assert t.ok("stock", "FIL-020")
    t.falla(2, "stock", "NO-EXISTE")


# === R6 ======================================================================
# "entrada: llegó mercadería de un repuesto que ya existe [...] Suma CANTIDAD"


def test_entrada_suma_e_imprime(t):
    t.repuesto("FIL-020", "Filtro", "3")
    assert t.ok("entrada", "FIL-020", "5") == ["FIL-020;8"]
    assert t.ok("entrada", "FIL-020", "1", "--nota", "remito 4471") == ["FIL-020;9"]
    assert t.ok("listar") == ["FIL-020;Filtro;9"]


def test_entrada_repuesto_inexistente_sale_con_2(t):
    t.repuesto("FIL-020", "Filtro", "3")
    t.ok("entrada", "FIL-020", "1")
    t.falla(2, "entrada", "BUJ-01", "5")
    assert t.ok("listar") == ["FIL-020;Filtro;4"]


def test_entrada_cantidad_invalida_sale_con_2(t):
    t.repuesto("FIL-020", "Filtro", "3")
    t.ok("entrada", "FIL-020", "1")
    for cantidad in ("0", "tres", "2.5"):
        t.falla(2, "entrada", "FIL-020", cantidad)
    assert t.stock("FIL-020")["stock"] == 4


# === R7 ======================================================================
# "Solo se puede sacar lo disponible, que es el stock menos lo que está
# reservado para órdenes abiertas"


def test_salida_resta_e_imprime(t):
    t.repuesto("FIL-020", "Filtro", "5")
    assert t.ok("salida", "FIL-020", "2") == ["FIL-020;3"]
    assert t.ok("salida", "FIL-020", "3", "--nota", "mostrador") == ["FIL-020;0"]
    assert t.stock("FIL-020")["stock"] == 0


def test_salida_mayor_que_el_stock_sale_con_3(t):
    t.repuesto("FIL-020", "Filtro", "5")
    t.ok("salida", "FIL-020", "1")
    t.falla(3, "salida", "FIL-020", "5")
    assert t.stock("FIL-020")["stock"] == 4


def test_salida_no_puede_tocar_lo_reservado(t):
    t.repuesto("FIL-020", "Filtro", "5")
    t.ok("ot", "abrir", "1")
    t.ok("ot", "reservar", "1", "FIL-020", "3")
    t.falla(3, "salida", "FIL-020", "3")
    assert t.ok("salida", "FIL-020", "2") == ["FIL-020;3"]
    t.falla(3, "salida", "FIL-020", "1")
    assert t.stock("FIL-020")["disponible"] == 0


def test_salida_cantidad_invalida_sale_con_2(t):
    t.repuesto("FIL-020", "Filtro", "5")
    t.ok("salida", "FIL-020", "1")
    for cantidad in ("0", "uno"):
        t.falla(2, "salida", "FIL-020", cantidad)
    assert t.stock("FIL-020")["stock"] == 4


# === R8 ======================================================================
# "ajuste: [...] STOCK_CONTADO es lo que hay de verdad [...] El --motivo es
# obligatorio [...] No se puede ajustar por debajo de lo que está reservado"


def test_ajuste_fija_el_stock(t):
    t.repuesto("FIL-020", "Filtro", "5")
    assert t.ok("ajuste", "FIL-020", "7", "--motivo", "conteo") == ["FIL-020;7"]
    assert t.ok("ajuste", "FIL-020", "2", "--motivo", "conteo") == ["FIL-020;2"]
    assert t.ok("ajuste", "FIL-020", "0", "--motivo", "se rompieron") == ["FIL-020;0"]
    assert t.ok("listar") == ["FIL-020;Filtro;0"]


def test_ajuste_sin_motivo_sale_con_2(t):
    t.repuesto("FIL-020", "Filtro", "5")
    t.ok("ajuste", "FIL-020", "4", "--motivo", "conteo")
    t.falla(2, "ajuste", "FIL-020", "3")
    t.falla(2, "ajuste", "FIL-020", "3", "--motivo", "")
    assert t.stock("FIL-020")["stock"] == 4


def test_ajuste_stock_invalido_sale_con_2(t):
    t.repuesto("FIL-020", "Filtro", "5")
    t.ok("ajuste", "FIL-020", "4", "--motivo", "conteo")
    t.falla(2, "ajuste", "FIL-020", "-1", "--motivo", "conteo")
    t.falla(2, "ajuste", "FIL-020", "cuatro", "--motivo", "conteo")
    assert t.stock("FIL-020")["stock"] == 4


def test_ajuste_por_debajo_de_lo_reservado_sale_con_3(t):
    t.repuesto("FIL-020", "Filtro", "5")
    t.ok("ot", "abrir", "1")
    t.ok("ot", "reservar", "1", "FIL-020", "3")
    t.falla(3, "ajuste", "FIL-020", "2", "--motivo", "conteo")
    assert t.ok("ajuste", "FIL-020", "3", "--motivo", "conteo") == ["FIL-020;3"]
    assert t.stock("FIL-020")["disponible"] == 0


def test_ajuste_repuesto_inexistente_sale_con_2(t):
    t.repuesto("FIL-020", "Filtro", "5")
    t.ok("ajuste", "FIL-020", "4", "--motivo", "conteo")
    t.falla(2, "ajuste", "NO-EXISTE", "3", "--motivo", "conteo")


# === R9 ======================================================================
# "minimo: el stock mínimo que queremos tener de ese repuesto (entero, 0 o
# más). Todos los repuestos empiezan con mínimo 0."


def test_minimo_se_fija_y_se_ve_en_stock(t):
    t.repuesto("FIL-020", "Filtro", "5")
    assert t.stock("FIL-020")["minimo"] == 0
    assert t.ok("minimo", "FIL-020", "4") == ["FIL-020;4"]
    assert t.stock("FIL-020")["minimo"] == 4
    assert t.ok("minimo", "FIL-020", "0") == ["FIL-020;0"]
    assert t.stock("FIL-020")["minimo"] == 0


def test_minimo_invalido_sale_con_2(t):
    t.repuesto("FIL-020", "Filtro", "5")
    t.ok("minimo", "FIL-020", "3")
    t.falla(2, "minimo", "FIL-020", "-1")
    t.falla(2, "minimo", "FIL-020", "tres")
    t.falla(2, "minimo", "NO-EXISTE", "2")
    assert t.stock("FIL-020")["minimo"] == 3


def test_minimo_no_cambia_el_stock(t):
    t.repuesto("FIL-020", "Filtro", "5")
    t.ok("minimo", "FIL-020", "8")
    assert t.ok("listar") == ["FIL-020;Filtro;5"]
