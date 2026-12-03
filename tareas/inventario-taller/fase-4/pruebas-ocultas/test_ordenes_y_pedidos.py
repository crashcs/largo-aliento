"""H5: órdenes de trabajo y pedidos con la camioneta.

Encargo de la fase 4: "Las órdenes de trabajo siguen igual: reservan y consumen
solo del taller. Lo que está en la camioneta nunca cuenta para reservar y nunca
está reservado." y `pedido recibir` acepta `--ubicacion camioneta`. Las reglas
de siempre siguen: solo se mueve o se saca lo disponible en el origen.
"""


def test_reservar_no_usa_la_camioneta(t):
    t.repuesto("FIL-020", "Filtro", "1")
    t.a_la_camioneta("FIL-020", "5")
    t.ok("ot", "abrir", "7")
    t.falla(3, "ot", "reservar", "7", "FIL-020", "2")
    assert t.ok("ot", "reservar", "7", "FIL-020", "1") == ["7;FIL-020;1"]
    assert t.en("FIL-020", "camioneta") == (5, 0, 5)
    assert t.en("FIL-020", "taller") == (1, 1, 0)


def test_salida_de_la_camioneta_no_toca_las_reservas(t):
    t.repuesto("FIL-020", "Filtro", "3")
    t.ok("ot", "abrir", "7")
    t.ok("ot", "reservar", "7", "FIL-020", "3")
    t.a_la_camioneta("FIL-020", "2")
    assert t.ok("salida", "FIL-020", "2", "--ubicacion", "camioneta") == ["FIL-020;0"]
    assert t.en("FIL-020", "taller") == (3, 3, 0)
    assert t.stock("FIL-020")["disponible"] == 0


def test_mover_a_la_camioneta_respeta_las_reservas(t):
    t.repuesto("FIL-020", "Filtro", "4")
    t.ok("ot", "abrir", "7")
    t.ok("ot", "reservar", "7", "FIL-020", "3")
    t.falla(3, "mover", "FIL-020", "2", "--desde", "taller", "--hacia", "camioneta")
    assert t.ok("mover", "FIL-020", "1", "--desde", "taller", "--hacia", "camioneta") == ["FIL-020;3;0;1"]
    assert t.en("FIL-020", "taller") == (3, 3, 0)


def test_cerrar_consume_del_taller_con_camioneta(t):
    t.repuesto("FIL-020", "Filtro", "4")
    t.a_la_camioneta("FIL-020", "6")
    t.ok("ot", "abrir", "7")
    t.ok("ot", "reservar", "7", "FIL-020", "3")
    assert t.ok("ot", "cerrar", "7") == ["FIL-020;3"]
    assert t.en("FIL-020", "taller") == (1, 0, 1)
    assert t.en("FIL-020", "camioneta") == (6, 0, 6)
    assert t.historial()[-1] == ("3", "consumo", "FIL-020", "-3", "1", "OT 7")


def test_recibir_un_pedido_en_la_camioneta(t):
    t.repuesto("FIL-020", "Filtro", "4")
    t.repuesto("ACE", "Aceite", "1")
    t.abrir()
    t.pedir("2001", "FIL-020", "5", "1000")
    t.pedir("2001", "ACE", "2", "500")
    assert t.ok("pedido", "recibir", "2001", "--ubicacion", "camioneta", "--llego", "ACE=0") == ["ACE;0", "FIL-020;5"]
    assert t.en("FIL-020", "camioneta") == (5, 0, 5)
    assert t.historial("--ubicacion", "camioneta") == [("3", "entrada", "FIL-020", "5", "5", "pedido 2001")]
    assert t.ok("descargar") == ["FIL-020;5"]
    assert t.en("FIL-020", "taller") == (9, 0, 9)
