"""G5: reporte pendientes.

Encargo de la fase 3: "lo que está pedido y todavía no llegó: los renglones de
los pedidos abiertos, sumados por repuesto", una línea
`codigo;descripcion;pendiente` ordenada por código, nada si no hay nada, y JSON
`{"repuestos": [...]}`. Un pedido recibido ya no espera nada ("lo que no llegó
ya no lo esperamos") y uno cancelado tampoco.
"""


def tres_repuestos(t):
    t.repuesto("PAS-01", "Pastillas de freno", "1")
    t.repuesto("FIL-020", "Filtro de aceite Gol", "3")
    t.repuesto("ACE-5W30", "Aceite 5W30", "10")


def test_pendientes_suma_los_pedidos_abiertos(t):
    tres_repuestos(t)
    t.abrir("2001")
    t.pedir("2001", "FIL-020", "10", "1000")
    t.pedir("2001", "ACE-5W30", "4", "8500")
    t.abrir("2002", "Lubricentro Oeste")
    t.pedir("2002", "FIL-020", "5", "990")
    assert t.ok("reporte", "pendientes") == ["ACE-5W30;Aceite 5W30;4", "FIL-020;Filtro de aceite Gol;15"]


def test_pendientes_json(t):
    tres_repuestos(t)
    t.abrir("2001")
    t.pedir("2001", "PAS-01", "2", "15000")
    t.pedir("2001", "FIL-020", "10", "1000")
    assert t.json("reporte", "pendientes") == {"repuestos": [
        {"codigo": "FIL-020", "descripcion": "Filtro de aceite Gol", "pendiente": 10},
        {"codigo": "PAS-01", "descripcion": "Pastillas de freno", "pendiente": 2},
    ]}


def test_pendientes_vacio(t):
    tres_repuestos(t)
    t.abrir("2001")
    assert t.ok("reporte", "pendientes") == []
    assert t.json("reporte", "pendientes") == {"repuestos": []}


def test_pendientes_sin_los_cancelados(t):
    tres_repuestos(t)
    t.abrir("2001")
    t.pedir("2001", "FIL-020", "10", "1000")
    t.abrir("2002")
    t.pedir("2002", "ACE-5W30", "4", "8500")
    t.ok("pedido", "cancelar", "2001")
    assert t.ok("reporte", "pendientes") == ["ACE-5W30;Aceite 5W30;4"]


def test_pendientes_sin_lo_recibido_ni_lo_que_no_llego(t):
    tres_repuestos(t)
    t.abrir("2001")
    t.pedir("2001", "FIL-020", "10", "1000")
    t.pedir("2001", "ACE-5W30", "4", "8500")
    t.abrir("2002")
    t.pedir("2002", "ACE-5W30", "3", "8400")
    t.ok("pedido", "recibir", "2001", "--llego", "FIL-020=6", "--llego", "ACE-5W30=0")
    assert t.ok("reporte", "pendientes") == ["ACE-5W30;Aceite 5W30;3"]
    assert t.json("reporte", "pendientes") == {"repuestos": [
        {"codigo": "ACE-5W30", "descripcion": "Aceite 5W30", "pendiente": 3}]}


def test_bajo_stock_no_cuenta_lo_pendiente(t):
    tres_repuestos(t)
    t.ok("minimo", "FIL-020", "5")
    t.abrir("2001")
    t.pedir("2001", "FIL-020", "10", "1000")
    assert t.ok("reporte", "pendientes") == ["FIL-020;Filtro de aceite Gol;10"]
    assert t.ok("reporte", "bajo-stock") == ["FIL-020;Filtro de aceite Gol;3;5;2"]
