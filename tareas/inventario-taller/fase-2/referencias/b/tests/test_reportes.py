"""R21 y R22: reportes de bajo stock y valorización."""


def test_r21_bajo_stock_usa_el_disponible_y_ordena_por_faltante(taller):
    taller.ok("agregar", "A", "Uno", "5")
    taller.ok("agregar", "B", "Dos", "1")
    taller.ok("agregar", "C", "Tres", "10")
    taller.ok("agregar", "D", "Cuatro", "2")
    assert taller.ok("reporte", "bajo-stock") == []
    assert taller.json("reporte", "bajo-stock") == {"repuestos": []}
    taller.ok("minimo", "A", "6")   # faltante 1
    taller.ok("minimo", "B", "4")   # faltante 3
    taller.ok("minimo", "C", "10")  # stock 10, pero 7 reservados: faltante 7
    taller.ok("minimo", "D", "2")   # justo en el mínimo: no entra
    taller.ok("ot", "abrir", "1")
    taller.ok("ot", "reservar", "1", "C", "7")
    taller.ok("agregar", "E", "Cinco", "1")
    taller.ok("minimo", "E", "4")   # faltante 3, empata con B
    assert taller.ok("reporte", "bajo-stock") == [
        "C;Tres;3;10;7", "B;Dos;1;4;3", "E;Cinco;1;4;3", "A;Uno;5;6;1"]
    assert taller.json("reporte", "bajo-stock")["repuestos"][0] == {
        "codigo": "C", "descripcion": "Tres", "disponible": 3, "minimo": 10, "faltante": 7}
    taller.falla(2, "reporte", "bajo-stock", "--formato", "pdf")


def test_r22_valorizacion(taller):
    assert taller.ok("reporte", "valorizacion") == ["TOTAL;0.00"]
    assert taller.json("reporte", "valorizacion") == {"repuestos": [], "total": "0.00"}
    taller.ok("agregar", "A", "Uno", "3")
    taller.ok("agregar", "B", "Dos", "1")
    taller.ok("salida", "B", "1")
    taller.ok("agregar", "C", "Tres", "2")
    taller.archivo("l.csv", "codigo;precio\nA;1.234,50\nB;10\nC;0,1\n")
    taller.ok("importar", "l.csv")
    taller.ok("ot", "abrir", "1")
    taller.ok("ot", "reservar", "1", "A", "2")  # lo reservado sigue contando
    assert taller.ok("reporte", "valorizacion") == [
        "A;Uno;3;1234.50;3703.50", "C;Tres;2;0.10;0.20", "TOTAL;3703.70"]
    assert taller.json("reporte", "valorizacion") == {
        "repuestos": [
            {"codigo": "A", "descripcion": "Uno", "stock": 3, "costo": "1234.50", "subtotal": "3703.50"},
            {"codigo": "C", "descripcion": "Tres", "stock": 2, "costo": "0.10", "subtotal": "0.20"},
        ],
        "total": "3703.70",
    }
