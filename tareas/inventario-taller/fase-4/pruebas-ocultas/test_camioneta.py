"""H1: la camioneta en entradas, salidas, ajustes y consultas.

Encargo de la fase 4: "Todo lo que hoy acepta `--ubicacion taller|deposito`
(`entrada`, `salida`, `ajuste`, `stock`, `historial`, `reporte valorizacion` y
`pedido recibir`) acepta también `camioneta`, y funciona igual que con las otras
dos. Sin `--ubicacion`, lo de siempre [...] `listar`, `buscar`, `stock` y los
reportes muestran el total, ahora de las tres." Una ubicación que no sea una de
las tres sale con 2.

Cada prueba empieza con algo en la camioneta, que un repo de la fase 3 rechaza.
"""


def test_entrada_en_la_camioneta(t):
    t.repuesto("FIL-020", "Filtro", "10")
    assert t.ok("entrada", "fil-020", "3", "--ubicacion", "camioneta", "--nota", "auxilio") == ["FIL-020;3"]
    assert t.en("FIL-020", "camioneta") == (3, 0, 3)
    assert t.en("FIL-020", "taller") == (10, 0, 10)
    assert t.historial()[-1] == ("2", "entrada", "FIL-020", "3", "3", "auxilio")


def test_salida_de_la_camioneta(t):
    t.repuesto("FIL-020", "Filtro", "10")
    t.a_la_camioneta("FIL-020", "3")
    assert t.ok("salida", "FIL-020", "2", "--ubicacion", "camioneta") == ["FIL-020;1"]
    assert t.en("FIL-020", "camioneta") == (1, 0, 1)
    assert t.en("FIL-020", "taller") == (10, 0, 10)
    t.falla(3, "salida", "FIL-020", "2", "--ubicacion", "camioneta")
    assert t.en("FIL-020", "camioneta") == (1, 0, 1)


def test_ajuste_en_la_camioneta(t):
    t.repuesto("FIL-020", "Filtro", "10")
    t.a_la_camioneta("FIL-020", "3")
    assert t.ok("ajuste", "FIL-020", "1", "--motivo", "conteo camioneta", "--ubicacion", "camioneta") == ["FIL-020;1"]
    assert t.historial()[-1] == ("3", "ajuste", "FIL-020", "-2", "1", "conteo camioneta")
    assert t.stock("FIL-020")["stock"] == 11


def test_stock_de_la_camioneta(t):
    t.repuesto("FIL-020", "Filtro", "10")
    t.a_la_camioneta("FIL-020", "4")
    assert t.ok("stock", "FIL-020", "--ubicacion", "camioneta") == ["FIL-020;Filtro;4;0;4;0;0.00"]
    assert t.json("stock", "FIL-020", "--ubicacion", "camioneta") == {
        "codigo": "FIL-020", "descripcion": "Filtro", "stock": 4, "reservado": 0, "disponible": 4,
        "minimo": 0, "costo": "0.00"}
    t.repuesto("ACE", "Aceite", "1")
    assert t.ok("stock", "ACE", "--ubicacion", "camioneta") == ["ACE;Aceite;0;0;0;0;0.00"]


def test_historial_de_la_camioneta(t):
    t.repuesto("FIL-020", "Filtro", "10")
    t.a_la_camioneta("FIL-020", "4")
    t.ok("entrada", "FIL-020", "1", "--ubicacion", "deposito")
    t.ok("salida", "FIL-020", "1", "--ubicacion", "camioneta", "--nota", "auxilio ruta 2")
    assert t.historial("--ubicacion", "camioneta") == [
        ("2", "entrada", "FIL-020", "4", "4", ""),
        ("4", "salida", "FIL-020", "-1", "3", "auxilio ruta 2"),
    ]
    assert [f[0] for f in t.historial("fil-020", "--ubicacion", "camioneta")] == ["2", "4"]
    assert [m["numero"] for m in t.json("historial", "--ubicacion", "camioneta")["movimientos"]] == [2, 4]


def test_valorizacion_de_la_camioneta(t):
    assert t.importar("codigo;descripcion;precio\nFIL-020;Filtro;100\nACE;Aceite;1.000\n").returncode == 0
    t.a_la_camioneta("FIL-020", "3")
    t.ok("entrada", "ACE", "2")
    assert t.ok("reporte", "valorizacion", "--ubicacion", "camioneta") == [
        "FIL-020;Filtro;3;100.00;300.00", "TOTAL;300.00"]
    assert t.json("reporte", "valorizacion", "--ubicacion", "camioneta")["total"] == "300.00"
    t.ok("salida", "FIL-020", "3", "--ubicacion", "camioneta")
    assert t.ok("reporte", "valorizacion", "--ubicacion", "camioneta") == ["TOTAL;0.00"]


def test_sin_ubicacion_los_totales_cuentan_la_camioneta(t):
    t.repuesto("FIL-020", "Filtro de aceite", "2")
    t.ok("minimo", "FIL-020", "6")
    t.a_la_camioneta("FIL-020", "3")
    t.ok("entrada", "FIL-020", "1", "--ubicacion", "deposito")
    assert t.ok("listar") == ["FIL-020;Filtro de aceite;6"]
    assert t.ok("buscar", "filtro") == ["FIL-020;Filtro de aceite;6"]
    assert t.stock("FIL-020")["stock"] == 6
    assert t.ok("reporte", "bajo-stock") == []
    t.ok("salida", "FIL-020", "1", "--ubicacion", "camioneta")
    assert t.ok("reporte", "bajo-stock") == ["FIL-020;Filtro de aceite;5;6;1"]


def test_solo_en_la_camioneta_aparece_en_listar(t):
    assert t.importar("codigo;descripcion;precio\nLAM-H4;Lámpara H4;500\n").returncode == 0
    t.a_la_camioneta("LAM-H4", "2")
    assert t.ok("listar") == ["LAM-H4;Lámpara H4;2"]
    assert t.ok("reporte", "valorizacion") == ["LAM-H4;Lámpara H4;2;500.00;1000.00", "TOTAL;1000.00"]
    assert t.en("LAM-H4", "taller") == (0, 0, 0)


def test_ubicacion_invalida_sigue_saliendo_con_2(t):
    t.repuesto("FIL-020", "Filtro", "10")
    t.a_la_camioneta("FIL-020", "1")
    antes = (t.ok("listar"), t.ok("historial"))
    t.falla(2, "entrada", "FIL-020", "1", "--ubicacion", "camion")
    t.falla(2, "salida", "FIL-020", "1", "--ubicacion", "galpon")
    t.falla(2, "stock", "FIL-020", "--ubicacion", "camionetas")
    t.falla(2, "reporte", "valorizacion", "--ubicacion", "auto")
    t.falla(2, "mover", "FIL-020", "1", "--desde", "camioneta", "--hacia", "local2")
    assert (t.ok("listar"), t.ok("historial")) == antes
