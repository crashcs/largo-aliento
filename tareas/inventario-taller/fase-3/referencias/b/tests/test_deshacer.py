"""R23 a R25: deshacer."""

# (nombre de la operación, comando). Cada uno se aplica y se deshace sobre el
# mismo estado base.
CASOS = [
    ("agregar", ("agregar", "NUEVO", "Nuevo", "4")),
    ("agregar", ("agregar", "buj-1", "x", "4")),
    ("entrada", ("entrada", "FIL-020", "4")),
    ("salida", ("salida", "BUJ-1", "5")),
    ("ajuste", ("ajuste", "BUJ-1", "3", "--motivo", "conteo")),
    ("minimo", ("minimo", "FIL-020", "9")),
    ("importar", ("importar", "m.csv")),
    ("ot abrir", ("ot", "abrir", "11")),
    ("ot reservar", ("ot", "reservar", "10", "FIL-020", "2")),
    ("ot reservar", ("ot", "reservar", "10", "BUJ-1", "2")),
    ("ot cerrar", ("ot", "cerrar", "10", "--usado", "BUJ-1=2")),
    ("ot cancelar", ("ot", "cancelar", "10")),
]


def test_r23_deshacer_deja_todo_como_estaba_para_cada_operacion(taller):
    taller.ok("agregar", "BUJ-1", "Bujía", "8")
    taller.ok("agregar", "FIL-020", "Filtro", "5")
    taller.archivo("l.csv", "codigo;precio\nBUJ-1;100\nFIL-020;50\n")
    taller.ok("importar", "l.csv")
    taller.ok("minimo", "FIL-020", "2")
    taller.ok("ot", "abrir", "10")
    taller.ok("ot", "reservar", "10", "BUJ-1", "3")
    taller.archivo("m.csv", "codigo;descripcion;precio\nBUJ-1;;120\nNUEVO-2;Otro;7\n")
    antes = taller.tablas()
    for nombre, comando in CASOS:
        taller.ok(*comando)
        assert taller.tablas() != antes, comando
        assert taller.ok("deshacer") == [f"deshecho;{nombre}"], comando
        assert taller.tablas() == antes, comando


def test_r24_deshacer_repetido_va_hacia_atras_hasta_salir_con_3(taller):
    taller.archivo("inventario.csv", "codigo,descripcion,stock\nA,Viejo,2\n")
    taller.ok("agregar", "B", "Nuevo", "1")
    taller.ok("entrada", "A", "3")
    taller.archivo("l.csv", "codigo,precio\nA,10\n")
    taller.ok("importar", "l.csv")
    taller.ok("importar", "l.csv")  # sin cambios: no cuenta
    taller.ok("ot", "abrir", "1")
    assert taller.ok("deshacer") == ["deshecho;ot abrir"]
    assert taller.ok("deshacer") == ["deshecho;importar"]
    assert taller.ok("deshacer") == ["deshecho;entrada"]
    assert taller.ok("deshacer") == ["deshecho;agregar"]
    taller.falla(3, "deshacer")
    assert taller.ok("listar") == ["A;Viejo;2"]
    taller.falla(2, "ot", "ver", "1")


def test_r24_una_operacion_fallida_no_cuenta(taller):
    taller.ok("agregar", "A", "Uno", "2")
    taller("salida", "A", "9")
    assert taller.ok("deshacer") == ["deshecho;agregar"]
    taller.falla(3, "deshacer")


def test_r25_historial_de_deshacer(taller):
    taller.ok("agregar", "BUJ-1", "Bujía", "8")
    taller.ok("agregar", "FIL-020", "Filtro", "5")
    taller.ok("ot", "abrir", "1543")
    taller.ok("ot", "reservar", "1543", "BUJ-1", "4")
    taller.ok("ot", "reservar", "1543", "FIL-020", "1")
    taller.ok("ot", "cerrar", "1543")
    taller.ok("deshacer")
    assert taller.historial() == [
        "1;entrada;BUJ-1;8;8;",
        "2;entrada;FIL-020;5;5;",
        "3;consumo;BUJ-1;-4;4;OT 1543",
        "4;consumo;FIL-020;-1;4;OT 1543",
        "5;deshacer;FIL-020;1;5;deshace 4",
        "6;deshacer;BUJ-1;4;8;deshace 3",
    ]
    assert taller.ok("ot", "ver", "1543") == ["ot;1543;abierta", "BUJ-1;4;0", "FIL-020;1;0"]
    # se deshacen las reservas (sin historial) y luego el agregar que creó FIL-020
    assert taller.ok("deshacer") == ["deshecho;ot reservar"]
    assert taller.ok("deshacer") == ["deshecho;ot reservar"]
    assert taller.ok("deshacer") == ["deshecho;ot abrir"]
    assert taller.ok("deshacer") == ["deshecho;agregar"]
    assert taller.ok("listar") == ["BUJ-1;Bujía;8"]
    assert taller.historial("FIL-020")[-1] == "7;deshacer;FIL-020;-5;0;deshace 2"
    # la numeración sigue
    taller.ok("entrada", "BUJ-1", "1")
    assert taller.historial()[-1] == "8;entrada;BUJ-1;1;9;"
