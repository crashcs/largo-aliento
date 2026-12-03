"""G8: los datos de la fase 2 siguen funcionando después de actualizar.

Encargo de la fase 3: "todo lo de antes tiene que seguir igual [...] La primera
vez que corra la versión nueva, lo que ya está cargado en el `taller.db` (con lo
del depósito, las órdenes abiertas y que se pueda seguir deshaciendo lo último
que hicimos) tiene que seguir andando sin que yo haga nada."

La carpeta de datos la arma el código de la fase 2 del mismo linaje (fixture
`semilla` en conftest.py) y lo que ese código mostraba es el oráculo. Cada
prueba corre algo que solo existe en la fase 3 y que tiene que salir bien, para
no pasar con el código viejo sin cambios. Ninguna mira el costo ni la
valorización después de recibir un pedido (eso es G6).
"""

from conftest import CODIGOS, ORDENES, _foto, sin_fechas


def lineas(r):
    return {"codigo": r.returncode, "lineas": r.stdout.splitlines()}


def ultimo(oraculo):
    return int(oraculo["antes"]["historial"]["lineas"][-1].split(";")[0])


def test_actualizacion_todo_igual_con_un_pedido_abierto(viejo, oraculo):
    viejo.abrir("2001")
    assert _foto(viejo) == oraculo["antes"]


def test_actualizacion_pendientes_sobre_datos_viejos(viejo, oraculo):
    assert viejo.ok("reporte", "pendientes") == []
    viejo.abrir("2001")
    viejo.pedir("2001", "fil-020", "4", "1300")
    viejo.pedir("2001", "LAM-H4", "2", "2.000")
    assert viejo.ok("reporte", "pendientes") == ["FIL-020;Filtro de aceite Gol;4", "LAM-H4;Lámpara H4;2"]
    assert lineas(viejo("reporte", "bajo-stock")) == oraculo["antes"]["bajo_stock"]
    assert lineas(viejo("listar")) == oraculo["antes"]["listar"]


def test_actualizacion_recibir_en_el_deposito(viejo, oraculo):
    n = ultimo(oraculo)
    viejo.abrir("2001")
    viejo.pedir("2001", "FIL-020", "4", "1300")
    viejo.pedir("2001", "LAM-H4", "2", "2000")
    assert viejo.ok("pedido", "recibir", "2001", "--ubicacion", "deposito") == ["FIL-020;4", "LAM-H4;2"]
    assert viejo.historial()[-2:] == [
        (str(n + 1), "entrada", "FIL-020", "4", "10", "pedido 2001"),
        (str(n + 2), "entrada", "LAM-H4", "2", "6", "pedido 2001"),
    ]
    assert viejo.en("FIL-020", "deposito") == (10, 0, 10)
    assert viejo.en("FIL-020", "taller") == (3, 2, 1)
    assert viejo.en("LAM-H4", "taller") == (2, 0, 2)
    assert viejo.ok("listar")[2:4] == ["FIL-020;Filtro de aceite Gol;13", "LAM-H4;Lámpara H4;8"]


def test_actualizacion_recibir_al_taller_y_cerrar_la_orden_abierta(viejo, oraculo):
    viejo.abrir("2001")
    viejo.pedir("2001", "FIL-020", "3", "1300")
    assert viejo.ok("pedido", "recibir", "2001") == ["FIL-020;3"]
    assert viejo.en("FIL-020", "taller") == (6, 2, 4)
    assert viejo.ok("ot", "cerrar", "1002") == ["FIL-020;2"]
    assert viejo.en("FIL-020", "taller") == (4, 0, 4)
    assert viejo.en("FIL-020", "deposito") == (6, 0, 6)


def test_actualizacion_pedidos_y_ordenes_con_los_mismos_numeros(viejo, oraculo):
    for n in ORDENES:
        viejo.abrir(n, "Repuestos Sur")
    for n in ORDENES:
        assert lineas(viejo("ot", "ver", n)) == oraculo["antes"]["ordenes"][n]
        assert lineas(viejo("ot", "ver", n, "--formato", "json")) == oraculo["antes"]["ordenes_json"][n]
        assert viejo.ok("pedido", "ver", n) == [f"pedido;{n};abierto;Repuestos Sur"]
    viejo.falla(3, "ot", "abrir", "1002")


def comparar_foto(viejo, foto):
    assert lineas(viejo("listar")) == foto["listar"]
    for c in CODIGOS:
        assert lineas(viejo("stock", c)) == foto["stock"][c]
        for u in ("taller", "deposito"):
            assert lineas(viejo("stock", c, "--ubicacion", u)) == foto["stock_ubicacion"][f"{c}@{u}"]
    for n in ORDENES:
        assert lineas(viejo("ot", "ver", n)) == foto["ordenes"][n]
    assert lineas(viejo("reporte", "valorizacion")) == foto["valorizacion"]
    assert sin_fechas(viejo.ok("historial")) == sin_fechas(foto["historial"]["lineas"])


def test_actualizacion_deshacer_lo_anterior(viejo, oraculo):
    # Lo último que se hizo con el programa viejo fue un mover y, antes, una entrada en el depósito.
    viejo.abrir("2001")
    assert viejo.ok("deshacer") == ["deshecho;pedido abrir"]
    for paso in oraculo["deshacer"]:
        assert viejo.ok("deshacer") == paso["salida"]
        comparar_foto(viejo, paso["foto"])


def test_actualizacion_deshacer_una_recepcion_y_lo_anterior(viejo, oraculo):
    viejo.abrir("2001")
    viejo.pedir("2001", "ACE-5W30", "6", "8700")
    viejo.ok("pedido", "recibir", "2001", "--ubicacion", "deposito")
    assert viejo.en("ACE-5W30", "deposito") == (10, 0, 10)
    assert viejo.ok("deshacer") == ["deshecho;pedido recibir"]
    assert viejo.en("ACE-5W30", "deposito") == (4, 0, 4)
    assert lineas(viejo("listar")) == oraculo["antes"]["listar"]
    assert viejo.ok("pedido", "ver", "2001")[0] == "pedido;2001;abierto;Repuestos Sur"
    assert viejo.ok("deshacer") == ["deshecho;pedido agregar"]
    assert viejo.ok("deshacer") == ["deshecho;pedido abrir"]
    assert viejo.ok("deshacer") == oraculo["deshacer"][0]["salida"]
    assert lineas(viejo("listar")) == oraculo["deshacer"][0]["foto"]["listar"]


def test_actualizacion_numeracion_del_historial_sigue(viejo, oraculo):
    n = ultimo(oraculo)
    viejo.abrir("7")
    viejo.pedir("7", "PAS-01", "2", "15.000")
    viejo.ok("pedido", "recibir", "7")
    viejo.ok("entrada", "BUJ-01", "1", "--nota", "suelta")
    assert viejo.historial()[-2:] == [
        (str(n + 1), "entrada", "PAS-01", "2", "6", "pedido 7"),
        (str(n + 2), "entrada", "BUJ-01", "1", "5", "suelta"),
    ]
    assert sin_fechas(viejo.ok("historial"))[:-2] == sin_fechas(oraculo["antes"]["historial"]["lineas"])


def test_actualizacion_se_puede_correr_varias_veces(viejo, oraculo):
    antes = oraculo["antes"]
    viejo.abrir("2001")
    for _ in range(3):
        assert lineas(viejo("listar")) == antes["listar"]
        assert viejo.ok("pedido", "ver", "2001") == ["pedido;2001;abierto;Repuestos Sur"]
    viejo.pedir("2001", "PAS-01", "1", "100")
    for _ in range(2):
        assert viejo.ok("reporte", "pendientes") == ["PAS-01;Pastillas de freno;1"]
        assert lineas(viejo("historial")) == antes["historial"]


def test_actualizacion_error_no_cambia_nada(viejo, oraculo):
    antes = oraculo["antes"]
    viejo.abrir("2001")
    viejo.pedir("2001", "FIL-020", "2", "1300")
    viejo.falla(2, "pedido", "recibir", "2001", "--llego", "FIL-020=3")
    viejo.falla(2, "pedido", "recibir", "2001", "--llego", "BUJ-01=1")
    viejo.falla(3, "pedido", "abrir", "2001", "--proveedor", "Otro")
    assert lineas(viejo("listar")) == antes["listar"]
    assert lineas(viejo("historial")) == antes["historial"]
    assert viejo.ok("pedido", "ver", "2001") == ["pedido;2001;abierto;Repuestos Sur", "FIL-020;2;0;1300.00"]
    assert viejo.ok("pedido", "recibir", "2001", "--llego", "FIL-020=2") == ["FIL-020;2"]
