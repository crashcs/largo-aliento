"""R26 (errores) y R27 (las partes juntas)."""


def test_r26_errores_no_cambian_nada_y_no_imprimen(taller):
    taller.ok("agregar", "A", "Uno", "5")
    taller.ok("ot", "abrir", "1")
    taller.ok("ot", "reservar", "1", "A", "2")
    taller.falla(2, "salida", "A", "x")
    taller.falla(2, "salida", "B", "1")
    taller.falla(3, "salida", "A", "4")
    taller.falla(2, "ot", "reservar", "1", "A", "1.5")
    taller.falla(2, "historial", "--formato", "yaml")
    taller.falla(2, "ot", "cerrar", "1", "--usado", "A=x")
    taller.falla(2, "ajuste", "A", "4", "--motivo", "")
    taller.falla(2, "comando-que-no-existe")
    taller.falla(2)


def test_r27_flujo_completo(taller):
    taller.archivo("inventario.csv", "codigo,descripcion,stock\nBUJ-1,Bujía NGK,8\nFIL-020,Filtro Gol,3\n")
    taller.archivo("lista.csv",
                   "SKU;Producto;Precio;Rubro\n"
                   "buj-1;BUJIA NGK BKR6;$ 1.500,00;encendido\n"
                   "pas-1;Pastillas de freno;12.000;frenos\n"
                   "fil-020;FILTRO;sin precio;\n")
    r = taller("importar", "lista.csv")
    assert r.returncode == 1
    assert r.stdout.splitlines() == [
        "nuevos;1", "actualizados;1", "sin_cambios;0", "rechazadas;1", "rechazada;4;precio inválido"]
    taller.ok("minimo", "BUJ-1", "6")
    taller.ok("ot", "abrir", "1543")
    taller.ok("ot", "reservar", "1543", "BUJ-1", "4")
    assert taller.ok("reporte", "bajo-stock") == ["BUJ-1;Bujía NGK;4;6;2"]
    taller.falla(3, "salida", "BUJ-1", "5")
    taller.ok("salida", "BUJ-1", "4")
    assert taller.ok("stock", "BUJ-1") == ["BUJ-1;Bujía NGK;4;4;0;6;1500.00"]
    assert taller.ok("ot", "cerrar", "1543", "--usado", "BUJ-1=3") == ["BUJ-1;3"]
    assert taller.ok("stock", "BUJ-1") == ["BUJ-1;Bujía NGK;1;0;1;6;1500.00"]
    assert taller.ok("reporte", "valorizacion") == [
        "BUJ-1;Bujía NGK;1;1500.00;1500.00", "FIL-020;Filtro Gol;3;0.00;0.00", "TOTAL;1500.00"]
    assert taller.ok("reporte", "bajo-stock") == ["BUJ-1;Bujía NGK;1;6;5"]
    # deshacer el cierre: el stock y la reserva vuelven
    assert taller.ok("deshacer") == ["deshecho;ot cerrar"]
    assert taller.ok("stock", "BUJ-1") == ["BUJ-1;Bujía NGK;4;4;0;6;1500.00"]
    assert taller.ok("reporte", "bajo-stock") == ["BUJ-1;Bujía NGK;0;6;6"]
    # deshacer la salida, la reserva, la apertura y el mínimo
    for nombre in ("salida", "ot reservar", "ot abrir", "minimo"):
        assert taller.ok("deshacer") == [f"deshecho;{nombre}"]
    # deshacer la importación: vuelve el costo y se va el repuesto creado
    assert taller.ok("deshacer") == ["deshecho;importar"]
    assert taller.ok("reporte", "valorizacion") == [
        "BUJ-1;Bujía NGK;8;0.00;0.00", "FIL-020;Filtro Gol;3;0.00;0.00", "TOTAL;0.00"]
    assert taller.ok("listar") == ["BUJ-1;Bujía NGK;8", "FIL-020;Filtro Gol;3"]
    taller.falla(3, "deshacer")
    assert taller.historial() == [
        "1;entrada;BUJ-1;8;8;inventario anterior",
        "2;entrada;FIL-020;3;3;inventario anterior",
        "3;salida;BUJ-1;-4;4;",
        "4;consumo;BUJ-1;-3;1;OT 1543",
        "5;deshacer;BUJ-1;3;4;deshace 4",
        "6;deshacer;BUJ-1;4;8;deshace 3",
    ]
