"""H3: descargar la camioneta.

Encargo de la fase 4: `descargar` "lleva al taller todo lo que hay en la
camioneta. Por cada repuesto que tenía algo en la camioneta, en orden de código,
imprime `CODIGO;cantidad` y van al historial las mismas dos líneas `movimiento`
que haría `mover` (la que resta en la camioneta con `hacia taller` y la que suma
en el taller con `desde camioneta`). Si la camioneta está vacía, no imprime
nada, sale con 0 y no hay nada que deshacer."
"""


def cargada(t):
    """FIL-020: 10 en el taller, 2 en el depósito, 3 en la camioneta; ACE: 1 en la camioneta; BUJ: 4 en el taller."""
    t.repuesto("FIL-020", "Filtro", "10")
    t.repuesto("BUJ", "Bujía", "4")
    t.ok("entrada", "FIL-020", "2", "--ubicacion", "deposito")
    t.a_la_camioneta("FIL-020", "3")
    t.repuesto("ACE", "Aceite", "1")
    t.ok("mover", "ACE", "1", "--desde", "taller", "--hacia", "camioneta")


def test_descargar_lleva_todo_al_taller(t):
    cargada(t)
    assert t.ok("descargar") == ["ACE;1", "FIL-020;3"]
    assert t.en("FIL-020", "taller") == (13, 0, 13)
    assert t.en("FIL-020", "camioneta") == (0, 0, 0)
    assert t.en("ACE", "taller") == (1, 0, 1)
    assert t.en("ACE", "camioneta") == (0, 0, 0)
    assert t.ok("listar") == ["ACE;Aceite;1", "BUJ;Bujía;4", "FIL-020;Filtro;15"]


def test_descargar_en_el_historial(t):
    cargada(t)
    n = len(t.historial())
    t.ok("descargar")
    assert t.historial()[n:] == [
        (str(n + 1), "movimiento", "ACE", "-1", "0", "hacia taller"),
        (str(n + 2), "movimiento", "ACE", "1", "1", "desde camioneta"),
        (str(n + 3), "movimiento", "FIL-020", "-3", "0", "hacia taller"),
        (str(n + 4), "movimiento", "FIL-020", "3", "13", "desde camioneta"),
    ]


def test_descargar_no_toca_el_deposito(t):
    cargada(t)
    t.ok("descargar")
    assert t.en("FIL-020", "deposito") == (2, 0, 2)
    assert t.historial("--ubicacion", "deposito") == [("3", "entrada", "FIL-020", "2", "2", "")]


def test_descargar_con_la_camioneta_vacia(t):
    t.repuesto("FIL-020", "Filtro", "10")
    antes = t.ok("historial")
    r = t("descargar")
    assert (r.returncode, r.stdout) == (0, "")
    assert t.ok("historial") == antes
    assert t.ok("listar") == ["FIL-020;Filtro;10"]


def test_descargar_vacia_no_cuenta_para_deshacer(t):
    t.repuesto("FIL-020", "Filtro", "10")
    t.ok("entrada", "FIL-020", "1", "--nota", "remito 1")
    assert t.ok("descargar") == []
    assert t.ok("deshacer") == ["deshecho;entrada"]
    assert t.stock("FIL-020")["stock"] == 10


def test_descargar_dos_veces(t):
    cargada(t)
    assert t.ok("descargar") == ["ACE;1", "FIL-020;3"]
    n = len(t.historial())
    assert t.ok("descargar") == []
    assert len(t.historial()) == n


def test_descargar_lo_que_quedo_despues_de_una_salida(t):
    cargada(t)
    t.ok("salida", "ACE", "1", "--ubicacion", "camioneta", "--nota", "auxilio")
    assert t.ok("descargar") == ["FIL-020;3"]
    assert t.stock("ACE")["stock"] == 0
