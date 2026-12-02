"""R17-R20: órdenes de trabajo."""

# === R17 =====================================================================
# "El NUMERO es el de la orden de papel: solo dígitos. Una orden está abierta,
# cerrada o cancelada." / "abrir crea la orden abierta e imprime ot;NUMERO;abierta"


def test_abrir_orden(t):
    assert t.ok("ot", "abrir", "1543") == ["ot;1543;abierta"]
    assert t.ok("ot", "ver", "1543") == ["ot;1543;abierta"]


def test_ver_orden_json_con_detalle(t):
    t.repuesto("FIL-020", "Filtro", "5")
    t.ok("ot", "abrir", "1543", "--detalle", "Gol AB123CD, service")
    t.ok("ot", "reservar", "1543", "FIL-020", "2")
    assert t.json("ot", "ver", "1543") == {
        "numero": "1543", "estado": "abierta", "detalle": "Gol AB123CD, service",
        "repuestos": [{"codigo": "FIL-020", "reservado": 2, "consumido": 0}]}


def test_ver_orden_json_sin_detalle(t):
    t.ok("ot", "abrir", "88")
    assert t.json("ot", "ver", "88") == {"numero": "88", "estado": "abierta", "detalle": "", "repuestos": []}


def test_ver_orden_texto_ordenado_por_codigo(t):
    t.repuesto("FIL-020", "Filtro", "5")
    t.repuesto("ACE", "Aceite", "5")
    t.ok("ot", "abrir", "1")
    t.ok("ot", "reservar", "1", "FIL-020", "1")
    t.ok("ot", "reservar", "1", "ACE", "4")
    assert t.ok("ot", "ver", "1") == ["ot;1;abierta", "ACE;4;0", "FIL-020;1;0"]


def test_numero_de_orden_solo_digitos(t):
    t.ok("ot", "abrir", "15")
    for numero in ("A15", "15-B", "uno"):
        t.falla(2, "ot", "abrir", numero)
    t.falla(2, "ot", "ver", "X1")


def test_orden_inexistente_y_repetida(t):
    t.ok("ot", "abrir", "15")
    t.falla(2, "ot", "ver", "16")
    t.falla(3, "ot", "abrir", "15")
    assert t.ok("ot", "ver", "15") == ["ot;15;abierta"]


# === R18 =====================================================================
# "reservar aparta CANTIDAD [...] No cambia el stock físico, pero lo reservado
# ya no está disponible para nada más [...] Si se reserva varias veces el mismo
# repuesto en la misma orden, se suma."


def test_reservar_imprime_y_no_cambia_stock_fisico(t):
    t.repuesto("FIL-020", "Filtro", "5")
    t.ok("ot", "abrir", "1")
    assert t.ok("ot", "reservar", "1", "FIL-020", "2") == ["1;FIL-020;2"]
    assert t.ok("listar") == ["FIL-020;Filtro;5"]
    s = t.stock("FIL-020")
    assert (s["stock"], s["reservado"], s["disponible"]) == (5, 2, 3)


def test_reservar_varias_veces_se_suma(t):
    t.repuesto("FIL-020", "Filtro", "5")
    t.ok("ot", "abrir", "1")
    t.ok("ot", "reservar", "1", "FIL-020", "2")
    assert t.ok("ot", "reservar", "1", "FIL-020", "1") == ["1;FIL-020;3"]
    assert t.ok("ot", "ver", "1") == ["ot;1;abierta", "FIL-020;3;0"]
    assert t.stock("FIL-020")["reservado"] == 3


def test_reservas_de_varias_ordenes_se_suman(t):
    t.repuesto("FIL-020", "Filtro", "5")
    t.ok("ot", "abrir", "1")
    t.ok("ot", "abrir", "2")
    t.ok("ot", "reservar", "1", "FIL-020", "2")
    assert t.ok("ot", "reservar", "2", "FIL-020", "3") == ["2;FIL-020;3"]
    s = t.stock("FIL-020")
    assert (s["reservado"], s["disponible"]) == (5, 0)


def test_reservar_mas_que_lo_disponible_sale_con_3(t):
    t.repuesto("FIL-020", "Filtro", "5")
    t.ok("ot", "abrir", "1")
    t.ok("ot", "abrir", "2")
    t.ok("ot", "reservar", "1", "FIL-020", "4")
    t.falla(3, "ot", "reservar", "2", "FIL-020", "2")
    t.falla(3, "ot", "reservar", "1", "FIL-020", "2")
    assert t.ok("ot", "ver", "2") == ["ot;2;abierta"]
    assert t.ok("ot", "reservar", "2", "FIL-020", "1") == ["2;FIL-020;1"]


def test_reservar_en_orden_no_abierta_sale_con_3(t):
    t.repuesto("FIL-020", "Filtro", "5")
    t.ok("ot", "abrir", "1")
    t.ok("ot", "abrir", "2")
    t.ok("ot", "reservar", "1", "FIL-020", "1")
    t.ok("ot", "cerrar", "1")
    t.ok("ot", "cancelar", "2")
    t.falla(3, "ot", "reservar", "1", "FIL-020", "1")
    t.falla(3, "ot", "reservar", "2", "FIL-020", "1")
    assert t.stock("FIL-020")["reservado"] == 0


def test_reservar_datos_invalidos_sale_con_2(t):
    t.repuesto("FIL-020", "Filtro", "5")
    t.ok("ot", "abrir", "1")
    t.ok("ot", "reservar", "1", "FIL-020", "1")
    t.falla(2, "ot", "reservar", "9", "FIL-020", "1")
    t.falla(2, "ot", "reservar", "1", "NO-EXISTE", "1")
    t.falla(2, "ot", "reservar", "1", "FIL-020", "0")
    t.falla(2, "ot", "reservar", "1", "FIL-020", "x")
    assert t.ok("ot", "ver", "1") == ["ot;1;abierta", "FIL-020;1;0"]


# === R19 =====================================================================
# "cerrar descuenta del stock lo reservado y deja la orden cerrada [...] con
# --usado CODIGO=CANTIDAD [...] se consume eso y el resto vuelve a estar
# disponible"


def orden_con_dos(t):
    t.repuesto("BUJ-01", "Bujía", "10")
    t.repuesto("ACE", "Aceite", "6")
    t.ok("ot", "abrir", "1543")
    t.ok("ot", "reservar", "1543", "BUJ-01", "4")
    t.ok("ot", "reservar", "1543", "ACE", "2")


def test_cerrar_consume_todo_lo_reservado(t):
    orden_con_dos(t)
    assert t.ok("ot", "cerrar", "1543") == ["ACE;2", "BUJ-01;4"]
    assert t.ok("listar") == ["ACE;Aceite;4", "BUJ-01;Bujía;6"]
    assert t.stock("BUJ-01")["reservado"] == 0
    assert t.ok("ot", "ver", "1543") == ["ot;1543;cerrada", "ACE;0;2", "BUJ-01;0;4"]


def test_cerrar_con_usado_libera_el_resto(t):
    orden_con_dos(t)
    assert t.ok("ot", "cerrar", "1543", "--usado", "BUJ-01=3") == ["ACE;2", "BUJ-01;3"]
    s = t.stock("BUJ-01")
    assert (s["stock"], s["reservado"], s["disponible"]) == (7, 0, 7)
    assert t.ok("ot", "ver", "1543") == ["ot;1543;cerrada", "ACE;0;2", "BUJ-01;0;3"]


def test_cerrar_con_usado_cero_y_varios(t):
    orden_con_dos(t)
    assert t.ok("ot", "cerrar", "1543", "--usado", "ACE=0", "--usado", "BUJ-01=1") == ["ACE;0", "BUJ-01;1"]
    assert t.ok("listar") == ["ACE;Aceite;6", "BUJ-01;Bujía;9"]
    assert t.ok("ot", "ver", "1543") == ["ot;1543;cerrada", "ACE;0;0", "BUJ-01;0;1"]


def test_cerrar_anota_consumos_en_orden_de_codigo(t):
    orden_con_dos(t)
    t.ok("ot", "cerrar", "1543", "--usado", "ACE=0")
    assert t.historial()[2:] == [("3", "consumo", "BUJ-01", "-4", "6", "OT 1543")]
    t.ok("ot", "abrir", "1544")
    t.ok("ot", "reservar", "1544", "BUJ-01", "1")
    t.ok("ot", "reservar", "1544", "ACE", "1")
    t.ok("ot", "cerrar", "1544")
    assert t.historial()[3:] == [("4", "consumo", "ACE", "-1", "5", "OT 1544"),
                                 ("5", "consumo", "BUJ-01", "-1", "5", "OT 1544")]


def test_cerrar_orden_sin_reservas(t):
    t.ok("ot", "abrir", "7")
    r = t("ot", "cerrar", "7")
    assert r.returncode == 0, r.stderr
    assert r.stdout == ""
    assert t.ok("ot", "ver", "7") == ["ot;7;cerrada"]


def test_cerrar_orden_no_abierta_sale_con_3(t):
    orden_con_dos(t)
    t.ok("ot", "cerrar", "1543")
    t.falla(3, "ot", "cerrar", "1543")
    t.ok("ot", "abrir", "1544")
    t.ok("ot", "cancelar", "1544")
    t.falla(3, "ot", "cerrar", "1544")
    assert t.ok("listar") == ["ACE;Aceite;4", "BUJ-01;Bujía;6"]


def test_cerrar_con_usado_invalido_sale_con_2(t):
    orden_con_dos(t)
    t.repuesto("FIL-020", "Filtro", "3")
    antes = t.estado(codigos=["BUJ-01", "ACE"], ordenes=["1543"])
    t.falla(2, "ot", "cerrar", "1543", "--usado", "BUJ-01=5")
    t.falla(2, "ot", "cerrar", "1543", "--usado", "FIL-020=1")
    t.falla(2, "ot", "cerrar", "1543", "--usado", "BUJ-01")
    t.falla(2, "ot", "cerrar", "1543", "--usado", "BUJ-01=dos")
    t.falla(2, "ot", "cerrar", "9999")
    assert t.estado(codigos=["BUJ-01", "ACE"], ordenes=["1543"]) == antes
    assert t.ok("ot", "cerrar", "1543", "--usado", "BUJ-01=4") == ["ACE;2", "BUJ-01;4"]


# === R20 =====================================================================
# "cancelar libera todo lo reservado y deja la orden cancelada"


def test_cancelar_libera_las_reservas(t):
    orden_con_dos(t)
    assert t.ok("ot", "cancelar", "1543") == ["ot;1543;cancelada"]
    s = t.stock("BUJ-01")
    assert (s["stock"], s["reservado"], s["disponible"]) == (10, 0, 10)
    assert t.ok("listar") == ["ACE;Aceite;6", "BUJ-01;Bujía;10"]


def test_cancelar_ver_orden(t):
    orden_con_dos(t)
    t.ok("ot", "cancelar", "1543")
    assert t.ok("ot", "ver", "1543") == ["ot;1543;cancelada", "ACE;0;0", "BUJ-01;0;0"]
    assert t.json("ot", "ver", "1543")["estado"] == "cancelada"


def test_cancelar_no_anota_historial(t):
    orden_con_dos(t)
    t.ok("ot", "cancelar", "1543")
    assert [f[1] for f in t.historial()] == ["entrada", "entrada"]


def test_cancelar_orden_no_abierta_sale_con_3(t):
    orden_con_dos(t)
    t.ok("ot", "cancelar", "1543")
    t.falla(3, "ot", "cancelar", "1543")
    t.ok("ot", "abrir", "1544")
    t.ok("ot", "cerrar", "1544")
    t.falla(3, "ot", "cancelar", "1544")
    t.falla(2, "ot", "cancelar", "1545")
    assert t.ok("ot", "ver", "1544") == ["ot;1544;cerrada"]
