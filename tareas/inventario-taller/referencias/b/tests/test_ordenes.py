"""R17 a R20: órdenes de trabajo."""


def preparar(taller):
    taller.ok("agregar", "BUJ-1", "Bujía NGK", "8")
    taller.ok("agregar", "FIL-020", "Filtro", "5")
    assert taller.ok("ot", "abrir", "1543", "--detalle", "Gol rojo") == ["ot;1543;abierta"]


def test_r17_abrir_y_ver(taller):
    preparar(taller)
    assert taller.ok("ot", "ver", "1543") == ["ot;1543;abierta"]
    assert taller.json("ot", "ver", "1543") == {
        "numero": "1543", "estado": "abierta", "detalle": "Gol rojo", "repuestos": []}
    taller.ok("ot", "abrir", "0007")
    assert taller.json("ot", "ver", "0007")["detalle"] == ""
    assert taller.json("ot", "ver", "0007")["numero"] == "0007"
    taller.falla(3, "ot", "abrir", "1543")
    taller.falla(2, "ot", "abrir", "15a")
    taller.falla(2, "ot", "abrir", "-15")
    taller.falla(2, "ot", "ver", "99")
    taller.falla(2, "ot", "ver", "x")
    taller.falla(2, "ot", "ver", "1543", "--formato", "csv")


def test_r18_reservar(taller):
    preparar(taller)
    assert taller.ok("ot", "reservar", "1543", "buj-1", "3") == ["1543;BUJ-1;3"]
    assert taller.ok("ot", "reservar", "1543", "BUJ-1", "1") == ["1543;BUJ-1;4"]
    assert taller.ok("stock", "BUJ-1") == ["BUJ-1;Bujía NGK;8;4;4;0;0.00"]
    taller.ok("ot", "abrir", "2")
    taller.falla(3, "ot", "reservar", "2", "BUJ-1", "5")
    assert taller.ok("ot", "reservar", "2", "BUJ-1", "4") == ["2;BUJ-1;4"]
    taller.falla(2, "ot", "reservar", "3", "BUJ-1", "1")
    taller.falla(2, "ot", "reservar", "2", "NADA", "1")
    taller.falla(2, "ot", "reservar", "2", "FIL-020", "0")
    assert taller.ok("ot", "ver", "1543") == ["ot;1543;abierta", "BUJ-1;4;0"]
    # reservar no toca el historial
    assert len(taller.ok("historial")) == 2


def test_r19_cerrar_con_y_sin_usado(taller):
    preparar(taller)
    taller.ok("ot", "reservar", "1543", "BUJ-1", "4")
    taller.ok("ot", "reservar", "1543", "FIL-020", "1")
    taller.falla(2, "ot", "cerrar", "1543", "--usado", "BUJ-1=5")
    taller.falla(2, "ot", "cerrar", "1543", "--usado", "ACE=1")
    taller.falla(2, "ot", "cerrar", "1543", "--usado", "BUJ-1")
    taller.falla(2, "ot", "cerrar", "1543", "--usado", "BUJ-1=-1")
    taller.falla(2, "ot", "cerrar", "1543", "--usado", "BUJ-1=1", "--usado", "buj-1=2")
    taller.falla(2, "ot", "cerrar", "99")
    assert taller.ok("ot", "cerrar", "1543", "--usado", "buj-1=3") == ["BUJ-1;3", "FIL-020;1"]
    assert taller.ok("ot", "ver", "1543") == ["ot;1543;cerrada", "BUJ-1;0;3", "FIL-020;0;1"]
    assert taller.ok("stock", "BUJ-1") == ["BUJ-1;Bujía NGK;5;0;5;0;0.00"]
    assert taller.historial()[2:] == ["3;consumo;BUJ-1;-3;5;OT 1543", "4;consumo;FIL-020;-1;4;OT 1543"]
    taller.falla(3, "ot", "cerrar", "1543")
    taller.falla(3, "ot", "reservar", "1543", "BUJ-1", "1")
    taller.falla(3, "ot", "cancelar", "1543")


def test_r19_usado_cero_y_orden_sin_reservas(taller):
    preparar(taller)
    taller.ok("ot", "reservar", "1543", "BUJ-1", "2")
    assert taller.ok("ot", "cerrar", "1543", "--usado", "BUJ-1=0") == ["BUJ-1;0"]
    assert taller.ok("stock", "BUJ-1") == ["BUJ-1;Bujía NGK;8;0;8;0;0.00"]
    assert len(taller.ok("historial")) == 2
    taller.ok("ot", "abrir", "5")
    assert taller.ok("ot", "cerrar", "5") == []
    assert taller.ok("ot", "ver", "5") == ["ot;5;cerrada"]


def test_r20_cancelar(taller):
    preparar(taller)
    taller.ok("ot", "reservar", "1543", "BUJ-1", "8")
    taller.falla(3, "salida", "BUJ-1", "1")
    assert taller.ok("ot", "cancelar", "1543") == ["ot;1543;cancelada"]
    assert taller.json("ot", "ver", "1543")["repuestos"] == [
        {"codigo": "BUJ-1", "reservado": 0, "consumido": 0}]
    assert taller.ok("salida", "BUJ-1", "8") == ["BUJ-1;0"]
    taller.falla(3, "ot", "cancelar", "1543")
    taller.falla(2, "ot", "cancelar", "4")
