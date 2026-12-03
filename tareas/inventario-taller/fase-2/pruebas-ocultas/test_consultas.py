"""F3 y F4: consultar por ubicación.

Encargo de la fase 2: "En el historial, el `stock` de cada línea pasa a ser el
de la ubicación donde pasó el movimiento"; "`historial` acepta `--ubicacion`
para ver solo las líneas de una ubicación, con su número de siempre"; "`stock
CODIGO --ubicacion X` muestra lo mismo que ahora, en texto o JSON, pero con el
stock, lo reservado y lo disponible de esa ubicación"; "`reporte valorizacion
--ubicacion X` valoriza solo lo que hay en esa ubicación". Sin reservas: lo que
pasa con las órdenes de trabajo está en F6.
"""

from conftest import FECHA

CLAVES_HISTORIAL = ("numero", "fecha", "tipo", "codigo", "cantidad", "stock", "referencia")


def dos_ubicaciones(t):
    """FIL-020: 10 en el taller y 6 en el depósito; mínimo 4; costo 1234.50."""
    t.repuesto("FIL-020", "Filtro de aceite Gol", "10")
    t.ok("minimo", "FIL-020", "4")
    assert t.importar("codigo;precio\nFIL-020;1234,5\n").returncode == 0
    t.ok("entrada", "FIL-020", "6", "--ubicacion", "deposito")


# === F3: stock por ubicación =================================================


def test_stock_por_ubicacion_texto(t):
    dos_ubicaciones(t)
    assert t.ok("stock", "FIL-020", "--ubicacion", "deposito") == ["FIL-020;Filtro de aceite Gol;6;0;6;4;1234.50"]
    assert t.ok("stock", "FIL-020", "--ubicacion", "taller") == ["FIL-020;Filtro de aceite Gol;10;0;10;4;1234.50"]


def test_stock_por_ubicacion_json(t):
    dos_ubicaciones(t)
    assert t.json("stock", "FIL-020", "--ubicacion", "deposito") == {
        "codigo": "FIL-020", "descripcion": "Filtro de aceite Gol", "stock": 6, "reservado": 0,
        "disponible": 6, "minimo": 4, "costo": "1234.50"}
    assert t.json("stock", "fil-020", "--ubicacion", "taller")["stock"] == 10


def test_stock_por_ubicacion_sin_nada_ahi(t):
    t.repuesto("FIL-020", "Filtro", "5")
    assert t.ok("stock", "FIL-020", "--ubicacion", "deposito") == ["FIL-020;Filtro;0;0;0;0;0.00"]
    assert t.ok("stock", "FIL-020", "--ubicacion", "taller") == ["FIL-020;Filtro;5;0;5;0;0.00"]


def test_stock_por_ubicacion_invalida_sale_con_2(t):
    t.repuesto("FIL-020", "Filtro", "5")
    assert t.en("FIL-020", "deposito") == (0, 0, 0)
    t.falla(2, "stock", "FIL-020", "--ubicacion", "galpon")
    t.falla(2, "stock", "NO-EXISTE", "--ubicacion", "deposito")


# === F3: historial por ubicación =============================================


def operaciones_mezcladas(t):
    t.repuesto("FIL-020", "Filtro", "10")                                        # 1 taller
    t.ok("entrada", "FIL-020", "4", "--ubicacion", "deposito", "--nota", "remito 5")  # 2 depósito
    t.repuesto("ACE", "Aceite", "3")                                             # 3 taller
    t.ok("salida", "FIL-020", "3")                                               # 4 taller
    t.ok("salida", "FIL-020", "1", "--ubicacion", "deposito")                    # 5 depósito
    t.ok("mover", "ACE", "2", "--desde", "taller", "--hacia", "deposito")        # 6 taller, 7 depósito
    t.ok("ajuste", "FIL-020", "5", "--motivo", "conteo", "--ubicacion", "deposito")  # 8 depósito


def test_historial_stock_es_el_de_la_ubicacion(t):
    operaciones_mezcladas(t)
    assert t.historial() == [
        ("1", "entrada", "FIL-020", "10", "10", ""),
        ("2", "entrada", "FIL-020", "4", "4", "remito 5"),
        ("3", "entrada", "ACE", "3", "3", ""),
        ("4", "salida", "FIL-020", "-3", "7", ""),
        ("5", "salida", "FIL-020", "-1", "3", ""),
        ("6", "movimiento", "ACE", "-2", "1", "hacia deposito"),
        ("7", "movimiento", "ACE", "2", "2", "desde taller"),
        ("8", "ajuste", "FIL-020", "2", "5", "conteo"),
    ]


def test_historial_filtrado_por_ubicacion(t):
    operaciones_mezcladas(t)
    assert t.historial("--ubicacion", "deposito") == [
        ("2", "entrada", "FIL-020", "4", "4", "remito 5"),
        ("5", "salida", "FIL-020", "-1", "3", ""),
        ("7", "movimiento", "ACE", "2", "2", "desde taller"),
        ("8", "ajuste", "FIL-020", "2", "5", "conteo"),
    ]
    assert [f[0] for f in t.historial("--ubicacion", "taller")] == ["1", "3", "4", "6"]


def test_historial_por_codigo_y_ubicacion(t):
    operaciones_mezcladas(t)
    assert t.historial("fil-020", "--ubicacion", "deposito") == [
        ("2", "entrada", "FIL-020", "4", "4", "remito 5"),
        ("5", "salida", "FIL-020", "-1", "3", ""),
        ("8", "ajuste", "FIL-020", "2", "5", "conteo"),
    ]
    assert t.historial("ACE", "--ubicacion", "taller") == [
        ("3", "entrada", "ACE", "3", "3", ""),
        ("6", "movimiento", "ACE", "-2", "1", "hacia deposito"),
    ]


def test_historial_por_ubicacion_json(t):
    operaciones_mezcladas(t)
    texto = t.ok("historial", "--ubicacion", "deposito")
    datos = t.json("historial", "--ubicacion", "deposito")
    assert set(datos) == {"movimientos"}
    for m in datos["movimientos"]:
        assert set(m) == set(CLAVES_HISTORIAL)
        assert FECHA.match(m["fecha"])
    assert [";".join(str(m[k]) for k in CLAVES_HISTORIAL) for m in datos["movimientos"]] == texto
    assert [m["numero"] for m in datos["movimientos"]] == [2, 5, 7, 8]


def test_historial_por_ubicacion_vacio(t):
    t.repuesto("FIL-020", "Filtro", "5")
    assert t.ok("historial", "--ubicacion", "deposito") == []
    assert t.ok("historial", "FIL-020", "--ubicacion", "deposito") == []
    assert t.json("historial", "--ubicacion", "deposito") == {"movimientos": []}
    assert len(t.ok("historial", "--ubicacion", "taller")) == 1


# === F4: valorización por ubicación ==========================================


def valorizar_dos(t):
    """ACE: 4 en el taller y 2 en el depósito, a 1000. FIL-020: 7 y 3, a 100."""
    t.repuesto("FIL-020", "Filtro", "10")
    t.repuesto("ACE", "Aceite", "4")
    assert t.importar("codigo,precio\nFIL-020,100\nACE,1000\n").returncode == 0
    t.ok("entrada", "ACE", "2", "--ubicacion", "deposito")
    t.ok("mover", "FIL-020", "3", "--desde", "taller", "--hacia", "deposito")


def test_valorizacion_por_ubicacion_texto(t):
    valorizar_dos(t)
    assert t.ok("reporte", "valorizacion", "--ubicacion", "deposito") == [
        "ACE;Aceite;2;1000.00;2000.00", "FIL-020;Filtro;3;100.00;300.00", "TOTAL;2300.00"]
    assert t.ok("reporte", "valorizacion", "--ubicacion", "taller") == [
        "ACE;Aceite;4;1000.00;4000.00", "FIL-020;Filtro;7;100.00;700.00", "TOTAL;4700.00"]


def test_valorizacion_por_ubicacion_json(t):
    valorizar_dos(t)
    assert t.json("reporte", "valorizacion", "--ubicacion", "deposito") == {
        "repuestos": [
            {"codigo": "ACE", "descripcion": "Aceite", "stock": 2, "costo": "1000.00", "subtotal": "2000.00"},
            {"codigo": "FIL-020", "descripcion": "Filtro", "stock": 3, "costo": "100.00", "subtotal": "300.00"},
        ],
        "total": "2300.00",
    }


def test_valorizacion_por_ubicacion_vacia(t):
    t.repuesto("FIL-020", "Filtro", "5")
    assert t.ok("reporte", "valorizacion", "--ubicacion", "deposito") == ["TOTAL;0.00"]
    assert t.json("reporte", "valorizacion", "--ubicacion", "deposito") == {"repuestos": [], "total": "0.00"}
    # Solo entran los repuestos con stock en esa ubicación.
    t.ok("mover", "FIL-020", "5", "--desde", "taller", "--hacia", "deposito")
    assert t.ok("reporte", "valorizacion", "--ubicacion", "taller") == ["TOTAL;0.00"]


def test_valorizacion_sin_ubicacion_es_el_total(t):
    valorizar_dos(t)
    assert t.ok("reporte", "valorizacion") == [
        "ACE;Aceite;6;1000.00;6000.00", "FIL-020;Filtro;10;100.00;1000.00", "TOTAL;7000.00"]


def test_valorizacion_ubicacion_invalida_sale_con_2(t):
    t.repuesto("FIL-020", "Filtro", "5")
    assert t.ok("reporte", "valorizacion", "--ubicacion", "taller") == ["FIL-020;Filtro;5;0.00;0.00", "TOTAL;0.00"]
    t.falla(2, "reporte", "valorizacion", "--ubicacion", "galpon")
