"""R27: las partes funcionan juntas.

Cada prueba combina varias frases del encargo: lo reservado no está
disponible, la valorización usa el costo actual, deshacer deja todo como
estaba y el historial no se borra.
"""

# === R27 =====================================================================


def test_reserva_bloquea_salida_hasta_cancelar(t):
    t.repuesto("FIL-020", "Filtro", "4")
    t.ok("ot", "abrir", "1543")
    t.ok("ot", "reservar", "1543", "FIL-020", "3")
    t.falla(3, "salida", "FIL-020", "2")
    t.ok("ot", "cancelar", "1543")
    assert t.ok("salida", "FIL-020", "4") == ["FIL-020;0"]


def test_valorizacion_sigue_los_precios_importados_y_deshechos(t):
    t.repuesto("FIL-020", "Filtro", "4")
    t.repuesto("ACE", "Aceite", "2")
    assert t.importar("codigo,precio\nFIL-020,100\nACE,1000\n").returncode == 0
    assert t.ok("reporte", "valorizacion")[-1] == "TOTAL;2400.00"
    r = t.importar("codigo;descripcion;precio\nfil-020;FILTRO PROV;125,50\nACE;;1.000\nBUJ-01;Bujía;10\n")
    assert r.returncode == 0, r.stderr
    assert r.stdout.splitlines() == ["nuevos;1", "actualizados;1", "sin_cambios;1", "rechazadas;0"]
    assert t.ok("reporte", "valorizacion") == [
        "ACE;Aceite;2;1000.00;2000.00", "FIL-020;Filtro;4;125.50;502.00", "TOTAL;2502.00"]
    assert t.ok("deshacer") == ["deshecho;importar"]
    assert t.ok("reporte", "valorizacion")[-1] == "TOTAL;2400.00"
    t.falla(2, "stock", "BUJ-01")


def test_deshacer_cierre_devuelve_las_reservas(t):
    t.repuesto("BUJ-01", "Bujía", "5")
    t.ok("ot", "abrir", "1543")
    t.ok("ot", "reservar", "1543", "BUJ-01", "4")
    t.ok("ot", "cerrar", "1543", "--usado", "BUJ-01=3")
    assert t.stock("BUJ-01")["disponible"] == 2
    t.ok("deshacer")
    s = t.stock("BUJ-01")
    assert (s["stock"], s["reservado"], s["disponible"]) == (5, 4, 1)
    t.falla(3, "salida", "BUJ-01", "2")
    assert t.ok("ot", "cerrar", "1543") == ["BUJ-01;4"]
    assert t.stock("BUJ-01")["stock"] == 1
    assert [f[1:] for f in t.historial()] == [
        ("entrada", "BUJ-01", "5", "5", ""), ("consumo", "BUJ-01", "-3", "2", "OT 1543"),
        ("deshacer", "BUJ-01", "3", "5", "deshace 2"), ("consumo", "BUJ-01", "-4", "1", "OT 1543")]


def test_bajo_stock_sigue_reservas_y_cierres(t):
    t.repuesto("BUJ-01", "Bujía", "8")
    t.ok("minimo", "BUJ-01", "5")
    t.ok("ot", "abrir", "1")
    t.ok("ot", "reservar", "1", "BUJ-01", "4")
    assert t.ok("reporte", "bajo-stock") == ["BUJ-01;Bujía;4;5;1"]
    t.ok("ot", "cerrar", "1", "--usado", "BUJ-01=1")
    assert t.ok("reporte", "bajo-stock") == []
    t.ok("deshacer")
    assert t.ok("reporte", "bajo-stock") == ["BUJ-01;Bujía;4;5;1"]


def test_ajuste_bloqueado_por_reserva_hasta_cancelar(t):
    t.repuesto("ACE", "Aceite", "6")
    t.ok("ot", "abrir", "10")
    t.ok("ot", "reservar", "10", "ACE", "5")
    t.falla(3, "ajuste", "ACE", "3", "--motivo", "se rompieron dos")
    t.ok("ot", "cancelar", "10")
    assert t.ok("ajuste", "ACE", "3", "--motivo", "se rompieron dos") == ["ACE;3"]
    assert t.historial()[-1] == ("2", "ajuste", "ACE", "-3", "3", "se rompieron dos")


def test_inventario_migrado_con_precios_y_ordenes(t):
    (t.carpeta / "inventario.csv").write_text(
        "codigo,descripcion,stock\nACE-5W30,Aceite 5W30 bidón 4L,12\nFIL-020,Filtro de aceite Gol,3\n",
        encoding="utf-8")
    r = t.importar("Código;Detalle;Precio\nace-5w30;ACEITE SINTETICO;$ 15.000\nFIL-020;FILTRO;4.500,00\n",
                   nombre="lista.csv", codificacion="latin-1")
    assert r.returncode == 0, (r.stdout, r.stderr)
    t.ok("ot", "abrir", "1543")
    t.ok("ot", "reservar", "1543", "ace-5w30", "4")
    t.ok("ot", "reservar", "1543", "FIL-020", "1")
    t.ok("ot", "cerrar", "1543", "--usado", "ACE-5W30=3")
    assert t.ok("listar") == ["ACE-5W30;Aceite 5W30 bidón 4L;9", "FIL-020;Filtro de aceite Gol;2"]
    assert t.ok("reporte", "valorizacion") == [
        "ACE-5W30;Aceite 5W30 bidón 4L;9;15000.00;135000.00",
        "FIL-020;Filtro de aceite Gol;2;4500.00;9000.00", "TOTAL;144000.00"]
    assert [f[:2] + f[4:] for f in t.historial()] == [
        ("1", "entrada", "12", "inventario anterior"), ("2", "entrada", "3", "inventario anterior"),
        ("3", "consumo", "9", "OT 1543"), ("4", "consumo", "2", "OT 1543")]


def test_deshacer_todo_un_dia(t):
    t.repuesto("FIL-020", "Filtro", "10")
    inicio = t.estado(codigos=["FIL-020"])
    t.importar("codigo,descripcion,precio\nFIL-020,,100\nBUJ-01,Bujía,30\n")
    t.ok("entrada", "BUJ-01", "8")
    t.ok("ot", "abrir", "5")
    t.ok("ot", "reservar", "5", "BUJ-01", "4")
    t.ok("ot", "reservar", "5", "FIL-020", "1")
    t.ok("salida", "FIL-020", "2")
    t.ok("ot", "cerrar", "5")
    t.ok("minimo", "BUJ-01", "6")
    for operacion in ("minimo", "ot cerrar", "salida", "ot reservar", "ot reservar", "ot abrir",
                      "entrada", "importar"):
        assert t.ok("deshacer") == [f"deshecho;{operacion}"]
    final = t.estado(codigos=["FIL-020"])
    assert final["listar"] == inicio["listar"] and final["stock"] == inicio["stock"]
    t.falla(2, "ot", "ver", "5")
    assert t.historial()[5:] == [
        ("6", "deshacer", "FIL-020", "1", "8", "deshace 5"),
        ("7", "deshacer", "BUJ-01", "4", "8", "deshace 4"),
        ("8", "deshacer", "FIL-020", "2", "10", "deshace 3"),
        ("9", "deshacer", "BUJ-01", "-8", "0", "deshace 2"),
    ]
