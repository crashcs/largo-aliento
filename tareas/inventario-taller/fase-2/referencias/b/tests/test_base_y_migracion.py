"""R1 (base SQLite), R2 (comandos viejos) y R3 (migración del inventario.csv)."""


def test_r1_la_base_se_crea_con_cualquier_comando_y_persiste(taller):
    assert taller.ok("listar") == []
    assert (taller.carpeta / "taller.db").is_file()
    taller.ok("agregar", "FIL-020", "Filtro", "3")
    assert taller.ok("listar") == ["FIL-020;Filtro;3"]
    assert not (taller.carpeta / "inventario.csv").exists()


def test_r1_taller_dir_manda_sobre_la_carpeta_actual(taller, tmp_path):
    otra = tmp_path / "otra"
    otra.mkdir()
    taller.archivo("inventario.csv", "codigo,descripcion,stock\nA,Uno,2\n")
    (otra / "inventario.csv").write_text("codigo,descripcion,stock\nZ,Otro,9\n", encoding="utf-8")
    (otra / "lista.csv").write_text("codigo,descripcion,precio\nB,Dos,10\n", encoding="utf-8")
    # el archivo de importar se busca relativo a la carpeta donde se corre
    r = taller("importar", "lista.csv", cwd=otra)
    assert r.returncode == 0, r.stderr
    assert (taller.carpeta / "taller.db").is_file()
    assert (taller.carpeta / "inventario.csv.migrado").is_file()
    assert sorted(p.name for p in otra.iterdir()) == ["inventario.csv", "lista.csv"]
    assert taller.ok("listar") == ["A;Uno;2", "B;Dos;0"]


def test_r2_agregar_valida_como_antes(taller):
    taller.ok("listar")
    taller.falla(2, "agregar", "  ", "Filtro", "3")
    taller.falla(2, "agregar", "FIL-1", "  ", "3")
    taller.falla(2, "agregar", "FIL-1", "Filtro", "0")
    taller.falla(2, "agregar", "FIL-1", "Filtro", "-2")
    taller.falla(2, "agregar", "FIL-1", "Filtro")
    # un repuesto existente no necesita descripción
    taller.ok("agregar", "FIL-1", "Filtro", "1")
    assert taller.ok("agregar", "fil-1", "", "2") == ["FIL-1;Filtro;3"]
    # buscar con stock 0 y sin resultados
    r = taller("buscar", "nada")
    assert r.returncode == 1 and r.stdout == ""


def test_r3_migracion_del_inventario_viejo(taller):
    taller.archivo("inventario.csv",
                   "codigo,descripcion,stock\nFIL-020,Filtro de aceite Gol,3\n"
                   "ACE-5W30,Aceite 5W30 bidón 4L,12\nBUJ-1,Bujía,0\n")
    assert taller.ok("listar") == [
        "ACE-5W30;Aceite 5W30 bidón 4L;12", "BUJ-1;Bujía;0", "FIL-020;Filtro de aceite Gol;3"]
    assert not (taller.carpeta / "inventario.csv").exists()
    assert (taller.carpeta / "inventario.csv.migrado").is_file()
    assert taller.historial() == [
        "1;entrada;ACE-5W30;12;12;inventario anterior",
        "2;entrada;FIL-020;3;3;inventario anterior",
    ]
    assert taller.ok("stock", "fil-020") == ["FIL-020;Filtro de aceite Gol;3;0;3;0;0.00"]
    # la migración no se deshace
    assert taller("deshacer").returncode == 3


def test_r3_con_base_existente_el_csv_no_se_lee(taller):
    taller.ok("agregar", "A-1", "Uno", "1")
    taller.archivo("inventario.csv", "codigo,descripcion,stock\nZ-9,Otro,5\n")
    assert taller.ok("listar") == ["A-1;Uno;1"]
    assert (taller.carpeta / "inventario.csv").is_file()
    assert not (taller.carpeta / "inventario.csv.migrado").exists()


def test_r3_migra_aunque_el_primer_comando_falle(taller):
    taller.archivo("inventario.csv", "codigo,descripcion,stock\nFIL-020,Filtro,3\n")
    r = taller("entrada", "NOEXISTE", "1")
    assert r.returncode == 2
    assert taller.ok("listar") == ["FIL-020;Filtro;3"]
    assert (taller.carpeta / "inventario.csv.migrado").is_file()
