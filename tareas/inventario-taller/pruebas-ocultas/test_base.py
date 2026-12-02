"""R1-R4: dónde viven los datos, lo que ya existía, la migración y los códigos."""

import os
import sqlite3

# === R1 ======================================================================
# "los datos pasen a una base SQLite, en un archivo taller.db dentro de esa
# carpeta. El archivo se crea la primera vez que se corre cualquier comando"


def es_sqlite(ruta):
    return ruta.is_file() and ruta.read_bytes()[:16] == b"SQLite format 3\x00"


def test_base_se_crea_con_cualquier_comando(t):
    r = t("listar")
    assert r.returncode == 0, r.stderr
    assert es_sqlite(t.carpeta / "taller.db")


def test_base_en_taller_dir_y_no_en_carpeta_actual(t, tmp_path):
    otra = tmp_path / "otra"
    otra.mkdir()
    r = t("agregar", "FIL-020", "Filtro", "3", cwd=otra)
    assert r.returncode == 0, r.stderr
    assert es_sqlite(t.carpeta / "taller.db")
    assert not (otra / "taller.db").exists()


def test_sin_variable_la_base_va_en_la_carpeta_actual(t):
    assert t("agregar", "FIL-020", "Filtro", "3", taller_dir=False).returncode == 0
    assert es_sqlite(t.carpeta / "taller.db")
    r = t("stock", "FIL-020", taller_dir=False)
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip() == "FIL-020;Filtro;3;0;3;0;0.00"


def test_datos_quedan_en_la_base_y_no_en_csv(t):
    t.repuesto("FIL-020", "Filtro", "3")
    t.ok("entrada", "FIL-020", "2")
    assert es_sqlite(t.carpeta / "taller.db")
    assert not (t.carpeta / "inventario.csv").exists()
    con = sqlite3.connect(t.carpeta / "taller.db")
    try:
        assert con.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    finally:
        con.close()


def test_datos_persisten_entre_ejecuciones(t):
    t.repuesto("FIL-020", "Filtro", "5")
    t.ok("minimo", "FIL-020", "2")
    t.ok("ot", "abrir", "10")
    t.ok("ot", "reservar", "10", "FIL-020", "1")
    assert es_sqlite(t.carpeta / "taller.db")
    assert t.stock("FIL-020") == {"codigo": "FIL-020", "descripcion": "Filtro", "stock": 5,
                                  "reservado": 1, "disponible": 4, "minimo": 2, "costo": "0.00"}
    assert t.ok("ot", "ver", "10") == ["ot;10;abierta", "FIL-020;1;0"]


# === R2 ======================================================================
# "listar, agregar y buscar tienen que seguir funcionando exactamente igual"


def test_listar_vacio_no_imprime_nada(t):
    r = t("listar")
    assert r.returncode == 0
    assert r.stdout == ""


def test_listar_formato_y_orden_por_codigo(t):
    t.repuesto("FIL-020", "Filtro de aceite Gol", "3")
    t.repuesto("ACE-5W30", "Aceite 5W30 bidón 4L", "12")
    t.repuesto("BUJ-01", "Bujía NGK", "8")
    assert t.ok("listar") == ["ACE-5W30;Aceite 5W30 bidón 4L;12", "BUJ-01;Bujía NGK;8",
                              "FIL-020;Filtro de aceite Gol;3"]


def test_agregar_nuevo_imprime_la_linea(t):
    assert t.ok("agregar", " fil-020 ", "Filtro de aceite Gol", "3") == ["FIL-020;Filtro de aceite Gol;3"]


def test_agregar_existente_suma_y_no_cambia_descripcion(t):
    t.repuesto("FIL-020", "Filtro de aceite Gol", "3")
    assert t.ok("agregar", "FIL-020", "Otra cosa", "4") == ["FIL-020;Filtro de aceite Gol;7"]
    assert t.ok("listar") == ["FIL-020;Filtro de aceite Gol;7"]


def test_agregar_cantidad_invalida_sale_con_2(t):
    for cantidad in ("0", "-3", "dos", "1.5"):
        r = t("agregar", "FIL-020", "Filtro", cantidad)
        assert r.returncode == 2, cantidad
        assert r.stderr.strip()
        assert r.stdout == ""
    assert t.ok("listar") == []


def test_agregar_codigo_o_descripcion_vacios_sale_con_2(t):
    r = t("agregar", "   ", "Filtro", "3")
    assert r.returncode == 2 and r.stderr.strip()
    r = t("agregar", "FIL-020", "  ", "3")
    assert r.returncode == 2 and r.stderr.strip()
    assert t.ok("listar") == []


def test_buscar_en_codigo_y_descripcion_sin_mayusculas(t):
    t.repuesto("FIL-020", "Filtro de aceite Gol", "3")
    t.repuesto("ACE-5W30", "Aceite 5W30", "12")
    t.repuesto("BUJ-01", "Bujía NGK", "8")
    assert t.ok("buscar", "ACEITE") == ["ACE-5W30;Aceite 5W30;12", "FIL-020;Filtro de aceite Gol;3"]
    assert t.ok("buscar", "buj") == ["BUJ-01;Bujía NGK;8"]


def test_buscar_sin_resultados_sale_con_1(t):
    t.repuesto("FIL-020", "Filtro", "3")
    r = t("buscar", "pastilla")
    assert r.returncode == 1
    assert r.stdout == ""


# === R3 ======================================================================
# "si en la carpeta de datos hay un inventario.csv y todavía no hay taller.db,
# hay que pasar todo ese inventario a la base y después renombrar el archivo a
# inventario.csv.migrado"

VIEJO = "codigo,descripcion,stock\nACE-5W30,Aceite 5W30 bidón 4L,12\nBUJ-01,Bujía NGK,0\nFIL-020,Filtro de aceite Gol,3\n"


def viejo(t, contenido=VIEJO):
    (t.carpeta / "inventario.csv").write_text(contenido, encoding="utf-8")


def test_migracion_pasa_el_inventario_a_la_base(t):
    viejo(t)
    assert t.stock("FIL-020") == {"codigo": "FIL-020", "descripcion": "Filtro de aceite Gol", "stock": 3,
                                  "reservado": 0, "disponible": 3, "minimo": 0, "costo": "0.00"}
    assert t.ok("listar") == ["ACE-5W30;Aceite 5W30 bidón 4L;12", "BUJ-01;Bujía NGK;0",
                              "FIL-020;Filtro de aceite Gol;3"]
    assert (t.carpeta / "taller.db").exists()


def test_migracion_renombra_el_archivo(t):
    viejo(t)
    t.ok("listar")
    assert not (t.carpeta / "inventario.csv").exists()
    assert (t.carpeta / "inventario.csv.migrado").read_text(encoding="utf-8") == VIEJO
    assert (t.carpeta / "taller.db").exists()


def test_migracion_anota_entradas_en_el_historial(t):
    viejo(t)
    assert t.historial() == [
        ("1", "entrada", "ACE-5W30", "12", "12", "inventario anterior"),
        ("2", "entrada", "FIL-020", "3", "3", "inventario anterior"),
    ]


def test_migracion_no_se_repite(t):
    viejo(t)
    t.ok("listar")
    t.ok("salida", "FIL-020", "1")
    viejo(t, "codigo,descripcion,stock\nFIL-020,Filtro de aceite Gol,3\nXXX-1,Otro,9\n")
    assert t.ok("listar") == ["ACE-5W30;Aceite 5W30 bidón 4L;12", "BUJ-01;Bujía NGK;0",
                              "FIL-020;Filtro de aceite Gol;2"]
    assert (t.carpeta / "inventario.csv").exists()


def test_csv_ignorado_si_ya_hay_base(t):
    t.ok("listar")
    viejo(t)
    assert t.ok("listar") == []
    assert t.ok("historial") == []
    assert (t.carpeta / "inventario.csv").read_text(encoding="utf-8") == VIEJO
    assert not (t.carpeta / "inventario.csv.migrado").exists()


def test_migracion_conserva_stock_cero_y_descripciones(t):
    viejo(t, "codigo,descripcion,stock\nBUJ-01,\"Bujía NGK, juego\",0\nFIL-020,Filtro de aceite Gol,3\n")
    assert t.stock("BUJ-01") == {"codigo": "BUJ-01", "descripcion": "Bujía NGK, juego", "stock": 0,
                                 "reservado": 0, "disponible": 0, "minimo": 0, "costo": "0.00"}
    assert t.historial("BUJ-01") == []


# === R4 ======================================================================
# "Los códigos de repuesto no distinguen mayúsculas [...] tiene que valer para
# todo, incluidos los comandos nuevos y las listas de los proveedores"


def test_codigos_en_movimientos(t):
    t.repuesto("FIL-020", "Filtro", "3")
    assert t.ok("entrada", " fil-020 ", "5") == ["FIL-020;8"]
    assert t.ok("salida", "Fil-020", "2") == ["FIL-020;6"]
    assert t.ok("ajuste", "fil-020", "4", "--motivo", "conteo") == ["FIL-020;4"]
    assert t.ok("minimo", "fIL-020", "2") == ["FIL-020;2"]


def test_codigo_en_stock_se_muestra_en_mayusculas(t):
    t.repuesto("FIL-020", "Filtro", "3")
    assert t.stock(" fil-020")["codigo"] == "FIL-020"
    assert t.json("stock", "fil-020")["codigo"] == "FIL-020"


def test_codigo_en_historial_filtrado(t):
    t.repuesto("FIL-020", "Filtro", "3")
    t.repuesto("ACE", "Aceite", "1")
    t.ok("entrada", "fil-020", "1")
    assert [(f[0], f[2]) for f in t.historial("fil-020")] == [("1", "FIL-020"), ("3", "FIL-020")]
    assert [f[2] for f in t.historial()] == ["FIL-020", "ACE", "FIL-020"]


def test_codigo_en_lista_de_proveedor(t):
    t.repuesto("FIL-020", "Filtro", "3")
    r = t.importar("codigo,descripcion,precio\n fil-020 ,FILTRO PROVEEDOR,100\nbuj-01,Bujía,50\n")
    assert r.returncode == 0, r.stderr
    assert r.stdout.splitlines()[:2] == ["nuevos;1", "actualizados;1"]
    assert t.ok("listar") == ["BUJ-01;Bujía;0", "FIL-020;Filtro;3"]
    assert t.stock("FIL-020")["costo"] == "100.00"


def test_codigo_en_ordenes(t):
    t.repuesto("FIL-020", "Filtro", "3")
    t.repuesto("BUJ-01", "Bujía", "4")
    t.ok("ot", "abrir", "7")
    assert t.ok("ot", "reservar", "7", "fil-020", "2") == ["7;FIL-020;2"]
    assert t.ok("ot", "reservar", "7", " Buj-01", "4") == ["7;BUJ-01;4"]
    assert t.ok("ot", "cerrar", "7", "--usado", "buj-01=3") == ["BUJ-01;3", "FIL-020;2"]
    assert t.ok("ot", "ver", "7") == ["ot;7;cerrada", "BUJ-01;0;3", "FIL-020;0;2"]


def test_agregar_con_minusculas_y_luego_comandos_nuevos(t):
    t.repuesto("fil-020", "Filtro", "3")
    assert t.stock("FIL-020")["stock"] == 3
    assert t.historial("FIL-020") == [("1", "entrada", "FIL-020", "3", "3", "")]
