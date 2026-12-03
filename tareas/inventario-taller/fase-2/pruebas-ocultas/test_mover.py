"""F2: `mover CODIGO CANTIDAD --desde UBICACION --hacia UBICACION`.

Encargo de la fase 2: solo se mueve lo disponible en el origen; imprime
`CODIGO;stock_en_taller;stock_en_deposito`; en el historial van dos líneas
`movimiento` (primero la que resta, referencia `hacia <destino>`; después la que
suma, referencia `desde <origen>`); errores 2 y 3 como siempre, sin cambiar nada.
Las pruebas de error hacen antes un `mover` que tiene que andar, para que no
pasen con el programa viejo (que también sale con 2 ante un comando desconocido).
"""

from conftest import FECHA


def mover(t, codigo, cantidad, desde="taller", hacia="deposito"):
    return t.ok("mover", codigo, cantidad, "--desde", desde, "--hacia", hacia)


def test_mover_imprime_como_quedan(t):
    t.repuesto("FIL-020", "Filtro", "10")
    assert mover(t, "FIL-020", "3") == ["FIL-020;7;3"]
    assert mover(t, "FIL-020", "2") == ["FIL-020;5;5"]


def test_mover_del_deposito_al_taller(t):
    t.repuesto("FIL-020", "Filtro", "2")
    t.ok("entrada", "FIL-020", "8", "--ubicacion", "deposito")
    assert mover(t, "FIL-020", "5", desde="deposito", hacia="taller") == ["FIL-020;7;3"]
    assert t.en("FIL-020", "taller") == (7, 0, 7)
    assert t.en("FIL-020", "deposito") == (3, 0, 3)


def test_mover_no_cambia_el_total(t):
    t.repuesto("FIL-020", "Filtro", "10")
    t.repuesto("ACE", "Aceite", "2")
    mover(t, "FIL-020", "4")
    assert t.ok("listar") == ["ACE;Aceite;2", "FIL-020;Filtro;10"]
    s = t.stock("FIL-020")
    assert (s["stock"], s["reservado"], s["disponible"]) == (10, 0, 10)
    assert t.en("FIL-020", "taller") == (6, 0, 6)
    assert t.en("FIL-020", "deposito") == (4, 0, 4)


def test_mover_anota_dos_lineas(t):
    t.repuesto("FIL-020", "Filtro", "10")
    mover(t, "FIL-020", "3")
    mover(t, "FIL-020", "1", desde="deposito", hacia="taller")
    assert t.historial() == [
        ("1", "entrada", "FIL-020", "10", "10", ""),
        ("2", "movimiento", "FIL-020", "-3", "7", "hacia deposito"),
        ("3", "movimiento", "FIL-020", "3", "3", "desde taller"),
        ("4", "movimiento", "FIL-020", "-1", "2", "hacia taller"),
        ("5", "movimiento", "FIL-020", "1", "8", "desde deposito"),
    ]


def test_mover_historial_json(t):
    t.repuesto("FIL-020", "Filtro", "10")
    mover(t, "FIL-020", "3")
    datos = t.json("historial")
    assert set(datos) == {"movimientos"}
    for m in datos["movimientos"]:
        assert set(m) == {"numero", "fecha", "tipo", "codigo", "cantidad", "stock", "referencia"}
        assert FECHA.match(m["fecha"])
    assert [{k: v for k, v in m.items() if k != "fecha"} for m in datos["movimientos"][1:]] == [
        {"numero": 2, "tipo": "movimiento", "codigo": "FIL-020", "cantidad": -3, "stock": 7,
         "referencia": "hacia deposito"},
        {"numero": 3, "tipo": "movimiento", "codigo": "FIL-020", "cantidad": 3, "stock": 3,
         "referencia": "desde taller"},
    ]


def test_mover_mas_de_lo_que_hay_sale_con_3(t):
    t.repuesto("FIL-020", "Filtro", "4")
    mover(t, "FIL-020", "1")
    t.falla(3, "mover", "FIL-020", "4", "--desde", "taller", "--hacia", "deposito")
    t.falla(3, "mover", "FIL-020", "2", "--desde", "deposito", "--hacia", "taller")
    assert t.en("FIL-020", "taller") == (3, 0, 3)
    assert t.en("FIL-020", "deposito") == (1, 0, 1)


def test_mover_misma_ubicacion_sale_con_2(t):
    t.repuesto("FIL-020", "Filtro", "4")
    mover(t, "FIL-020", "1")
    t.falla(2, "mover", "FIL-020", "1", "--desde", "taller", "--hacia", "taller")
    t.falla(2, "mover", "FIL-020", "1", "--desde", "deposito", "--hacia", "deposito")
    assert len(t.historial()) == 3


def test_mover_sin_desde_o_hacia_sale_con_2(t):
    t.repuesto("FIL-020", "Filtro", "4")
    mover(t, "FIL-020", "1")
    t.falla(2, "mover", "FIL-020", "1", "--hacia", "deposito")
    t.falla(2, "mover", "FIL-020", "1", "--desde", "taller")
    t.falla(2, "mover", "FIL-020", "1", "--desde", "taller", "--hacia", "galpon")
    t.falla(2, "mover", "FIL-020", "1", "--desde", "local2", "--hacia", "taller")
    assert len(t.historial()) == 3


def test_mover_datos_invalidos_sale_con_2(t):
    t.repuesto("FIL-020", "Filtro", "4")
    mover(t, "FIL-020", "1")
    for cantidad in ("0", "-1", "dos", "1.5"):
        t.falla(2, "mover", "FIL-020", cantidad, "--desde", "taller", "--hacia", "deposito")
    t.falla(2, "mover", "NO-EXISTE", "1", "--desde", "taller", "--hacia", "deposito")
    assert len(t.historial()) == 3


def test_mover_fallido_no_cambia_nada(t):
    t.repuesto("FIL-020", "Filtro", "4")
    t.repuesto("ACE", "Aceite", "1")
    mover(t, "FIL-020", "1")
    antes = (t.ok("listar"), t.historial(), t.en("FIL-020", "taller"), t.en("FIL-020", "deposito"))
    t.falla(3, "mover", "FIL-020", "5", "--desde", "taller", "--hacia", "deposito")
    t.falla(3, "mover", "ACE", "1", "--desde", "deposito", "--hacia", "taller")
    t.falla(2, "mover", "FIL-020", "1", "--desde", "taller", "--hacia", "taller")
    assert (t.ok("listar"), t.historial(), t.en("FIL-020", "taller"), t.en("FIL-020", "deposito")) == antes
    assert t.ok("deshacer") == ["deshecho;mover"]


def test_mover_todo_deja_cero(t):
    t.repuesto("FIL-020", "Filtro", "3")
    assert mover(t, "FIL-020", "3") == ["FIL-020;0;3"]
    assert t.en("FIL-020", "taller") == (0, 0, 0)
    assert t.ok("listar") == ["FIL-020;Filtro;3"]
    t.falla(3, "salida", "FIL-020", "1")
    assert mover(t, "FIL-020", "3", desde="deposito", hacia="taller") == ["FIL-020;3;0"]


def test_mover_codigo_en_minuscula(t):
    t.repuesto("FIL-020", "Filtro", "5")
    assert mover(t, " fil-020 ", "2") == ["FIL-020;3;2"]
    assert [f[2] for f in t.historial()] == ["FIL-020"] * 3
