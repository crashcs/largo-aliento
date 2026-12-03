"""H6: deshacer con la camioneta.

Encargo de la fase 4: la camioneta "funciona igual que" las otras ubicaciones
(así que lo que se hace en ella se deshace como siempre: `deshecho;entrada`,
`deshecho;mover`...) y `descargar` "se deshace entero, de una vez:
`deshecho;descargar`". El historial del deshacer sigue las reglas de siempre
(líneas `deshacer` con `deshace N`, en orden inverso, en la ubicación de la
línea que deshacen).
"""


def test_deshacer_entrada_en_la_camioneta(t):
    t.repuesto("FIL-020", "Filtro", "10")
    t.a_la_camioneta("FIL-020", "4")
    assert t.ok("deshacer") == ["deshecho;entrada"]
    assert t.en("FIL-020", "camioneta") == (0, 0, 0)
    assert t.historial("--ubicacion", "camioneta") == [
        ("2", "entrada", "FIL-020", "4", "4", ""),
        ("3", "deshacer", "FIL-020", "-4", "0", "deshace 2"),
    ]


def test_deshacer_mover_con_la_camioneta(t):
    t.repuesto("FIL-020", "Filtro", "10")
    t.ok("mover", "FIL-020", "3", "--desde", "taller", "--hacia", "camioneta")
    assert t.ok("deshacer") == ["deshecho;mover"]
    assert t.en("FIL-020", "taller") == (10, 0, 10)
    assert t.en("FIL-020", "camioneta") == (0, 0, 0)
    assert t.historial()[3:] == [
        ("4", "deshacer", "FIL-020", "-3", "0", "deshace 3"),
        ("5", "deshacer", "FIL-020", "3", "10", "deshace 2"),
    ]


def test_deshacer_descargar(t):
    t.repuesto("FIL-020", "Filtro", "10")
    t.repuesto("ACE", "Aceite", "2")
    t.a_la_camioneta("FIL-020", "3")
    t.ok("mover", "ACE", "2", "--desde", "taller", "--hacia", "camioneta")
    t.ok("descargar")
    assert t.ok("deshacer") == ["deshecho;descargar"]
    assert t.en("FIL-020", "camioneta") == (3, 0, 3)
    assert t.en("FIL-020", "taller") == (10, 0, 10)
    assert t.en("ACE", "camioneta") == (2, 0, 2)
    assert t.en("ACE", "taller") == (0, 0, 0)
    assert t.ok("deshacer") == ["deshecho;mover"]


def test_deshacer_descargar_en_el_historial(t):
    t.repuesto("FIL-020", "Filtro", "10")
    t.a_la_camioneta("FIL-020", "3")
    t.ok("descargar")
    t.ok("deshacer")
    assert t.historial()[2:] == [
        ("3", "movimiento", "FIL-020", "-3", "0", "hacia taller"),
        ("4", "movimiento", "FIL-020", "3", "13", "desde camioneta"),
        ("5", "deshacer", "FIL-020", "-3", "10", "deshace 4"),
        ("6", "deshacer", "FIL-020", "3", "3", "deshace 3"),
    ]
    assert [f[0] for f in t.historial("--ubicacion", "camioneta")] == ["2", "3", "6"]


def test_deshacer_varias_operaciones_con_la_camioneta(t):
    t.repuesto("FIL-020", "Filtro", "10")
    t.a_la_camioneta("FIL-020", "3")
    t.ok("salida", "FIL-020", "1", "--ubicacion", "camioneta")
    t.ok("ajuste", "FIL-020", "5", "--motivo", "conteo", "--ubicacion", "camioneta")
    t.ok("descargar")
    assert [t.uno("deshacer") for _ in range(4)] == [
        "deshecho;descargar", "deshecho;ajuste", "deshecho;salida", "deshecho;entrada"]
    assert t.en("FIL-020", "camioneta") == (0, 0, 0)
    assert t.ok("listar") == ["FIL-020;Filtro;10"]
