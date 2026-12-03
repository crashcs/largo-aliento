"""F7: deshacer con ubicaciones.

Encargo de la fase 2: `mover` "se deshace como cualquier otra operación
(`deshecho;mover`)". Lo demás no cambia respecto de la fase 1: deshacer deja
todo como estaba y agrega líneas `deshacer` con la cantidad al revés y
`deshace <numero>`, en orden inverso; el `stock` de cada línea es el de la
ubicación donde pasó (encargo de la fase 2).
"""


def test_deshacer_mover(t):
    t.repuesto("FIL-020", "Filtro", "10")
    t.ok("mover", "FIL-020", "3", "--desde", "taller", "--hacia", "deposito")
    assert t.ok("deshacer") == ["deshecho;mover"]
    assert t.en("FIL-020", "taller") == (10, 0, 10)
    assert t.en("FIL-020", "deposito") == (0, 0, 0)
    assert t.ok("listar") == ["FIL-020;Filtro;10"]


def test_deshacer_mover_en_el_historial(t):
    t.repuesto("FIL-020", "Filtro", "10")
    t.ok("mover", "FIL-020", "3", "--desde", "taller", "--hacia", "deposito")
    t.ok("deshacer")
    assert t.historial()[1:] == [
        ("2", "movimiento", "FIL-020", "-3", "7", "hacia deposito"),
        ("3", "movimiento", "FIL-020", "3", "3", "desde taller"),
        ("4", "deshacer", "FIL-020", "-3", "0", "deshace 3"),
        ("5", "deshacer", "FIL-020", "3", "10", "deshace 2"),
    ]
    assert [f[0] for f in t.historial("--ubicacion", "deposito")] == ["3", "4"]


def test_deshacer_entrada_en_deposito(t):
    t.repuesto("FIL-020", "Filtro", "10")
    t.ok("entrada", "FIL-020", "4", "--ubicacion", "deposito")
    assert t.ok("deshacer") == ["deshecho;entrada"]
    assert t.en("FIL-020", "deposito") == (0, 0, 0)
    assert t.en("FIL-020", "taller") == (10, 0, 10)
    assert t.historial("--ubicacion", "deposito") == [
        ("2", "entrada", "FIL-020", "4", "4", ""),
        ("3", "deshacer", "FIL-020", "-4", "0", "deshace 2"),
    ]


def test_deshacer_salida_y_ajuste_en_deposito(t):
    t.repuesto("FIL-020", "Filtro", "10")
    t.ok("entrada", "FIL-020", "5", "--ubicacion", "deposito")
    t.ok("salida", "FIL-020", "2", "--ubicacion", "deposito")
    t.ok("ajuste", "FIL-020", "1", "--motivo", "rotura", "--ubicacion", "deposito")
    assert t.ok("deshacer") == ["deshecho;ajuste"]
    assert t.en("FIL-020", "deposito") == (3, 0, 3)
    assert t.ok("deshacer") == ["deshecho;salida"]
    assert t.en("FIL-020", "deposito") == (5, 0, 5)
    assert t.en("FIL-020", "taller") == (10, 0, 10)
    assert t.historial()[-2:] == [
        ("5", "deshacer", "FIL-020", "2", "3", "deshace 4"),
        ("6", "deshacer", "FIL-020", "2", "5", "deshace 3"),
    ]


def test_deshacer_varias_operaciones_con_ubicacion(t):
    t.repuesto("FIL-020", "Filtro", "10")
    t.ok("mover", "FIL-020", "4", "--desde", "taller", "--hacia", "deposito")
    t.ok("entrada", "FIL-020", "2", "--ubicacion", "deposito")
    t.ok("salida", "FIL-020", "3")
    assert [t.ok("deshacer") for _ in range(3)] == [
        ["deshecho;salida"], ["deshecho;entrada"], ["deshecho;mover"]]
    assert t.en("FIL-020", "taller") == (10, 0, 10)
    assert t.en("FIL-020", "deposito") == (0, 0, 0)
    assert t.ok("deshacer") == ["deshecho;agregar"]
    assert t.ok("listar") == []
    t.falla(3, "deshacer")


def test_deshacer_agregar_con_stock_en_deposito(t):
    t.repuesto("FIL-020", "Filtro", "10")
    t.ok("entrada", "FIL-020", "2", "--ubicacion", "deposito")
    assert t.ok("agregar", "FIL-020", "x", "3") == ["FIL-020;Filtro;15"]
    assert t.ok("deshacer") == ["deshecho;agregar"]
    assert t.en("FIL-020", "taller") == (10, 0, 10)
    assert t.en("FIL-020", "deposito") == (2, 0, 2)
    assert t.ok("listar") == ["FIL-020;Filtro;12"]
