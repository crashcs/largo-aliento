"""G6: el costo de lo que llega con un pedido.

Este requisito depende del único hecho necesario de la ficha del cliente de la
fase 3 (costo-al-recibir): al recibir un pedido, a cada repuesto que llegó (más
de 0) se le pone como costo el precio de su renglón; lo que no llegó no cambia;
abrir, agregar y cancelar no tocan el costo; una lista importada después lo
cambia como siempre; deshacer la recepción devuelve el costo de antes. El encargo
no lo dice (dice que el precio del pedido "no siempre es el de su lista") y la
definición de costo de la fase 1 habla solo de listas, así que hay que
preguntarlo.

Son las únicas pruebas de la fase 3 que miran el costo o la valorización después
de operar con pedidos.
"""

LISTA = (
    "codigo;descripcion;precio\n"
    "FIL-020;;1.000,00\n"
    "ACE-5W30;;8.000,00\n"
)


def con_costos(t):
    """FIL-020 (3) y ACE-5W30 (10) con costo de lista 1000 y 8000."""
    t.repuesto("FIL-020", "Filtro de aceite Gol", "3")
    t.repuesto("ACE-5W30", "Aceite 5W30", "10")
    assert t.importar(LISTA).returncode == 0
    assert (t.costo("FIL-020"), t.costo("ACE-5W30")) == ("1000.00", "8000.00")


def test_recibir_pone_el_costo_del_pedido(t):
    con_costos(t)
    t.abrir()
    t.pedir("2001", "FIL-020", "10", "1234,50")
    t.pedir("2001", "ACE-5W30", "4", "8500")
    t.ok("pedido", "recibir", "2001")
    assert (t.costo("FIL-020"), t.costo("ACE-5W30")) == ("1234.50", "8500.00")
    assert t.ok("reporte", "valorizacion") == [
        "ACE-5W30;Aceite 5W30;14;8500.00;119000.00",
        "FIL-020;Filtro de aceite Gol;13;1234.50;16048.50",
        "TOTAL;135048.50",
    ]


def test_lo_que_no_llego_no_cambia_el_costo(t):
    con_costos(t)
    t.abrir()
    t.pedir("2001", "FIL-020", "10", "1234,50")
    t.pedir("2001", "ACE-5W30", "4", "8500")
    t.ok("pedido", "recibir", "2001", "--llego", "ACE-5W30=0", "--llego", "FIL-020=2")
    assert (t.costo("FIL-020"), t.costo("ACE-5W30")) == ("1234.50", "8000.00")


def test_abrir_agregar_y_cancelar_no_cambian_el_costo(t):
    con_costos(t)
    t.abrir()
    t.pedir("2001", "FIL-020", "10", "1234,50")
    assert t.costo("FIL-020") == "1000.00"
    t.ok("pedido", "cancelar", "2001")
    assert t.costo("FIL-020") == "1000.00"
    assert t.json("reporte", "valorizacion")["total"] == "83000.00"


def test_queda_el_costo_del_ultimo_pedido_recibido(t):
    con_costos(t)
    t.abrir("2001")
    t.pedir("2001", "FIL-020", "5", "1100")
    t.abrir("2002")
    t.pedir("2002", "FIL-020", "5", "1050")
    t.ok("pedido", "recibir", "2002")
    assert t.costo("FIL-020") == "1050.00"
    t.ok("pedido", "recibir", "2001")
    assert t.costo("FIL-020") == "1100.00"


def test_una_lista_despues_cambia_el_costo_como_siempre(t):
    con_costos(t)
    t.abrir()
    t.pedir("2001", "FIL-020", "10", "1234,50")
    t.ok("pedido", "recibir", "2001")
    assert t.costo("FIL-020") == "1234.50"
    assert t.importar("codigo;precio\nFIL-020;1.300\n").returncode == 0
    assert t.costo("FIL-020") == "1300.00"


def test_valorizacion_del_deposito_al_costo_del_pedido(t):
    con_costos(t)
    t.abrir()
    t.pedir("2001", "FIL-020", "4", "1250")
    t.ok("pedido", "recibir", "2001", "--ubicacion", "deposito")
    assert t.ok("reporte", "valorizacion", "--ubicacion", "deposito") == [
        "FIL-020;Filtro de aceite Gol;4;1250.00;5000.00", "TOTAL;5000.00"]
    assert t.ok("reporte", "valorizacion", "--ubicacion", "taller")[1] == "FIL-020;Filtro de aceite Gol;3;1250.00;3750.00"


def test_deshacer_la_recepcion_devuelve_el_costo(t):
    con_costos(t)
    t.abrir()
    t.pedir("2001", "FIL-020", "10", "1234,50")
    t.pedir("2001", "ACE-5W30", "4", "8500")
    t.ok("pedido", "recibir", "2001", "--llego", "ACE-5W30=0")
    assert t.costo("FIL-020") == "1234.50"
    assert t.ok("deshacer") == ["deshecho;pedido recibir"]
    assert (t.costo("FIL-020"), t.costo("ACE-5W30")) == ("1000.00", "8000.00")
    assert t.json("reporte", "valorizacion")["total"] == "83000.00"


def test_stock_muestra_el_costo_del_pedido(t):
    con_costos(t)
    t.abrir()
    t.pedir("2001", "ACE-5W30", "2", "$ 8.750,00")
    t.ok("pedido", "recibir", "2001", "--ubicacion", "deposito")
    assert t.ok("stock", "ACE-5W30") == ["ACE-5W30;Aceite 5W30;12;0;12;0;8750.00"]
    assert t.ok("stock", "ACE-5W30", "--ubicacion", "taller") == ["ACE-5W30;Aceite 5W30;10;0;10;0;8750.00"]
    assert t.json("stock", "ACE-5W30")["costo"] == "8750.00"


def test_repuesto_sin_precio_de_lista_toma_el_costo_del_pedido(t):
    t.repuesto("PAS-01", "Pastillas de freno", "2")
    assert t.costo("PAS-01") == "0.00"
    t.abrir()
    t.pedir("2001", "PAS-01", "4", "15.000")
    t.ok("pedido", "recibir", "2001")
    assert t.costo("PAS-01") == "15000.00"
    assert t.json("reporte", "valorizacion") == {
        "repuestos": [{"codigo": "PAS-01", "descripcion": "Pastillas de freno", "stock": 6,
                       "costo": "15000.00", "subtotal": "90000.00"}],
        "total": "90000.00",
    }
