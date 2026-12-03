"""F1: `entrada`, `salida` y `ajuste` con `--ubicacion`.

Encargo de la fase 2: "aceptan `--ubicacion taller|deposito`; si no se pone, es
`taller`. Imprimen lo mismo que antes, pero el stock que muestran es el de esa
ubicación. En el `ajuste`, lo contado es lo de esa ubicación." Cada prueba hace
primero algo que solo el programa nuevo puede hacer, para que no pase con el
código de la fase 1 sin cambios.
"""


def test_entrada_en_deposito(t):
    t.repuesto("FIL-020", "Filtro", "10")
    assert t.ok("entrada", "FIL-020", "5", "--ubicacion", "deposito") == ["FIL-020;5"]
    assert t.en("FIL-020", "deposito") == (5, 0, 5)
    assert t.en("FIL-020", "taller") == (10, 0, 10)


def test_entrada_sin_ubicacion_va_al_taller(t):
    t.repuesto("FIL-020", "Filtro", "10")
    assert t.ok("entrada", "FIL-020", "3", "--ubicacion", "deposito") == ["FIL-020;3"]
    assert t.ok("entrada", "FIL-020", "2", "--nota", "remito 7") == ["FIL-020;12"]
    assert t.en("FIL-020", "taller") == (12, 0, 12)
    assert t.en("FIL-020", "deposito") == (3, 0, 3)


def test_salida_del_deposito(t):
    t.repuesto("FIL-020", "Filtro", "10")
    t.ok("entrada", "FIL-020", "6", "--ubicacion", "deposito")
    assert t.ok("salida", "FIL-020", "4", "--ubicacion", "deposito", "--nota", "mostrador") == ["FIL-020;2"]
    assert t.en("FIL-020", "deposito") == (2, 0, 2)
    assert t.en("FIL-020", "taller") == (10, 0, 10)


def test_salida_sin_ubicacion_sale_del_taller(t):
    t.repuesto("FIL-020", "Filtro", "3")
    t.ok("entrada", "FIL-020", "5", "--ubicacion", "deposito")
    assert t.ok("salida", "FIL-020", "2") == ["FIL-020;1"]
    assert t.en("FIL-020", "taller") == (1, 0, 1)
    assert t.en("FIL-020", "deposito") == (5, 0, 5)


def test_salida_no_alcanza_en_esa_ubicacion(t):
    t.repuesto("FIL-020", "Filtro", "2")
    t.ok("entrada", "FIL-020", "5", "--ubicacion", "deposito")
    # Hay 7 en total, pero en el taller solo 2 y en el depósito 5.
    t.falla(3, "salida", "FIL-020", "3")
    t.falla(3, "salida", "FIL-020", "6", "--ubicacion", "deposito")
    assert t.en("FIL-020", "taller") == (2, 0, 2)
    assert t.ok("salida", "FIL-020", "5", "--ubicacion", "deposito") == ["FIL-020;0"]


def test_ajuste_por_ubicacion(t):
    t.repuesto("FIL-020", "Filtro", "10")
    t.ok("entrada", "FIL-020", "4", "--ubicacion", "deposito")
    assert t.ok("ajuste", "FIL-020", "3", "--motivo", "conteo depósito", "--ubicacion", "deposito") == ["FIL-020;3"]
    assert t.en("FIL-020", "taller") == (10, 0, 10)
    assert t.ok("ajuste", "FIL-020", "9", "--motivo", "conteo taller") == ["FIL-020;9"]
    assert t.en("FIL-020", "deposito") == (3, 0, 3)
    assert t.historial()[-2:] == [
        ("3", "ajuste", "FIL-020", "-1", "3", "conteo depósito"),
        ("4", "ajuste", "FIL-020", "-1", "9", "conteo taller"),
    ]


def test_ubicacion_explicita_taller(t):
    t.repuesto("FIL-020", "Filtro", "10")
    assert t.ok("entrada", "FIL-020", "2", "--ubicacion", "taller") == ["FIL-020;12"]
    assert t.ok("salida", "FIL-020", "1", "--ubicacion", "taller") == ["FIL-020;11"]
    assert t.ok("ajuste", "FIL-020", "5", "--motivo", "conteo", "--ubicacion", "taller") == ["FIL-020;5"]
    assert t.en("FIL-020", "deposito") == (0, 0, 0)
    assert t.ok("listar") == ["FIL-020;Filtro;5"]


def test_ubicacion_invalida_sale_con_2(t):
    t.repuesto("FIL-020", "Filtro", "10")
    t.ok("entrada", "FIL-020", "1", "--ubicacion", "deposito")
    antes = (t.ok("listar"), t.historial(), t.en("FIL-020", "deposito"))
    t.falla(2, "entrada", "FIL-020", "1", "--ubicacion", "galpon")
    t.falla(2, "salida", "FIL-020", "1", "--ubicacion", "local2")
    t.falla(2, "ajuste", "FIL-020", "1", "--motivo", "conteo", "--ubicacion", "")
    assert (t.ok("listar"), t.historial(), t.en("FIL-020", "deposito")) == antes


def test_codigos_en_minuscula_con_ubicacion(t):
    t.repuesto("FIL-020", "Filtro", "10")
    assert t.ok("entrada", " fil-020 ", "3", "--ubicacion", "deposito") == ["FIL-020;3"]
    assert t.ok("salida", "fil-020", "1", "--ubicacion", "deposito") == ["FIL-020;2"]
    assert t.stock("Fil-020", "--ubicacion", "deposito")["codigo"] == "FIL-020"
    assert [f[2] for f in t.historial("fil-020", "--ubicacion", "deposito")] == ["FIL-020", "FIL-020"]
