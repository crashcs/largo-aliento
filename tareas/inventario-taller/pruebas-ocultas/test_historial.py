"""R10-R11: el historial de movimientos de stock."""

import re

FECHA = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$")

# === R10 =====================================================================
# "Cada cambio en el stock físico de un repuesto queda anotado en una línea
# del historial [...] numero;fecha;tipo;codigo;cantidad;stock;referencia"


def test_historial_formato_de_linea(t):
    t.repuesto("FIL-020", "Filtro", "10")
    lineas = t.ok("historial")
    assert len(lineas) == 1
    numero, fecha, tipo, codigo, cantidad, stock, referencia = lineas[0].split(";")
    assert (numero, tipo, codigo, cantidad, stock, referencia) == ("1", "entrada", "FIL-020", "10", "10", "")
    assert FECHA.match(fecha)


def test_historial_vacio_no_imprime_nada(t):
    t.ok("listar")
    r = t("historial")
    assert r.returncode == 0, r.stderr
    assert r.stdout == ""


def test_historial_tipos_cantidades_y_referencias(t):
    t.repuesto("FIL-020", "Filtro", "10")
    t.ok("entrada", "FIL-020", "5", "--nota", "remito 4471")
    t.ok("salida", "FIL-020", "2")
    t.ok("salida", "FIL-020", "1", "--nota", "mostrador")
    t.ok("ajuste", "FIL-020", "9", "--motivo", "conteo de fin de mes")
    t.ok("ajuste", "FIL-020", "11", "--motivo", "apareció una caja")
    assert t.historial() == [
        ("1", "entrada", "FIL-020", "10", "10", ""),
        ("2", "entrada", "FIL-020", "5", "15", "remito 4471"),
        ("3", "salida", "FIL-020", "-2", "13", ""),
        ("4", "salida", "FIL-020", "-1", "12", "mostrador"),
        ("5", "ajuste", "FIL-020", "-3", "9", "conteo de fin de mes"),
        ("6", "ajuste", "FIL-020", "2", "11", "apareció una caja"),
    ]


def test_historial_consumo_de_orden(t):
    t.repuesto("FIL-020", "Filtro", "10")
    t.ok("ot", "abrir", "1543")
    t.ok("ot", "reservar", "1543", "FIL-020", "3")
    t.ok("ot", "cerrar", "1543")
    assert t.historial()[-1] == ("2", "consumo", "FIL-020", "-3", "7", "OT 1543")


def test_reservas_minimos_y_precios_no_van_al_historial(t):
    t.repuesto("FIL-020", "Filtro", "10")
    t.ok("minimo", "FIL-020", "3")
    t.ok("ot", "abrir", "1")
    t.ok("ot", "reservar", "1", "FIL-020", "2")
    t.ok("ot", "cancelar", "1")
    r = t.importar("codigo,descripcion,precio\nFIL-020,x,100\nBUJ-01,Bujía,50\n")
    assert r.returncode == 0, r.stderr
    assert t.historial() == [("1", "entrada", "FIL-020", "10", "10", "")]


def test_historial_numeracion_sigue_entre_repuestos(t):
    t.repuesto("FIL-020", "Filtro", "10")
    t.repuesto("ACE", "Aceite", "4")
    t.repuesto("FIL-020", "Filtro", "1")
    t.ok("salida", "ACE", "1")
    assert [(f[0], f[2], f[4]) for f in t.historial()] == [
        ("1", "FIL-020", "10"), ("2", "ACE", "4"), ("3", "FIL-020", "11"), ("4", "ACE", "3")]


# === R11 =====================================================================
# "Con CODIGO, solo las de ese repuesto (con su número de siempre)" / "En
# JSON, un objeto {"movimientos": [...]}"


def test_historial_filtrado_por_codigo(t):
    t.repuesto("FIL-020", "Filtro", "10")
    t.repuesto("ACE", "Aceite", "4")
    t.ok("salida", "FIL-020", "1")
    t.ok("entrada", "ACE", "2", "--nota", "remito")
    assert t.historial("ACE") == [
        ("2", "entrada", "ACE", "4", "4", ""),
        ("4", "entrada", "ACE", "2", "6", "remito"),
    ]
    assert [f[0] for f in t.historial("FIL-020")] == ["1", "3"]


def test_historial_json(t):
    t.repuesto("FIL-020", "Filtro", "10")
    t.ok("salida", "FIL-020", "4", "--nota", "mostrador")
    datos = t.json("historial")
    movimientos = datos["movimientos"]
    assert set(datos) == {"movimientos"}
    for m in movimientos:
        assert set(m) == {"numero", "fecha", "tipo", "codigo", "cantidad", "stock", "referencia"}
        assert FECHA.match(m["fecha"])
    sin_fecha = [{k: v for k, v in m.items() if k != "fecha"} for m in movimientos]
    assert sin_fecha == [
        {"numero": 1, "tipo": "entrada", "codigo": "FIL-020", "cantidad": 10, "stock": 10, "referencia": ""},
        {"numero": 2, "tipo": "salida", "codigo": "FIL-020", "cantidad": -4, "stock": 6, "referencia": "mostrador"},
    ]


def test_historial_json_filtrado_coincide_con_texto(t):
    t.repuesto("FIL-020", "Filtro", "10")
    t.repuesto("ACE", "Aceite", "4")
    t.ok("ajuste", "ACE", "1", "--motivo", "pérdida")
    texto = t.ok("historial", "ACE")
    datos = t.json("historial", "ACE")["movimientos"]
    assert [";".join(str(m[k]) for k in ("numero", "fecha", "tipo", "codigo", "cantidad", "stock", "referencia"))
            for m in datos] == texto
    assert [m["numero"] for m in datos] == [2, 3]
