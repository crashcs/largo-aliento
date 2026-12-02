"""R26: errores y códigos de salida en general.

"Cuando sale con 2 o con 3: no imprime nada en la salida estándar, escribe en
la salida de error qué pasó y no cambia nada (ni el stock, ni las órdenes, ni
el historial, ni los precios)."
"""

import pytest

# === R26 =====================================================================


def escenario(t):
    t.repuesto("FIL-020", "Filtro", "5")
    t.repuesto("ACE", "Aceite", "3")
    t.importar("codigo,precio\nFIL-020,100\nACE,50\n")
    t.ok("minimo", "FIL-020", "2")
    t.ok("ot", "abrir", "1")
    t.ok("ot", "reservar", "1", "FIL-020", "2")
    t.ok("ot", "abrir", "2")
    t.ok("ot", "cancelar", "2")


def estado(t):
    return t.estado(codigos=["FIL-020", "ACE"], ordenes=["1", "2"])


def test_repuesto_inexistente_sale_con_2(t):
    escenario(t)
    antes = estado(t)
    for args in (("entrada", "XX", "1"), ("salida", "XX", "1"), ("ajuste", "XX", "1", "--motivo", "m"),
                 ("minimo", "XX", "1"), ("stock", "XX"), ("ot", "reservar", "1", "XX", "1")):
        t.falla(2, *args)
    assert estado(t) == antes


def test_orden_inexistente_sale_con_2(t):
    escenario(t)
    antes = estado(t)
    for args in (("ot", "reservar", "9", "FIL-020", "1"), ("ot", "cerrar", "9"),
                 ("ot", "cancelar", "9"), ("ot", "ver", "9")):
        t.falla(2, *args)
    assert estado(t) == antes


def test_estado_no_permite_sale_con_3(t):
    escenario(t)
    antes = estado(t)
    for args in (("salida", "FIL-020", "4"), ("ot", "reservar", "1", "FIL-020", "4"),
                 ("ajuste", "FIL-020", "1", "--motivo", "conteo"), ("ot", "abrir", "1"),
                 ("ot", "reservar", "2", "ACE", "1"), ("ot", "cerrar", "2"), ("ot", "cancelar", "2")):
        t.falla(3, *args)
    assert estado(t) == antes


@pytest.mark.parametrize("args", [
    ("stock", "FIL-020"), ("historial",), ("historial", "FIL-020"), ("ot", "ver", "1"),
    ("reporte", "bajo-stock"), ("reporte", "valorizacion"),
])
def test_formato_invalido_sale_con_2(t, args):
    escenario(t)
    assert t(*args, "--formato", "json").returncode == 0
    t.falla(2, *args, "--formato", "csv")


def test_cantidades_invalidas_sale_con_2(t):
    escenario(t)
    antes = estado(t)
    for args in (("entrada", "ACE", "-2"), ("salida", "ACE", "0"), ("ot", "reservar", "1", "ACE", "1.5"),
                 ("minimo", "ACE", "-1"), ("ajuste", "ACE", "x", "--motivo", "m")):
        t.falla(2, *args)
    assert estado(t) == antes


def test_cerrar_con_un_usado_malo_no_cierra_nada(t):
    escenario(t)
    t.ok("ot", "reservar", "1", "ACE", "1")
    antes = estado(t)
    t.falla(2, "ot", "cerrar", "1", "--usado", "FIL-020=1", "--usado", "ACE=7")
    assert estado(t) == antes
    assert t.ok("ot", "ver", "1") == ["ot;1;abierta", "ACE;1;0", "FIL-020;2;0"]


def test_errores_no_tocan_historial_ni_precios(t):
    escenario(t)
    antes = estado(t)
    t.falla(3, "salida", "FIL-020", "4")
    t.falla(2, "importar", t.carpeta / "no-hay.csv")
    t.falla(3, "ot", "cerrar", "2")
    t.falla(2, "ot", "abrir", "1A")
    assert estado(t) == antes
    assert t.ok("ot", "ver", "2") == ["ot;2;cancelada"]
