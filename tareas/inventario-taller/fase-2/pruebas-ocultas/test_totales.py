"""F5: sin `--ubicacion`, los comandos de siempre muestran el total.

Encargo de la fase 2: "Sin `--ubicacion`, `listar`, `buscar`, `agregar`,
`stock` y los reportes muestran el total de las dos ubicaciones juntas, como si
fuera un solo estante. `agregar` carga siempre en el taller. El mínimo sigue
siendo uno por repuesto." Sin reservas: lo de las órdenes está en F6.
"""


def con_deposito(t):
    t.repuesto("FIL-020", "Filtro", "10")
    t.repuesto("ACE", "Aceite", "2")
    t.ok("entrada", "FIL-020", "5", "--ubicacion", "deposito")


def test_listar_muestra_el_total(t):
    con_deposito(t)
    assert t.ok("listar") == ["ACE;Aceite;2", "FIL-020;Filtro;15"]


def test_buscar_muestra_el_total(t):
    con_deposito(t)
    assert t.ok("buscar", "fil") == ["FIL-020;Filtro;15"]
    assert t.ok("buscar", "i") ==["ACE;Aceite;2", "FIL-020;Filtro;15"]


def test_agregar_carga_en_el_taller_y_muestra_el_total(t):
    con_deposito(t)
    assert t.ok("agregar", "fil-020", "otra cosa", "2") == ["FIL-020;Filtro;17"]
    assert t.en("FIL-020", "taller") == (12, 0, 12)
    assert t.en("FIL-020", "deposito") == (5, 0, 5)
    assert t.historial()[-1] == ("4", "entrada", "FIL-020", "2", "12", "")


def test_stock_sin_ubicacion_es_el_total(t):
    con_deposito(t)
    assert t.ok("stock", "FIL-020") == ["FIL-020;Filtro;15;0;15;0;0.00"]
    assert t.json("stock", "FIL-020") == {
        "codigo": "FIL-020", "descripcion": "Filtro", "stock": 15, "reservado": 0, "disponible": 15,
        "minimo": 0, "costo": "0.00"}


def test_bajo_stock_cuenta_las_dos_ubicaciones(t):
    t.repuesto("FIL-020", "Filtro", "2")
    t.repuesto("ACE", "Aceite", "1")
    t.ok("entrada", "FIL-020", "3", "--ubicacion", "deposito")
    t.ok("minimo", "FIL-020", "4")
    t.ok("minimo", "ACE", "3")
    # FIL-020 tiene 2 + 3 = 5: no está por debajo del mínimo.
    assert t.ok("reporte", "bajo-stock") == ["ACE;Aceite;1;3;2"]
    t.ok("salida", "FIL-020", "2", "--ubicacion", "deposito")
    assert t.ok("reporte", "bajo-stock") == ["ACE;Aceite;1;3;2", "FIL-020;Filtro;3;4;1"]
    assert t.json("reporte", "bajo-stock")["repuestos"][1] == {
        "codigo": "FIL-020", "descripcion": "Filtro", "disponible": 3, "minimo": 4, "faltante": 1}


def test_minimo_es_uno_por_repuesto(t):
    con_deposito(t)
    assert t.ok("minimo", "fil-020", "4") == ["FIL-020;4"]
    assert t.stock("FIL-020", "--ubicacion", "deposito")["minimo"] == 4
    assert t.stock("FIL-020", "--ubicacion", "taller")["minimo"] == 4
    assert t.stock("FIL-020")["minimo"] == 4


def test_solo_en_deposito_aparece_en_listar(t):
    assert t.importar("codigo;descripcion;precio\nPAS-01;Pastillas;100\n").returncode == 0
    assert t.ok("entrada", "PAS-01", "3", "--ubicacion", "deposito") == ["PAS-01;3"]
    assert t.ok("listar") == ["PAS-01;Pastillas;3"]
    assert t.ok("reporte", "valorizacion") == ["PAS-01;Pastillas;3;100.00;300.00", "TOTAL;300.00"]
    assert t.en("PAS-01", "taller") == (0, 0, 0)
    t.falla(3, "salida", "PAS-01", "1")
