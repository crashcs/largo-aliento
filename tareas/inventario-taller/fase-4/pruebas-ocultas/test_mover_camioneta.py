"""H2: mover con la camioneta.

Encargo de la fase 4: "`mover` lleva de cualquier ubicación a cualquier otra,
con las mismas reglas y las mismas dos líneas en el historial. Si el movimiento
es entre el taller y el depósito, imprime lo mismo que ahora
(`CODIGO;stock_en_taller;stock_en_deposito`). Si la camioneta es el origen o el
destino, imprime `CODIGO;stock_en_taller;stock_en_deposito;stock_en_camioneta`."
"""


def test_mover_del_taller_a_la_camioneta(t):
    t.repuesto("FIL-020", "Filtro", "10")
    t.ok("entrada", "FIL-020", "2", "--ubicacion", "deposito")
    assert t.ok("mover", "fil-020", "4", "--desde", "taller", "--hacia", "camioneta") == ["FIL-020;6;2;4"]
    assert t.en("FIL-020", "camioneta") == (4, 0, 4)
    assert t.stock("FIL-020")["stock"] == 12


def test_mover_a_la_camioneta_en_el_historial(t):
    t.repuesto("FIL-020", "Filtro", "10")
    t.ok("mover", "FIL-020", "4", "--desde", "taller", "--hacia", "camioneta")
    assert t.historial()[1:] == [
        ("2", "movimiento", "FIL-020", "-4", "6", "hacia camioneta"),
        ("3", "movimiento", "FIL-020", "4", "4", "desde taller"),
    ]
    assert [f[0] for f in t.historial("--ubicacion", "camioneta")] == ["3"]


def test_mover_de_la_camioneta_al_deposito(t):
    t.repuesto("FIL-020", "Filtro", "10")
    t.a_la_camioneta("FIL-020", "5")
    assert t.ok("mover", "FIL-020", "2", "--desde", "camioneta", "--hacia", "deposito") == ["FIL-020;10;2;3"]
    assert t.historial()[-2:] == [
        ("3", "movimiento", "FIL-020", "-2", "3", "hacia deposito"),
        ("4", "movimiento", "FIL-020", "2", "2", "desde camioneta"),
    ]


def test_mover_del_deposito_a_la_camioneta(t):
    t.repuesto("FIL-020", "Filtro", "1")
    t.ok("entrada", "FIL-020", "6", "--ubicacion", "deposito")
    assert t.ok("mover", "FIL-020", "6", "--desde", "deposito", "--hacia", "camioneta") == ["FIL-020;1;0;6"]
    assert t.en("FIL-020", "deposito") == (0, 0, 0)


def test_mover_entre_taller_y_deposito_imprime_como_antes(t):
    t.repuesto("FIL-020", "Filtro", "10")
    t.a_la_camioneta("FIL-020", "5")
    assert t.ok("mover", "FIL-020", "3", "--desde", "taller", "--hacia", "deposito") == ["FIL-020;7;3"]
    assert t.ok("mover", "FIL-020", "1", "--desde", "deposito", "--hacia", "taller") == ["FIL-020;8;2"]
    assert t.en("FIL-020", "camioneta") == (5, 0, 5)


def test_mover_desde_la_camioneta_sin_stock_sale_con_3(t):
    t.repuesto("FIL-020", "Filtro", "10")
    t.a_la_camioneta("FIL-020", "1")
    antes = (t.ok("historial"), t.en("FIL-020", "camioneta"))
    t.falla(3, "mover", "FIL-020", "2", "--desde", "camioneta", "--hacia", "taller")
    assert (t.ok("historial"), t.en("FIL-020", "camioneta")) == antes


def test_mover_a_la_misma_ubicacion_sale_con_2(t):
    t.repuesto("FIL-020", "Filtro", "10")
    t.a_la_camioneta("FIL-020", "1")
    t.falla(2, "mover", "FIL-020", "1", "--desde", "camioneta", "--hacia", "camioneta")
    t.falla(2, "mover", "FIL-020", "1", "--desde", "camioneta")
    assert t.en("FIL-020", "camioneta") == (1, 0, 1)
