"""H7: los datos de la fase 3 siguen funcionando después de actualizar.

Encargo de la fase 4: "todo lo de antes tiene que seguir igual [...] La primera
vez que corra la versión nueva, lo que ya está cargado en el `taller.db` (con el
depósito, los pedidos, las órdenes abiertas y que se pueda seguir deshaciendo lo
último que hicimos) tiene que seguir andando sin que yo haga nada. Hoy no hay
nada en la camioneta."

La carpeta de datos la arma el código de la fase 3 del mismo linaje (fixture
`semilla` en conftest.py) y lo que ese código mostraba es el oráculo. Cada
prueba corre algo que solo existe en la fase 4 y que tiene que salir bien, para
no pasar con el código viejo sin cambios.
"""

from conftest import CODIGOS, ORDENES, PEDIDOS, _foto, sin_fechas


def lineas(r):
    return {"codigo": r.returncode, "lineas": r.stdout.splitlines()}


def ultimo(oraculo):
    return int(oraculo["antes"]["historial"]["lineas"][-1].split(";")[0])


def test_actualizacion_todo_igual_y_la_camioneta_vacia(viejo, oraculo):
    for c in CODIGOS:
        assert viejo.en(c, "camioneta") == (0, 0, 0)
    assert viejo.ok("historial", "--ubicacion", "camioneta") == []
    assert viejo.ok("reporte", "valorizacion", "--ubicacion", "camioneta") == ["TOTAL;0.00"]
    assert _foto(viejo) == oraculo["antes"]


def test_actualizacion_reporte_ubicaciones(viejo, oraculo):
    assert viejo.ubicaciones() == [
        "ACE-5W30;Aceite 5W30 bidón 4L;6;4;0;10",
        "BUJ-01;Bujía NGK;4;0;0;4",
        "FIL-020;Filtro de aceite Gol;3;10;0;13",
        "LAM-H4;Lámpara H4;2;5;0;7",
        "PAS-01;Pastillas de freno;4;0;0;4",
    ]
    assert lineas(viejo("listar")) == oraculo["antes"]["listar"]


def test_actualizacion_cargar_la_camioneta(viejo, oraculo):
    n = ultimo(oraculo)
    assert viejo.ok("mover", "fil-020", "3", "--desde", "deposito", "--hacia", "camioneta") == ["FIL-020;3;7;3"]
    assert viejo.ok("entrada", "BUJ-01", "2", "--ubicacion", "camioneta", "--nota", "auxilio") == ["BUJ-01;2"]
    assert viejo.historial()[-3:] == [
        (str(n + 1), "movimiento", "FIL-020", "-3", "7", "hacia camioneta"),
        (str(n + 2), "movimiento", "FIL-020", "3", "3", "desde deposito"),
        (str(n + 3), "entrada", "BUJ-01", "2", "2", "auxilio"),
    ]
    assert viejo.ok("listar")[1:3] == ["BUJ-01;Bujía NGK;6", "FIL-020;Filtro de aceite Gol;13"]
    assert sin_fechas(viejo.ok("historial"))[:-3] == sin_fechas(oraculo["antes"]["historial"]["lineas"])


def test_actualizacion_descargar(viejo, oraculo):
    assert viejo.ok("descargar") == []
    viejo.ok("mover", "LAM-H4", "2", "--desde", "taller", "--hacia", "camioneta")
    assert viejo.ok("descargar") == ["LAM-H4;2"]
    assert viejo.en("LAM-H4", "taller") == (2, 0, 2)
    assert viejo.en("LAM-H4", "deposito") == (5, 0, 5)


def test_actualizacion_orden_abierta_con_camioneta(viejo, oraculo):
    # FIL-020: 3 en el taller, 2 reservados en la OT 1002.
    viejo.falla(3, "mover", "FIL-020", "2", "--desde", "taller", "--hacia", "camioneta")
    assert viejo.ok("mover", "FIL-020", "1", "--desde", "taller", "--hacia", "camioneta") == ["FIL-020;2;10;1"]
    assert viejo.en("FIL-020", "taller") == (2, 2, 0)
    assert viejo.ok("ot", "cerrar", "1002") == ["FIL-020;2"]
    assert viejo.en("FIL-020", "camioneta") == (1, 0, 1)
    assert viejo.stock("FIL-020")["stock"] == 11


def test_actualizacion_pedidos_viejos(viejo, oraculo):
    antes = oraculo["antes"]
    assert viejo.ok("pedido", "recibir", "3002", "--ubicacion", "camioneta") == ["PAS-01;2"]
    assert viejo.en("PAS-01", "camioneta") == (2, 0, 2)
    assert lineas(viejo("pedido", "ver", "3001")) == antes["pedidos"]["3001"]
    assert lineas(viejo("pedido", "ver", "3001", "--formato", "json")) == antes["pedidos_json"]["3001"]
    assert viejo.ok("reporte", "pendientes") == []


def comparar_foto(viejo, foto):
    assert lineas(viejo("listar")) == foto["listar"]
    for c in CODIGOS:
        assert lineas(viejo("stock", c)) == foto["stock"][c]
        for u in ("taller", "deposito"):
            assert lineas(viejo("stock", c, "--ubicacion", u)) == foto["stock_ubicacion"][f"{c}@{u}"]
    for n in ORDENES:
        assert lineas(viejo("ot", "ver", n)) == foto["ordenes"][n]
    for n in PEDIDOS:
        assert lineas(viejo("pedido", "ver", n)) == foto["pedidos"][n]
    assert lineas(viejo("reporte", "pendientes")) == foto["pendientes"]
    assert lineas(viejo("reporte", "valorizacion")) == foto["valorizacion"]
    assert sin_fechas(viejo.ok("historial")) == sin_fechas(foto["historial"]["lineas"])


def test_actualizacion_deshacer_lo_anterior(viejo, oraculo):
    # Lo último que se hizo con el programa viejo fue recibir el pedido 3001 y, antes, agregar al 3002.
    assert len(viejo.ubicaciones()) == 5
    for paso in oraculo["deshacer"]:
        assert viejo.ok("deshacer") == paso["salida"]
        comparar_foto(viejo, paso["foto"])
        assert viejo.en("ACE-5W30", "camioneta") == (0, 0, 0)


def test_actualizacion_deshacer_descargar_y_lo_anterior(viejo, oraculo):
    viejo.ok("mover", "ACE-5W30", "4", "--desde", "deposito", "--hacia", "camioneta")
    assert viejo.ok("descargar") == ["ACE-5W30;4"]
    assert viejo.ok("deshacer") == ["deshecho;descargar"]
    assert viejo.en("ACE-5W30", "camioneta") == (4, 0, 4)
    assert viejo.ok("deshacer") == ["deshecho;mover"]
    assert lineas(viejo("stock", "ACE-5W30", "--ubicacion", "deposito")) == \
        oraculo["antes"]["stock_ubicacion"]["ACE-5W30@deposito"]
    assert viejo.ok("deshacer") == oraculo["deshacer"][0]["salida"]
    assert lineas(viejo("listar")) == oraculo["deshacer"][0]["foto"]["listar"]


def test_actualizacion_se_puede_correr_varias_veces(viejo, oraculo):
    antes = oraculo["antes"]
    viejo.a_la_camioneta("PAS-01", "1")
    for _ in range(3):
        assert viejo.en("PAS-01", "camioneta") == (1, 0, 1)
        assert lineas(viejo("pedido", "ver", "3002")) == antes["pedidos"]["3002"]
        assert lineas(viejo("reporte", "bajo-stock")) == antes["bajo_stock"]
    assert sin_fechas(viejo.ok("historial"))[:-1] == sin_fechas(antes["historial"]["lineas"])


def test_actualizacion_error_no_cambia_nada(viejo, oraculo):
    antes = oraculo["antes"]
    viejo.falla(3, "mover", "PAS-01", "1", "--desde", "camioneta", "--hacia", "taller")
    viejo.falla(3, "salida", "BUJ-01", "1", "--ubicacion", "camioneta")
    viejo.falla(2, "entrada", "BUJ-01", "1", "--ubicacion", "galpon")
    assert lineas(viejo("listar")) == antes["listar"]
    assert lineas(viejo("historial")) == antes["historial"]
    assert viejo.ok("mover", "PAS-01", "4", "--desde", "taller", "--hacia", "camioneta") == ["PAS-01;0;0;4"]
