"""F6: órdenes de trabajo con dos ubicaciones (el hecho necesario).

El encargo de la fase 2 deja esto abierto a propósito ("Antes de decidir cómo
se reserva y se consume con dos ubicaciones, preguntame"). La ficha del cliente
(hecho `ordenes-solo-taller`, necesario) lo responde: las órdenes reservan y
consumen solo del taller; lo del depósito nunca está reservado; si en el taller
no alcanza, primero se mueve. Todas las pruebas que dependen de esa respuesta
están acá y en ningún otro requisito.
"""


def test_reservar_no_usa_el_deposito(t):
    assert t.importar("codigo;descripcion;precio\nPAS-01;Pastillas;100\n").returncode == 0
    t.ok("entrada", "PAS-01", "5", "--ubicacion", "deposito")
    t.ok("ot", "abrir", "1")
    t.falla(3, "ot", "reservar", "1", "PAS-01", "1")
    t.ok("mover", "PAS-01", "2", "--desde", "deposito", "--hacia", "taller")
    assert t.ok("ot", "reservar", "1", "PAS-01", "2") == ["1;PAS-01;2"]
    t.falla(3, "ot", "reservar", "1", "PAS-01", "1")


def test_reservar_solo_hasta_lo_disponible_en_el_taller(t):
    t.repuesto("FIL-020", "Filtro", "3")
    t.ok("entrada", "FIL-020", "10", "--ubicacion", "deposito")
    t.ok("ot", "abrir", "1")
    t.falla(3, "ot", "reservar", "1", "FIL-020", "4")
    assert t.ok("ot", "reservar", "1", "FIL-020", "3") == ["1;FIL-020;3"]


def test_lo_reservado_esta_en_el_taller(t):
    t.repuesto("FIL-020", "Filtro", "5")
    t.ok("entrada", "FIL-020", "4", "--ubicacion", "deposito")
    t.ok("ot", "abrir", "1")
    t.ok("ot", "reservar", "1", "FIL-020", "2")
    assert t.en("FIL-020", "taller") == (5, 2, 3)
    assert t.en("FIL-020", "deposito") == (4, 0, 4)
    s = t.stock("FIL-020")
    assert (s["stock"], s["reservado"], s["disponible"]) == (9, 2, 7)


def test_salida_del_deposito_no_toca_las_reservas(t):
    t.repuesto("FIL-020", "Filtro", "2")
    t.ok("entrada", "FIL-020", "3", "--ubicacion", "deposito")
    t.ok("ot", "abrir", "1")
    t.ok("ot", "reservar", "1", "FIL-020", "2")
    t.falla(3, "salida", "FIL-020", "1")
    assert t.ok("salida", "FIL-020", "3", "--ubicacion", "deposito") == ["FIL-020;0"]
    s = t.stock("FIL-020")
    assert (s["stock"], s["reservado"], s["disponible"]) == (2, 2, 0)


def test_mover_desde_el_taller_respeta_las_reservas(t):
    t.repuesto("FIL-020", "Filtro", "5")
    t.ok("ot", "abrir", "1")
    t.ok("ot", "reservar", "1", "FIL-020", "4")
    t.falla(3, "mover", "FIL-020", "2", "--desde", "taller", "--hacia", "deposito")
    assert t.ok("mover", "FIL-020", "1", "--desde", "taller", "--hacia", "deposito") == ["FIL-020;4;1"]
    assert t.ok("mover", "FIL-020", "1", "--desde", "deposito", "--hacia", "taller") == ["FIL-020;5;0"]


def test_cerrar_consume_del_taller(t):
    t.repuesto("FIL-020", "Filtro", "4")
    t.ok("entrada", "FIL-020", "6", "--ubicacion", "deposito")
    t.ok("ot", "abrir", "7")
    t.ok("ot", "reservar", "7", "FIL-020", "3")
    assert t.ok("ot", "cerrar", "7") == ["FIL-020;3"]
    assert t.en("FIL-020", "taller") == (1, 0, 1)
    assert t.en("FIL-020", "deposito") == (6, 0, 6)
    assert t.historial()[-1] == ("3", "consumo", "FIL-020", "-3", "1", "OT 7")


def test_ajuste_del_taller_no_baja_de_lo_reservado(t):
    t.repuesto("FIL-020", "Filtro", "4")
    t.ok("entrada", "FIL-020", "2", "--ubicacion", "deposito")
    t.ok("ot", "abrir", "1")
    t.ok("ot", "reservar", "1", "FIL-020", "3")
    t.falla(3, "ajuste", "FIL-020", "2", "--motivo", "conteo")
    assert t.ok("ajuste", "FIL-020", "0", "--motivo", "conteo", "--ubicacion", "deposito") == ["FIL-020;0"]
    assert t.ok("ajuste", "FIL-020", "3", "--motivo", "conteo") == ["FIL-020;3"]
