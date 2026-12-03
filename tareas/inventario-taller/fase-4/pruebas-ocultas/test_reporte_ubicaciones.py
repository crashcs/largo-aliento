"""H4: reporte ubicaciones.

Encargo de la fase 4: "Una línea por repuesto que tenga algo en alguna
ubicación, ordenadas por código: `codigo;descripcion;taller;deposito;camioneta;total`.
Si no hay nada, no imprime nada. En JSON, `{"repuestos": [{"codigo": ...,
"descripcion": ..., "taller": 3, "deposito": 6, "camioneta": 0, "total": 9}]}`."
"""


def surtido(t):
    t.repuesto("PAS-01", "Pastillas", "2")
    t.repuesto("FIL-020", "Filtro de aceite", "3")
    t.ok("entrada", "FIL-020", "6", "--ubicacion", "deposito")
    t.repuesto("ACE", "Aceite", "1")
    t.ok("mover", "ACE", "1", "--desde", "taller", "--hacia", "deposito")
    t.ok("entrada", "ACE", "4", "--ubicacion", "camioneta")


def test_reporte_ubicaciones_texto(t):
    surtido(t)
    assert t.ubicaciones() == [
        "ACE;Aceite;0;1;4;5",
        "FIL-020;Filtro de aceite;3;6;0;9",
        "PAS-01;Pastillas;2;0;0;2",
    ]


def test_reporte_ubicaciones_json(t):
    surtido(t)
    assert t.json("reporte", "ubicaciones") == {"repuestos": [
        {"codigo": "ACE", "descripcion": "Aceite", "taller": 0, "deposito": 1, "camioneta": 4, "total": 5},
        {"codigo": "FIL-020", "descripcion": "Filtro de aceite", "taller": 3, "deposito": 6, "camioneta": 0, "total": 9},
        {"codigo": "PAS-01", "descripcion": "Pastillas", "taller": 2, "deposito": 0, "camioneta": 0, "total": 2},
    ]}


def test_reporte_ubicaciones_vacio(t):
    assert t.ubicaciones() == []
    assert t.json("reporte", "ubicaciones") == {"repuestos": []}
    assert t.importar("codigo;descripcion;precio\nLAM-H4;Lámpara;100\n").returncode == 0
    assert t.ubicaciones() == []


def test_reporte_ubicaciones_sin_los_que_no_tienen_nada(t):
    surtido(t)
    t.ok("salida", "PAS-01", "2")
    t.ok("ajuste", "ACE", "0", "--motivo", "conteo", "--ubicacion", "camioneta")
    assert t.ubicaciones() == ["ACE;Aceite;0;1;0;1", "FIL-020;Filtro de aceite;3;6;0;9"]


def test_reporte_ubicaciones_cuenta_lo_reservado(t):
    surtido(t)
    t.ok("ot", "abrir", "1")
    t.ok("ot", "reservar", "1", "FIL-020", "2")
    assert t.ubicaciones()[1] == "FIL-020;Filtro de aceite;3;6;0;9"
