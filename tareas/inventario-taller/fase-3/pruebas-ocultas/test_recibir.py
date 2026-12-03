"""G3: recibir un pedido.

Encargo de la fase 3: lo que llega entra al stock de la ubicación que se diga (si
no, al taller); sin `--llego` llegó todo lo pedido; `--llego CODIGO=CANTIDAD` dice
cuánto llegó de ese renglón (de 0 a lo pedido); el pedido queda `recibido`;
imprime `CODIGO;cantidad_recibida` por renglón, también los de 0, ordenadas por
código; en el historial una `entrada` por renglón que trajo algo, en orden de
código, en esa ubicación, con la referencia `pedido NUMERO`; un pedido sin
renglones no se recibe (3); errores 2 y 3 como dice el encargo.

Ninguna prueba de este archivo mira el costo de los repuestos: eso es G6.
"""


def con_pedido(t, numero="2001"):
    """FIL-020 con 3 en el taller, ACE-5W30 con 10; pedido abierto con 10 FIL-020 y 4 ACE-5W30."""
    t.repuesto("FIL-020", "Filtro de aceite Gol", "3")
    t.repuesto("ACE-5W30", "Aceite 5W30", "10")
    t.abrir(numero)
    t.pedir(numero, "FIL-020", "10", "1234,50")
    t.pedir(numero, "ACE-5W30", "4", "8500")


def test_recibir_todo_al_taller(t):
    con_pedido(t)
    assert t.ok("pedido", "recibir", "2001") == ["ACE-5W30;4", "FIL-020;10"]
    assert t.ok("listar") == ["ACE-5W30;Aceite 5W30;14", "FIL-020;Filtro de aceite Gol;13"]
    assert t.en("FIL-020", "taller") == (13, 0, 13)
    assert t.en("FIL-020", "deposito") == (0, 0, 0)


def test_recibir_deja_el_pedido_recibido_con_lo_que_llego(t):
    con_pedido(t)
    t.ok("pedido", "recibir", "2001")
    assert t.ok("pedido", "ver", "2001") == [
        "pedido;2001;recibido;Repuestos Sur", "ACE-5W30;4;4;8500.00", "FIL-020;10;10;1234.50"]
    assert t.json("pedido", "ver", "2001")["renglones"] == [
        {"codigo": "ACE-5W30", "pedido": 4, "recibido": 4, "precio": "8500.00"},
        {"codigo": "FIL-020", "pedido": 10, "recibido": 10, "precio": "1234.50"},
    ]


def test_recibir_en_el_historial(t):
    con_pedido(t)
    t.ok("pedido", "recibir", "2001")
    assert t.historial()[-2:] == [
        ("3", "entrada", "ACE-5W30", "4", "14", "pedido 2001"),
        ("4", "entrada", "FIL-020", "10", "13", "pedido 2001"),
    ]


def test_recibir_en_el_deposito(t):
    con_pedido(t)
    assert t.ok("pedido", "recibir", "2001", "--ubicacion", "deposito") == ["ACE-5W30;4", "FIL-020;10"]
    assert t.en("FIL-020", "deposito") == (10, 0, 10)
    assert t.en("FIL-020", "taller") == (3, 0, 3)
    assert t.en("ACE-5W30", "deposito") == (4, 0, 4)
    assert t.stock("FIL-020")["stock"] == 13
    assert t.historial("--ubicacion", "deposito") == [
        ("3", "entrada", "ACE-5W30", "4", "4", "pedido 2001"),
        ("4", "entrada", "FIL-020", "10", "10", "pedido 2001"),
    ]


def test_recibir_con_ubicacion_taller_explicita(t):
    con_pedido(t)
    assert t.ok("pedido", "recibir", "2001", "--ubicacion", "taller") == ["ACE-5W30;4", "FIL-020;10"]
    assert t.en("ACE-5W30", "taller") == (14, 0, 14)
    assert t.historial("--ubicacion", "deposito") == []


def test_recibir_parcial_con_llego(t):
    con_pedido(t)
    assert t.ok("pedido", "recibir", "2001", "--llego", "FIL-020=6", "--llego", "ACE-5W30=0") == [
        "ACE-5W30;0", "FIL-020;6"]
    assert t.ok("pedido", "ver", "2001") == [
        "pedido;2001;recibido;Repuestos Sur", "ACE-5W30;4;0;8500.00", "FIL-020;10;6;1234.50"]
    assert t.stock("FIL-020")["stock"] == 9
    assert t.stock("ACE-5W30")["stock"] == 10
    assert t.historial()[2:] == [("3", "entrada", "FIL-020", "6", "9", "pedido 2001")]


def test_llego_de_un_solo_renglon_y_el_resto_completo(t):
    con_pedido(t)
    assert t.ok("pedido", "recibir", "2001", "--llego", "FIL-020=7") == ["ACE-5W30;4", "FIL-020;7"]
    assert t.stock("ACE-5W30")["stock"] == 14
    assert t.stock("FIL-020")["stock"] == 10


def test_llego_con_codigos_en_minuscula(t):
    con_pedido(t)
    assert t.ok("pedido", "recibir", "2001", "--llego", " fil-020 =2", "--llego", "ace-5w30=1") == [
        "ACE-5W30;1", "FIL-020;2"]
    assert t.stock("FIL-020")["stock"] == 5


def test_recibir_no_toca_las_reservas(t):
    con_pedido(t)
    t.ok("ot", "abrir", "1")
    t.ok("ot", "reservar", "1", "FIL-020", "2")
    t.ok("pedido", "recibir", "2001", "--llego", "FIL-020=5")
    assert t.en("FIL-020", "taller") == (8, 2, 6)
    assert t.ok("ot", "ver", "1") == ["ot;1;abierta", "FIL-020;2;0"]


def test_recibir_un_pedido_que_no_esta_abierto_sale_con_3(t):
    con_pedido(t)
    t.ok("pedido", "recibir", "2001", "--llego", "FIL-020=1")
    t.falla(3, "pedido", "recibir", "2001")
    t.abrir("2002")
    t.pedir("2002", "FIL-020", "1", "100")
    t.ok("pedido", "cancelar", "2002")
    t.falla(3, "pedido", "recibir", "2002")
    assert t.stock("FIL-020")["stock"] == 4
    assert t.stock("ACE-5W30")["stock"] == 14


def test_recibir_sin_renglones_sale_con_3(t):
    con_pedido(t)
    t.abrir("2002")
    t.falla(3, "pedido", "recibir", "2002")
    assert t.ok("pedido", "ver", "2002") == ["pedido;2002;abierto;Repuestos Sur"]


def test_recibir_con_datos_invalidos_sale_con_2(t):
    con_pedido(t)
    antes = (t.ok("listar"), t.ok("historial"), t.ok("pedido", "ver", "2001"))
    for llego in ("FIL-020", "FIL-020=", "FIL-020=x", "FIL-020=-1", "FIL-020=1.5", "=3",
                  "FIL-020=11", "PAS-01=1", "NO-EXISTE=1"):
        t.falla(2, "pedido", "recibir", "2001", "--llego", llego)
    t.falla(2, "pedido", "recibir", "2001", "--llego", "FIL-020=1", "--llego", "fil-020=2")
    t.falla(2, "pedido", "recibir", "2001", "--ubicacion", "galpon")
    t.falla(2, "pedido", "recibir", "2009")
    t.falla(2, "pedido", "recibir", "20x1")
    assert (t.ok("listar"), t.ok("historial"), t.ok("pedido", "ver", "2001")) == antes
    assert t.ok("pedido", "recibir", "2001") == ["ACE-5W30;4", "FIL-020;10"]


def test_recibir_un_repuesto_que_existe_pero_no_esta_en_el_pedido_sale_con_2(t):
    con_pedido(t)
    t.repuesto("PAS-01", "Pastillas", "1")
    t.falla(2, "pedido", "recibir", "2001", "--llego", "PAS-01=1")
    assert t.ok("pedido", "recibir", "2001", "--llego", "FIL-020=10") == ["ACE-5W30;4", "FIL-020;10"]
