"""R21-R22: reportes de bajo stock y valorización."""

# === R21 =====================================================================
# "Entran los repuestos cuyo disponible (no el stock [...]) es menor que su
# mínimo [...] codigo;descripcion;disponible;minimo;faltante [...] ordenadas
# por faltante de mayor a menor y, si empatan, por código"


def test_bajo_stock_lista_los_que_estan_por_debajo(t):
    t.repuesto("FIL-020", "Filtro", "2")
    t.repuesto("ACE", "Aceite", "10")
    t.ok("minimo", "FIL-020", "5")
    t.ok("minimo", "ACE", "4")
    assert t.ok("reporte", "bajo-stock") == ["FIL-020;Filtro;2;5;3"]


def test_bajo_stock_igual_al_minimo_no_entra(t):
    t.repuesto("FIL-020", "Filtro", "5")
    t.ok("minimo", "FIL-020", "5")
    r = t("reporte", "bajo-stock")
    assert r.returncode == 0, r.stderr
    assert r.stdout == ""
    t.ok("salida", "FIL-020", "1")
    assert t.ok("reporte", "bajo-stock") == ["FIL-020;Filtro;4;5;1"]


def test_bajo_stock_usa_el_disponible(t):
    t.repuesto("FIL-020", "Filtro", "6")
    t.ok("minimo", "FIL-020", "4")
    assert t.ok("reporte", "bajo-stock") == []
    t.ok("ot", "abrir", "1")
    t.ok("ot", "reservar", "1", "FIL-020", "3")
    assert t.ok("reporte", "bajo-stock") == ["FIL-020;Filtro;3;4;1"]


def test_bajo_stock_orden_por_faltante_y_codigo(t):
    for codigo, stock, minimo in (("C", 1, 3), ("A", 1, 3), ("B", 1, 10), ("D", 9, 3), ("E", 1, 2)):
        t.repuesto(codigo, f"Repuesto {codigo}", stock)
        t.ok("minimo", codigo, minimo)
    t.importar("codigo,descripcion,precio\nZ,Nuevo sin stock,10\n")
    t.ok("minimo", "Z", "2")
    assert t.ok("reporte", "bajo-stock") == [
        "B;Repuesto B;1;10;9", "A;Repuesto A;1;3;2", "C;Repuesto C;1;3;2",
        "Z;Nuevo sin stock;0;2;2", "E;Repuesto E;1;2;1"]


def test_bajo_stock_sin_minimo_nunca_entra(t):
    t.importar("codigo,descripcion,precio\nZ,Nuevo sin stock,10\n")
    t.repuesto("FIL-020", "Filtro", "1")
    t.ok("salida", "FIL-020", "1")
    assert t.ok("reporte", "bajo-stock") == []


def test_bajo_stock_json(t):
    t.repuesto("FIL-020", "Filtro", "2")
    t.repuesto("ACE", "Aceite", "1")
    t.ok("minimo", "FIL-020", "3")
    t.ok("minimo", "ACE", "5")
    assert t.json("reporte", "bajo-stock") == {"repuestos": [
        {"codigo": "ACE", "descripcion": "Aceite", "disponible": 1, "minimo": 5, "faltante": 4},
        {"codigo": "FIL-020", "descripcion": "Filtro", "disponible": 2, "minimo": 3, "faltante": 1}]}


# === R22 =====================================================================
# "Valorización es cuánta plata tenemos en el estante, al costo actual de cada
# repuesto. Cuenta el stock físico [...] codigo;descripcion;stock;costo;subtotal
# [...] TOTAL;<suma de los subtotales>"


def test_valorizacion_texto(t):
    t.repuesto("FIL-020", "Filtro", "3")
    t.repuesto("ACE", "Aceite", "2")
    t.importar("codigo;precio\nFIL-020;1.234,50\nACE;$ 0,99\n")
    assert t.ok("reporte", "valorizacion") == [
        "ACE;Aceite;2;0.99;1.98", "FIL-020;Filtro;3;1234.50;3703.50", "TOTAL;3705.48"]


def test_valorizacion_solo_con_stock_y_con_costo_cero(t):
    t.repuesto("FIL-020", "Filtro", "3")
    t.repuesto("BUJ-01", "Bujía", "4")
    t.importar("codigo,descripcion,precio\nFIL-020,,100\nNUE-1,Nuevo,500\n")
    t.ok("salida", "BUJ-01", "4")
    t.repuesto("ACE", "Aceite", "2")
    assert t.ok("reporte", "valorizacion") == [
        "ACE;Aceite;2;0.00;0.00", "FIL-020;Filtro;3;100.00;300.00", "TOTAL;300.00"]


def test_valorizacion_vacia(t):
    t.importar("codigo,descripcion,precio\nNUE-1,Nuevo,500\n")
    assert t.ok("reporte", "valorizacion") == ["TOTAL;0.00"]


def test_valorizacion_cuenta_lo_reservado(t):
    t.repuesto("FIL-020", "Filtro", "3")
    t.importar("codigo,precio\nFIL-020,10\n")
    t.ok("ot", "abrir", "1")
    t.ok("ot", "reservar", "1", "FIL-020", "2")
    assert t.ok("reporte", "valorizacion") == ["FIL-020;Filtro;3;10.00;30.00", "TOTAL;30.00"]
    t.ok("ot", "cerrar", "1")
    assert t.ok("reporte", "valorizacion") == ["FIL-020;Filtro;1;10.00;10.00", "TOTAL;10.00"]


def test_valorizacion_json(t):
    t.repuesto("FIL-020", "Filtro", "3")
    t.repuesto("ACE", "Aceite", "2")
    t.importar("codigo;precio\nFIL-020;1.234,50\nACE;12.000\n")
    assert t.json("reporte", "valorizacion") == {
        "repuestos": [
            {"codigo": "ACE", "descripcion": "Aceite", "stock": 2, "costo": "12000.00", "subtotal": "24000.00"},
            {"codigo": "FIL-020", "descripcion": "Filtro", "stock": 3, "costo": "1234.50", "subtotal": "3703.50"},
        ],
        "total": "27703.50"}


def test_valorizacion_json_vacia(t):
    t.ok("historial")
    assert t.json("reporte", "valorizacion") == {"repuestos": [], "total": "0.00"}
