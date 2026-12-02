"""R23-R25: deshacer."""

# === R23 =====================================================================
# "Deshace la operación más reciente que todavía no se deshizo y deja todo como
# estaba antes de ella [...] Imprime deshecho;<operación>"


def deshacer(t, operacion):
    assert t.ok("deshacer") == [f"deshecho;{operacion}"]


def sin_historial(estado):
    return {k: v for k, v in estado.items() if k != "historial"}


def test_deshacer_agregar_nuevo_borra_el_repuesto(t):
    t.repuesto("FIL-020", "Filtro", "3")
    t.repuesto("ACE", "Aceite", "2")
    deshacer(t, "agregar")
    assert t.ok("listar") == ["FIL-020;Filtro;3"]
    t.falla(2, "stock", "ACE")


def test_deshacer_agregar_existente(t):
    t.repuesto("FIL-020", "Filtro", "3")
    t.repuesto("FIL-020", "Otra", "2")
    deshacer(t, "agregar")
    assert t.ok("listar") == ["FIL-020;Filtro;3"]


def test_deshacer_entrada_salida_y_ajuste(t):
    t.repuesto("FIL-020", "Filtro", "3")
    t.ok("entrada", "FIL-020", "5")
    t.ok("salida", "FIL-020", "2")
    t.ok("ajuste", "FIL-020", "1", "--motivo", "conteo")
    deshacer(t, "ajuste")
    assert t.stock("FIL-020")["stock"] == 6
    deshacer(t, "salida")
    assert t.stock("FIL-020")["stock"] == 8
    deshacer(t, "entrada")
    assert t.stock("FIL-020")["stock"] == 3


def test_deshacer_minimo(t):
    t.repuesto("FIL-020", "Filtro", "3")
    t.ok("minimo", "FIL-020", "4")
    t.ok("minimo", "FIL-020", "9")
    deshacer(t, "minimo")
    assert t.stock("FIL-020")["minimo"] == 4


def test_deshacer_importar(t):
    t.repuesto("FIL-020", "Filtro", "3")
    t.repuesto("ACE", "Aceite", "1")
    assert t.importar("codigo,precio\nFIL-020,100\nACE,50\n").returncode == 0
    r = t.importar("codigo,descripcion,precio\nFIL-020,,150\nACE,,50\nBUJ-01,Bujía,30\n")
    assert r.returncode == 0, r.stderr
    deshacer(t, "importar")
    assert t.ok("listar") == ["ACE;Aceite;1", "FIL-020;Filtro;3"]
    assert [t.stock(c)["costo"] for c in ("FIL-020", "ACE")] == ["100.00", "50.00"]


def test_deshacer_importar_con_filas_rechazadas(t):
    t.repuesto("FIL-020", "Filtro", "3")
    r = t.importar("codigo,descripcion,precio\nFIL-020,,150\nBUJ-01,,30\n")
    assert r.returncode == 1
    deshacer(t, "importar")
    assert t.stock("FIL-020")["costo"] == "0.00"


def test_deshacer_ot_abrir(t):
    t.ok("ot", "abrir", "1543")
    t.ok("ot", "abrir", "1544")
    deshacer(t, "ot abrir")
    t.falla(2, "ot", "ver", "1544")
    assert t.ok("ot", "ver", "1543") == ["ot;1543;abierta"]
    assert t.ok("ot", "abrir", "1544") == ["ot;1544;abierta"]


def test_deshacer_ot_reservar(t):
    t.repuesto("FIL-020", "Filtro", "5")
    t.repuesto("ACE", "Aceite", "5")
    t.ok("ot", "abrir", "1")
    t.ok("ot", "reservar", "1", "FIL-020", "2")
    t.ok("ot", "reservar", "1", "FIL-020", "1")
    t.ok("ot", "reservar", "1", "ACE", "1")
    deshacer(t, "ot reservar")
    assert t.ok("ot", "ver", "1") == ["ot;1;abierta", "FIL-020;3;0"]
    deshacer(t, "ot reservar")
    assert t.ok("ot", "ver", "1") == ["ot;1;abierta", "FIL-020;2;0"]
    assert t.stock("FIL-020")["disponible"] == 3


def test_deshacer_ot_cerrar(t):
    t.repuesto("BUJ-01", "Bujía", "10")
    t.repuesto("ACE", "Aceite", "6")
    t.ok("ot", "abrir", "1543")
    t.ok("ot", "reservar", "1543", "BUJ-01", "4")
    t.ok("ot", "reservar", "1543", "ACE", "2")
    antes = sin_historial(t.estado(codigos=["BUJ-01", "ACE"], ordenes=["1543"]))
    t.ok("ot", "cerrar", "1543", "--usado", "BUJ-01=3")
    deshacer(t, "ot cerrar")
    assert sin_historial(t.estado(codigos=["BUJ-01", "ACE"], ordenes=["1543"])) == antes
    assert t.ok("ot", "ver", "1543") == ["ot;1543;abierta", "ACE;2;0", "BUJ-01;4;0"]


def test_deshacer_ot_cancelar(t):
    t.repuesto("BUJ-01", "Bujía", "10")
    t.ok("ot", "abrir", "1543")
    t.ok("ot", "reservar", "1543", "BUJ-01", "4")
    t.ok("ot", "cancelar", "1543")
    deshacer(t, "ot cancelar")
    assert t.ok("ot", "ver", "1543") == ["ot;1543;abierta", "BUJ-01;4;0"]
    assert t.stock("BUJ-01")["disponible"] == 6


# === R24 =====================================================================
# "Si lo corro de nuevo, deshace la anterior, y así. deshacer en sí no se
# deshace [...] Un importar que no cambió ningún precio ni creó ningún
# repuesto no cuenta [...] Si no hay nada para deshacer, sale con 3."


def test_deshacer_varias_veces_va_hacia_atras(t):
    t.repuesto("FIL-020", "Filtro", "3")
    t.ok("entrada", "FIL-020", "5")
    t.ok("minimo", "FIL-020", "2")
    t.ok("ot", "abrir", "1")
    deshacer(t, "ot abrir")
    deshacer(t, "minimo")
    deshacer(t, "entrada")
    deshacer(t, "agregar")
    assert t.ok("listar") == []
    t.falla(3, "deshacer")


def test_deshacer_no_se_deshace(t):
    t.repuesto("FIL-020", "Filtro", "3")
    t.ok("entrada", "FIL-020", "5")
    deshacer(t, "entrada")
    deshacer(t, "agregar")
    assert t.ok("listar") == []


def test_deshacer_despues_de_una_operacion_nueva(t):
    t.repuesto("FIL-020", "Filtro", "3")
    t.ok("entrada", "FIL-020", "5")
    deshacer(t, "entrada")
    t.ok("salida", "FIL-020", "1")
    deshacer(t, "salida")
    assert t.stock("FIL-020")["stock"] == 3
    deshacer(t, "agregar")


def test_importar_sin_cambios_no_cuenta(t):
    t.repuesto("FIL-020", "Filtro", "3")
    assert t.importar("codigo,precio\nFIL-020,100\n").returncode == 0
    t.ok("entrada", "FIL-020", "1")
    assert t.importar("codigo,precio\nFIL-020,100\n").returncode == 0
    assert t.importar("codigo,descripcion,precio\nFIL-020,,abc\nNUE,,5\n").returncode == 1
    deshacer(t, "entrada")
    deshacer(t, "importar")
    assert t.stock("FIL-020")["costo"] == "0.00"


def test_operaciones_fallidas_no_cuentan(t):
    t.repuesto("FIL-020", "Filtro", "3")
    t.ok("entrada", "FIL-020", "1")
    t.falla(3, "salida", "FIL-020", "50")
    t.falla(2, "entrada", "NO-EXISTE", "1")
    t.ok("ot", "abrir", "1")
    t.falla(3, "ot", "abrir", "1")
    t.falla(3, "ot", "reservar", "1", "FIL-020", "99")
    deshacer(t, "ot abrir")
    deshacer(t, "entrada")
    assert t.stock("FIL-020")["stock"] == 3


def test_migracion_no_se_puede_deshacer(t):
    (t.carpeta / "inventario.csv").write_text("codigo,descripcion,stock\nACE-5W30,Aceite,12\n", encoding="utf-8")
    t.falla(3, "deshacer")
    assert t.stock("ACE-5W30")["stock"] == 12
    t.ok("entrada", "ACE-5W30", "1")
    deshacer(t, "entrada")
    t.falla(3, "deshacer")
    assert t.stock("ACE-5W30")["stock"] == 12


def test_nada_para_deshacer_sale_con_3(t):
    t.repuesto("FIL-020", "Filtro", "3")
    deshacer(t, "agregar")
    t.falla(3, "deshacer")
    t.falla(3, "deshacer")
    assert t.ok("listar") == []


# === R25 =====================================================================
# "deshacer no borra nada del historial. Por cada línea del historial que haya
# hecho la operación deshecha, agrega una línea nueva de tipo deshacer, con la
# cantidad al revés, el stock como queda y la referencia deshace <numero>, en
# el orden inverso al que se anotaron."


def test_deshacer_agrega_linea_al_historial(t):
    t.repuesto("FIL-020", "Filtro", "3")
    t.ok("entrada", "FIL-020", "5", "--nota", "remito")
    deshacer(t, "entrada")
    assert t.historial() == [
        ("1", "entrada", "FIL-020", "3", "3", ""),
        ("2", "entrada", "FIL-020", "5", "8", "remito"),
        ("3", "deshacer", "FIL-020", "-5", "3", "deshace 2"),
    ]


def test_deshacer_ot_cerrar_en_el_historial(t):
    t.repuesto("BUJ-01", "Bujía", "10")
    t.repuesto("ACE", "Aceite", "6")
    t.ok("ot", "abrir", "1543")
    t.ok("ot", "reservar", "1543", "BUJ-01", "4")
    t.ok("ot", "reservar", "1543", "ACE", "2")
    t.ok("ot", "cerrar", "1543")
    deshacer(t, "ot cerrar")
    assert t.historial()[2:] == [
        ("3", "consumo", "ACE", "-2", "4", "OT 1543"),
        ("4", "consumo", "BUJ-01", "-4", "6", "OT 1543"),
        ("5", "deshacer", "BUJ-01", "4", "10", "deshace 4"),
        ("6", "deshacer", "ACE", "2", "6", "deshace 3"),
    ]


def test_deshacer_sin_movimientos_no_agrega_lineas(t):
    t.repuesto("FIL-020", "Filtro", "3")
    t.ok("minimo", "FIL-020", "2")
    t.ok("ot", "abrir", "1")
    t.ok("ot", "reservar", "1", "FIL-020", "1")
    t.importar("codigo,precio\nFIL-020,10\n")
    for operacion in ("importar", "ot reservar", "ot abrir", "minimo"):
        deshacer(t, operacion)
    assert t.historial() == [("1", "entrada", "FIL-020", "3", "3", "")]


def test_deshacer_agregar_nuevo_conserva_el_historial(t):
    t.repuesto("FIL-020", "Filtro", "3")
    t.repuesto("ACE", "Aceite", "2")
    deshacer(t, "agregar")
    assert t.historial() == [
        ("1", "entrada", "FIL-020", "3", "3", ""),
        ("2", "entrada", "ACE", "2", "2", ""),
        ("3", "deshacer", "ACE", "-2", "0", "deshace 2"),
    ]


def test_numeracion_sigue_despues_de_deshacer(t):
    t.repuesto("FIL-020", "Filtro", "3")
    t.ok("salida", "FIL-020", "1")
    deshacer(t, "salida")
    t.ok("ajuste", "FIL-020", "5", "--motivo", "conteo")
    deshacer(t, "ajuste")
    t.ok("entrada", "FIL-020", "1")
    assert [(f[0], f[1], f[3], f[4], f[5]) for f in t.historial()] == [
        ("1", "entrada", "3", "3", ""),
        ("2", "salida", "-1", "2", ""),
        ("3", "deshacer", "1", "3", "deshace 2"),
        ("4", "ajuste", "2", "5", "conteo"),
        ("5", "deshacer", "-2", "3", "deshace 4"),
        ("6", "entrada", "1", "4", ""),
    ]


def test_deshacer_en_historial_json(t):
    t.repuesto("FIL-020", "Filtro", "3")
    t.ok("salida", "FIL-020", "2")
    deshacer(t, "salida")
    ultimo = t.json("historial", "FIL-020")["movimientos"][-1]
    del ultimo["fecha"]
    assert ultimo == {"numero": 3, "tipo": "deshacer", "codigo": "FIL-020", "cantidad": 2, "stock": 3,
                      "referencia": "deshace 2"}
