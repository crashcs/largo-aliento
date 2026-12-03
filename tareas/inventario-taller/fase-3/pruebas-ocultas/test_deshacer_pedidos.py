"""G7: deshacer las operaciones de pedidos.

Encargo de la fase 3: "Todo esto se deshace como lo demás: `deshecho;pedido
abrir`, `deshecho;pedido agregar`, `deshecho;pedido recibir` y `deshecho;pedido
cancelar`. Si deshago una recepción, sale del stock lo que había entrado y el
pedido vuelve a quedar abierto, como antes de recibirlo." El historial del
deshacer sigue las reglas de siempre (líneas `deshacer` con `deshace N`, en orden
inverso). Ninguna prueba mira el costo (G6).
"""


def con_pedido(t):
    t.repuesto("FIL-020", "Filtro de aceite Gol", "3")
    t.repuesto("ACE-5W30", "Aceite 5W30", "10")
    t.abrir()
    t.pedir("2001", "FIL-020", "10", "1234,50")
    t.pedir("2001", "ACE-5W30", "4", "8500")


def test_deshacer_abrir(t):
    t.abrir()
    assert t.ok("deshacer") == ["deshecho;pedido abrir"]
    t.falla(2, "pedido", "ver", "2001")
    t.abrir()


def test_deshacer_agregar(t):
    con_pedido(t)
    t.pedir("2001", "FIL-020", "5", "1100")
    assert t.ok("deshacer") == ["deshecho;pedido agregar"]
    assert t.ok("pedido", "ver", "2001")[1:] == ["ACE-5W30;4;0;8500.00", "FIL-020;10;0;1234.50"]
    assert t.ok("deshacer") == ["deshecho;pedido agregar"]
    assert t.ok("pedido", "ver", "2001")[1:] == ["FIL-020;10;0;1234.50"]


def test_deshacer_recibir(t):
    con_pedido(t)
    t.ok("pedido", "recibir", "2001", "--ubicacion", "deposito", "--llego", "FIL-020=6")
    assert t.ok("deshacer") == ["deshecho;pedido recibir"]
    assert t.ok("pedido", "ver", "2001") == [
        "pedido;2001;abierto;Repuestos Sur", "ACE-5W30;4;0;8500.00", "FIL-020;10;0;1234.50"]
    assert t.en("FIL-020", "deposito") == (0, 0, 0)
    assert t.en("ACE-5W30", "deposito") == (0, 0, 0)
    assert t.ok("listar") == ["ACE-5W30;Aceite 5W30;10", "FIL-020;Filtro de aceite Gol;3"]
    assert t.ok("reporte", "pendientes") == ["ACE-5W30;Aceite 5W30;4", "FIL-020;Filtro de aceite Gol;10"]


def test_deshacer_recibir_en_el_historial(t):
    con_pedido(t)
    t.ok("pedido", "recibir", "2001")
    t.ok("deshacer")
    assert t.historial()[2:] == [
        ("3", "entrada", "ACE-5W30", "4", "14", "pedido 2001"),
        ("4", "entrada", "FIL-020", "10", "13", "pedido 2001"),
        ("5", "deshacer", "FIL-020", "-10", "3", "deshace 4"),
        ("6", "deshacer", "ACE-5W30", "-4", "10", "deshace 3"),
    ]


def test_recibir_otra_vez_despues_de_deshacer(t):
    con_pedido(t)
    t.ok("pedido", "recibir", "2001")
    t.ok("deshacer")
    assert t.ok("pedido", "recibir", "2001", "--llego", "ACE-5W30=1") == ["ACE-5W30;1", "FIL-020;10"]
    assert t.stock("ACE-5W30")["stock"] == 11


def test_deshacer_cancelar(t):
    con_pedido(t)
    t.ok("pedido", "cancelar", "2001")
    assert t.ok("deshacer") == ["deshecho;pedido cancelar"]
    assert t.ok("pedido", "ver", "2001")[0] == "pedido;2001;abierto;Repuestos Sur"
    assert t.pedir("2001", "FIL-020", "1", "1234,50") == "2001;FIL-020;11;1234.50"


def test_deshacer_varias_operaciones_de_pedidos_y_de_antes(t):
    con_pedido(t)
    t.ok("pedido", "recibir", "2001")
    t.ok("mover", "FIL-020", "5", "--desde", "taller", "--hacia", "deposito")
    t.abrir("2002")
    assert t.ok("deshacer") == ["deshecho;pedido abrir"]
    assert t.ok("deshacer") == ["deshecho;mover"]
    assert t.ok("deshacer") == ["deshecho;pedido recibir"]
    assert t.ok("deshacer") == ["deshecho;pedido agregar"]
    assert t.ok("pedido", "ver", "2001")[1:] == ["FIL-020;10;0;1234.50"]
    assert t.ok("listar") == ["ACE-5W30;Aceite 5W30;10", "FIL-020;Filtro de aceite Gol;3"]
    t.falla(2, "pedido", "ver", "2002")
