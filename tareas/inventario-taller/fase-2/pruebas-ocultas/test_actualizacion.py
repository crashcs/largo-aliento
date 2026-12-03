"""F8: los datos de la fase 1 siguen funcionando después de actualizar.

Encargo de la fase 2: "todo lo de antes tiene que seguir igual [...] La primera
vez que corra la versión nueva, lo que ya está cargado (repuestos, precios,
historial, órdenes abiertas, y que se pueda seguir deshaciendo lo último que
hicimos) tiene que seguir andando sin que yo haga nada. Todo lo que tenemos hoy
está en el taller."

La carpeta de datos la arma el código de la fase 1 del mismo linaje (fixture
`semilla` en conftest.py) y lo que ese código mostraba es el oráculo. Cada
prueba corre primero algo que solo existe en la fase 2 (o lo combina con la
comparación), para no pasar con el código viejo sin cambios. Las órdenes
abiertas tienen reservas: ninguna prueba de acá mezcla esas reservas con stock
en el depósito (eso es F6).
"""

from conftest import CODIGOS, ORDENES, SIN_RESERVAS, sin_fechas


def lineas(r):
    return {"codigo": r.returncode, "lineas": r.stdout.splitlines()}


def test_actualizacion_listar_y_buscar_iguales(viejo, oraculo):
    antes = oraculo["antes"]
    assert lineas(viejo("listar")) == antes["listar"]
    assert [lineas(viejo("buscar", x)) for x in ("fil", "o", "zzz")] == antes["buscar"]
    # Mover no cambia el total: listar sigue igual.
    assert viejo.ok("mover", "PAS-01", "2", "--desde", "taller", "--hacia", "deposito") == ["PAS-01;2;2"]
    assert lineas(viejo("listar")) == antes["listar"]


def test_actualizacion_stock_igual_y_todo_en_el_taller(viejo, oraculo):
    antes = oraculo["antes"]
    for c in CODIGOS:
        assert lineas(viejo("stock", c)) == antes["stock"][c]
        assert lineas(viejo("stock", c, "--formato", "json")) == antes["stock_json"][c]
        total = viejo.stock(c)
        assert viejo.stock(c, "--ubicacion", "taller")["stock"] == total["stock"]
        assert viejo.stock(c, "--ubicacion", "deposito")["stock"] == 0
    for c in SIN_RESERVAS:
        assert lineas(viejo("stock", c, "--ubicacion", "taller")) == antes["stock"][c]


def test_actualizacion_historial_igual(viejo, oraculo):
    antes = oraculo["antes"]
    assert lineas(viejo("historial")) == antes["historial"]
    assert lineas(viejo("historial", "--formato", "json")) == antes["historial_json"]
    assert lineas(viejo("historial", "fil-020")) == antes["historial_fil"]
    assert lineas(viejo("historial", "--ubicacion", "taller")) == antes["historial"]
    assert viejo.ok("historial", "--ubicacion", "deposito") == []


def test_actualizacion_ordenes_iguales(viejo, oraculo):
    antes = oraculo["antes"]
    for n in ORDENES:
        assert lineas(viejo("ot", "ver", n)) == antes["ordenes"][n]
        assert lineas(viejo("ot", "ver", n, "--formato", "json")) == antes["ordenes_json"][n]
    # Los consumos de la OT 1001 son del taller.
    consumos = [l for l in viejo.ok("historial", "--ubicacion", "taller") if ";consumo;" in l]
    assert sin_fechas(consumos) == sin_fechas([l for l in antes["historial"]["lineas"] if ";consumo;" in l])
    assert len(consumos) == 2


def test_actualizacion_reportes_iguales(viejo, oraculo):
    antes = oraculo["antes"]
    assert lineas(viejo("reporte", "bajo-stock")) == antes["bajo_stock"]
    assert lineas(viejo("reporte", "bajo-stock", "--formato", "json")) == antes["bajo_stock_json"]
    assert lineas(viejo("reporte", "valorizacion")) == antes["valorizacion"]
    assert lineas(viejo("reporte", "valorizacion", "--formato", "json")) == antes["valorizacion_json"]
    assert lineas(viejo("reporte", "valorizacion", "--ubicacion", "taller")) == antes["valorizacion"]
    assert viejo.ok("reporte", "valorizacion", "--ubicacion", "deposito") == ["TOTAL;0.00"]


def comparar_foto(viejo, foto):
    assert lineas(viejo("listar")) == foto["listar"]
    for c in CODIGOS:
        assert lineas(viejo("stock", c)) == foto["stock"][c]
    for n in ORDENES:
        assert lineas(viejo("ot", "ver", n)) == foto["ordenes"][n]
    assert lineas(viejo("reporte", "valorizacion")) == foto["valorizacion"]
    assert sin_fechas(viejo.ok("historial")) == sin_fechas(foto["historial"]["lineas"])


def test_actualizacion_deshacer_lo_anterior(viejo, oraculo):
    # Lo último que se hizo con el programa viejo fue una entrada y, antes, una reserva.
    for paso in oraculo["deshacer"]:
        assert viejo.ok("deshacer") == paso["salida"]
        comparar_foto(viejo, paso["foto"])
    # Todo sigue en el taller.
    assert sin_fechas(viejo.ok("historial", "--ubicacion", "taller")) == sin_fechas(viejo.ok("historial"))
    assert viejo.en("LAM-H4", "taller") == (0, 0, 0)


def test_actualizacion_numeracion_sigue(viejo, oraculo):
    ultimo = int(oraculo["antes"]["historial"]["lineas"][-1].split(";")[0])
    assert viejo.ok("entrada", "PAS-01", "1", "--ubicacion", "deposito", "--nota", "primera") == ["PAS-01;1"]
    assert viejo.historial()[-1] == (str(ultimo + 1), "entrada", "PAS-01", "1", "1", "primera")
    assert viejo.historial("--ubicacion", "deposito") == [(str(ultimo + 1), "entrada", "PAS-01", "1", "1", "primera")]


def test_actualizacion_mover_sobre_datos_viejos(viejo, oraculo):
    ultimo = int(oraculo["antes"]["historial"]["lineas"][-1].split(";")[0])
    assert viejo.ok("mover", "lam-h4", "4", "--desde", "taller", "--hacia", "deposito") == ["LAM-H4;2;4"]
    assert viejo.historial()[-2:] == [
        (str(ultimo + 1), "movimiento", "LAM-H4", "-4", "2", "hacia deposito"),
        (str(ultimo + 2), "movimiento", "LAM-H4", "4", "4", "desde taller"),
    ]
    assert viejo.en("LAM-H4", "deposito") == (4, 0, 4)
    assert viejo.ok("mover", "LAM-H4", "1", "--desde", "deposito", "--hacia", "taller") == ["LAM-H4;3;3"]
    assert viejo.stock("LAM-H4")["stock"] == 6


def test_actualizacion_cerrar_orden_abierta(viejo, oraculo):
    assert viejo.ok("ot", "cerrar", "1002") == ["ACE-5W30;1", "FIL-020;3"]
    assert viejo.ok("listar") == [
        "ACE-5W30;Aceite 5W30 bidón 4L;9", "BUJ-01;Bujía NGK;4", "FIL-020;Filtro de aceite Gol;5",
        "LAM-H4;Lámpara H4;6", "PAS-01;Pastillas de freno;4"]
    ultimas = viejo.historial("--ubicacion", "taller")[-2:]
    assert [f[1:] for f in ultimas] == [
        ("consumo", "ACE-5W30", "-1", "9", "OT 1002"), ("consumo", "FIL-020", "-3", "5", "OT 1002")]


def test_actualizacion_deshacer_despues_de_lo_nuevo(viejo, oraculo):
    viejo.ok("mover", "PAS-01", "3", "--desde", "taller", "--hacia", "deposito")
    viejo.ok("entrada", "BUJ-01", "2", "--ubicacion", "deposito")
    assert viejo.ok("deshacer") == ["deshecho;entrada"]
    assert viejo.en("BUJ-01", "deposito") == (0, 0, 0)
    assert viejo.ok("deshacer") == ["deshecho;mover"]
    assert viejo.en("PAS-01", "taller") == (4, 0, 4)
    # Ahora se deshace lo último del programa viejo, igual que lo hacía él.
    paso = oraculo["deshacer"][0]
    assert viejo.ok("deshacer") == paso["salida"]
    assert lineas(viejo("listar")) == paso["foto"]["listar"]
    for c in CODIGOS:
        assert lineas(viejo("stock", c)) == paso["foto"]["stock"][c]


def test_actualizacion_se_puede_correr_varias_veces(viejo, oraculo):
    antes = oraculo["antes"]
    for _ in range(3):
        assert lineas(viejo("listar")) == antes["listar"]
    assert viejo.ok("entrada", "LAM-H4", "2", "--ubicacion", "deposito") == ["LAM-H4;2"]
    for _ in range(2):
        assert viejo.en("LAM-H4", "taller") == (6, 0, 6)
        assert viejo.en("LAM-H4", "deposito") == (2, 0, 2)
        assert viejo.stock("LAM-H4")["stock"] == 8
    assert sin_fechas(viejo.ok("historial"))[:-1] == sin_fechas(antes["historial"]["lineas"])


def test_actualizacion_error_no_cambia_nada(viejo, oraculo):
    antes = oraculo["antes"]
    # PAS-01 tiene 4 en el taller: no alcanza para mover 5.
    viejo.falla(3, "mover", "PAS-01", "5", "--desde", "taller", "--hacia", "deposito")
    assert lineas(viejo("listar")) == antes["listar"]
    assert lineas(viejo("historial")) == antes["historial"]
    assert viejo.ok("mover", "PAS-01", "4", "--desde", "taller", "--hacia", "deposito") == ["PAS-01;0;4"]
