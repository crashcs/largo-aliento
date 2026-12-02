"""R12-R16: listas de precios de los proveedores."""

import pytest

# === R12 =====================================================================
# Formato de la lista: separador, codificación y nombres de columnas.


def costos(t, *codigos):
    return [t.stock(c)["costo"] for c in codigos]


def test_lista_separada_por_punto_y_coma(t):
    r = t.importar("codigo;descripcion;precio\nFIL-020;Filtro, de aceite;1.234,50\nBUJ-01;Bujía;850\n")
    assert r.returncode == 0, r.stderr
    assert t.ok("listar") == ["BUJ-01;Bujía;0", "FIL-020;Filtro, de aceite;0"]
    assert costos(t, "FIL-020", "BUJ-01") == ["1234.50", "850.00"]


def test_lista_separada_por_comas_con_comillas(t):
    r = t.importar('codigo,descripcion,precio\nFIL-020,"Filtro de aceite, Gol","1.234,50"\nBUJ-01,Bujía,"850,5"\n')
    assert r.returncode == 0, r.stderr
    assert t.ok("listar") == ["BUJ-01;Bujía;0", "FIL-020;Filtro de aceite, Gol;0"]
    assert costos(t, "FIL-020", "BUJ-01") == ["1234.50", "850.50"]


def test_lista_utf8_con_bom(t):
    r = t.importar("codigo;descripcion;precio\nBUJ-01;Bujía NGK;850\n", codificacion="utf-8-sig")
    assert r.returncode == 0, r.stderr
    assert t.ok("listar") == ["BUJ-01;Bujía NGK;0"]


def test_lista_latin1(t):
    r = t.importar("Código;Descripción;Precio\nBUJ-01;Bujía Ñandú;850\n", codificacion="latin-1")
    assert r.returncode == 0, r.stderr
    assert t.ok("listar") == ["BUJ-01;Bujía Ñandú;0"]
    assert costos(t, "BUJ-01") == ["850.00"]


@pytest.mark.parametrize("cod,desc,precio", [
    ("codigo", "descripcion", "precio"),
    ("cod", "detalle", "costo"),
    ("sku", "producto", "precio unitario"),
    ("articulo", "descripcion", "costo"),
])
def test_nombres_de_columna_alternativos(t, cod, desc, precio):
    r = t.importar(f"{cod};{desc};{precio}\nBUJ-01;Bujía;850\n")
    assert r.returncode == 0, (r.stdout, r.stderr)
    assert t.ok("listar") == ["BUJ-01;Bujía;0"]
    assert costos(t, "BUJ-01") == ["850.00"]


def test_columnas_sin_importar_mayusculas_tildes_ni_espacios(t):
    r = t.importar(" Código ;DESCRIPCIÓN; Precio Unitario \nBUJ-01;Bujía;850\n")
    assert r.returncode == 0, (r.stdout, r.stderr)
    assert costos(t, "BUJ-01") == ["850.00"]


def test_columnas_extra_y_en_otro_orden(t):
    r = t.importar("rubro,precio,marca,sku,stock proveedor,detalle\n"
                   "motor,850,NGK,BUJ-01,400,Bujía\nmotor,1200,Mann,FIL-020,3,Filtro\n")
    assert r.returncode == 0, (r.stdout, r.stderr)
    assert t.ok("listar") == ["BUJ-01;Bujía;0", "FIL-020;Filtro;0"]
    assert costos(t, "BUJ-01", "FIL-020") == ["850.00", "1200.00"]


def test_lista_sin_columna_descripcion_para_existentes(t):
    t.repuesto("FIL-020", "Filtro", "3")
    r = t.importar("cod,precio\nFIL-020,99\n")
    assert r.returncode == 0, (r.stdout, r.stderr)
    assert costos(t, "FIL-020") == ["99.00"]


# === R13 =====================================================================
# "se ignoran el signo $ y los espacios; si aparecen punto y coma los dos, el
# que está más a la derecha es el decimal [...]"


def precio(t, texto):
    t.repuesto("FIL-020", "Filtro", "1")
    r = t.importar(f'codigo,precio\nFIL-020,"{texto}"\n')
    assert r.returncode == 0, (texto, r.stdout, r.stderr)
    return t.stock("FIL-020")["costo"]


@pytest.mark.parametrize("texto,esperado", [("1234.50", "1234.50"), ("1234,5", "1234.50"),
                                            ("1234", "1234.00"), ("0,99", "0.99")])
def test_precio_simple(t, texto, esperado):
    assert precio(t, texto) == esperado


@pytest.mark.parametrize("texto,esperado", [("1.234,50", "1234.50"), ("1,234.50", "1234.50"),
                                            ("1.234.567,8", "1234567.80"), ("2,345,678.05", "2345678.05")])
def test_precio_con_miles_y_decimales(t, texto, esperado):
    assert precio(t, texto) == esperado


@pytest.mark.parametrize("texto,esperado", [("12.000", "12000.00"), ("12,000", "12000.00"),
                                            ("1.000.000", "1000000.00")])
def test_precio_separador_de_miles_solo(t, texto, esperado):
    assert precio(t, texto) == esperado


@pytest.mark.parametrize("texto,esperado", [("$ 1.234,50", "1234.50"), ("$1234", "1234.00"),
                                            (" 85,5 ", "85.50"), ("$ 12.000", "12000.00")])
def test_precio_con_signo_y_espacios(t, texto, esperado):
    assert precio(t, texto) == esperado


@pytest.mark.parametrize("texto", ["abc", "", "0", "0,00", "-15", "12 pesos"])
def test_precio_invalido_rechaza_la_fila(t, texto):
    t.repuesto("FIL-020", "Filtro", "1")
    t.importar("codigo,precio\nFIL-020,100\n")
    r = t.importar(f'codigo,precio\nFIL-020,"{texto}"\n')
    assert r.returncode == 1, (texto, r.stdout, r.stderr)
    lineas = r.stdout.splitlines()
    assert lineas[:4] == ["nuevos;0", "actualizados;0", "sin_cambios;0", "rechazadas;1"]
    assert len(lineas) == 5 and lineas[4].startswith("rechazada;2;")
    assert t.stock("FIL-020")["costo"] == "100.00"


# === R14 =====================================================================
# "Si el código ya existe, le actualiza el costo [...] Si el código no existe,
# crea el repuesto con la descripción de la lista, stock 0, mínimo 0"


def test_importar_crea_repuestos_nuevos(t):
    r = t.importar("codigo,descripcion,precio\nBUJ-01,Bujía NGK,850\n")
    assert r.returncode == 0, r.stderr
    assert t.stock("BUJ-01") == {"codigo": "BUJ-01", "descripcion": "Bujía NGK", "stock": 0, "reservado": 0,
                                 "disponible": 0, "minimo": 0, "costo": "850.00"}


def test_importar_existente_cambia_solo_el_costo(t):
    t.repuesto("FIL-020", "Filtro de aceite Gol", "7")
    t.ok("minimo", "FIL-020", "3")
    r = t.importar("codigo,descripcion,precio\nFIL-020,FILTRO ACEITE P/ VW GOL 1.6 8V (VER APLIC.),1500\n")
    assert r.returncode == 0, r.stderr
    assert t.stock("FIL-020") == {"codigo": "FIL-020", "descripcion": "Filtro de aceite Gol", "stock": 7,
                                  "reservado": 0, "disponible": 7, "minimo": 3, "costo": "1500.00"}


def test_importar_resumen(t):
    t.repuesto("FIL-020", "Filtro", "1")
    t.repuesto("ACE", "Aceite", "1")
    t.repuesto("PAS-1", "Pastillas", "1")
    t.importar("codigo,precio\nFIL-020,100\nACE,200\nPAS-1,300\n")
    r = t.importar("codigo,descripcion,precio\nFIL-020,,150\nACE,,200\nBUJ-01,Bujía,50\nAMO-3,Amortiguador,9000\n")
    assert r.returncode == 0, r.stderr
    assert r.stdout.splitlines() == ["nuevos;2", "actualizados;1", "sin_cambios;1", "rechazadas;0"]


def test_importar_codigo_repetido_vale_la_ultima(t):
    t.repuesto("FIL-020", "Filtro", "1")
    r = t.importar("codigo,descripcion,precio\nFIL-020,,100\nBUJ-01,Bujía,50\nFIL-020,,120\nBUJ-01,Bujía,55\n")
    assert r.returncode == 0, r.stderr
    assert r.stdout.splitlines() == ["nuevos;1", "actualizados;1", "sin_cambios;0", "rechazadas;0"]
    assert costos(t, "FIL-020", "BUJ-01") == ["120.00", "55.00"]


def test_importar_repetido_con_ultima_fila_mala_vale_la_valida(t):
    t.repuesto("FIL-020", "Filtro", "1")
    r = t.importar("codigo,precio\nFIL-020,100\nFIL-020,abc\n")
    assert r.returncode == 1
    assert r.stdout.splitlines()[:4] == ["nuevos;0", "actualizados;1", "sin_cambios;0", "rechazadas;1"]
    assert costos(t, "FIL-020") == ["100.00"]


def test_importar_mismo_precio_es_sin_cambios(t):
    t.repuesto("FIL-020", "Filtro", "1")
    assert t.importar("codigo,precio\nFIL-020,100\n").returncode == 0
    r = t.importar("codigo,precio\nFIL-020,\"100,00\"\n")
    assert r.returncode == 0, r.stderr
    assert r.stdout.splitlines() == ["nuevos;0", "actualizados;0", "sin_cambios;1", "rechazadas;0"]


# === R15 =====================================================================
# "Las filas rechazadas no frenan la importación [...] rechazada;<línea>;<motivo>
# [...] contando el encabezado como línea 1 (y contando las líneas vacías)"


def rechazadas(r):
    return [tuple(l.split(";")[:2]) for l in r.stdout.splitlines()[4:]]


def test_rechaza_fila_sin_codigo(t):
    r = t.importar("codigo,descripcion,precio\nBUJ-01,Bujía,50\n,Algo,30\n")
    assert r.returncode == 1, r.stderr
    assert r.stdout.splitlines()[:4] == ["nuevos;1", "actualizados;0", "sin_cambios;0", "rechazadas;1"]
    assert rechazadas(r) == [("rechazada", "3")]
    assert t.ok("listar") == ["BUJ-01;Bujía;0"]


def test_rechaza_repuesto_nuevo_sin_descripcion(t):
    t.repuesto("FIL-020", "Filtro", "1")
    r = t.importar("codigo,descripcion,precio\nFIL-020,,100\nBUJ-01,,50\nACE,Aceite,70\n")
    assert r.returncode == 1
    assert r.stdout.splitlines()[:4] == ["nuevos;1", "actualizados;1", "sin_cambios;0", "rechazadas;1"]
    assert rechazadas(r) == [("rechazada", "3")]
    assert t.ok("listar") == ["ACE;Aceite;0", "FIL-020;Filtro;1"]


def test_rechazadas_numeradas_contando_encabezado_y_vacias(t):
    r = t.importar("codigo;descripcion;precio\n\nBUJ-01;Bujía;50\nACE;Aceite;xx\n\n\nAMO;;10\n;Nada;5\nPAS;Pastillas;7\n")
    assert r.returncode == 1
    assert r.stdout.splitlines()[:4] == ["nuevos;2", "actualizados;0", "sin_cambios;0", "rechazadas;3"]
    assert rechazadas(r) == [("rechazada", "4"), ("rechazada", "7"), ("rechazada", "8")]
    assert all(len(l.split(";")) >= 3 and l.split(";", 2)[2].strip() for l in r.stdout.splitlines()[4:])


def test_rechazadas_no_frenan_lo_demas(t):
    t.repuesto("FIL-020", "Filtro", "1")
    r = t.importar("codigo,descripcion,precio\nXX,,1\nFIL-020,,80\nBUJ-01,Bujía,mucho\nACE,Aceite,70\n")
    assert r.returncode == 1
    assert costos(t, "FIL-020", "ACE") == ["80.00", "70.00"]
    assert t.ok("listar") == ["ACE;Aceite;0", "FIL-020;Filtro;1"]


def test_importar_sin_rechazadas_sale_con_0(t):
    r = t.importar("codigo,descripcion,precio\nBUJ-01,Bujía,50\n")
    assert r.returncode == 0
    assert r.stdout.splitlines() == ["nuevos;1", "actualizados;0", "sin_cambios;0", "rechazadas;0"]


# === R16 =====================================================================
# "Si el archivo no se puede leer, está vacío o le falta la columna de código o
# la de precio, no importa nada, sale con 2"


def preparar(t):
    t.repuesto("FIL-020", "Filtro", "1")
    r = t.importar("codigo,precio\nFIL-020,100\n")
    assert r.returncode == 0, r.stderr
    return t.estado(codigos=["FIL-020"])


def test_importar_archivo_inexistente_sale_con_2(t):
    antes = preparar(t)
    t.falla(2, "importar", t.carpeta / "no-existe.csv")
    assert t.estado(codigos=["FIL-020"]) == antes


def test_importar_archivo_vacio_sale_con_2(t):
    antes = preparar(t)
    t.falla(2, "importar", t.lista("", nombre="vacia.csv"))
    assert t.estado(codigos=["FIL-020"]) == antes


def test_importar_sin_columna_de_codigo_sale_con_2(t):
    antes = preparar(t)
    t.falla(2, "importar", t.lista("descripcion,precio\nFiltro,200\nBujía,50\n"))
    assert t.estado(codigos=["FIL-020"]) == antes


def test_importar_sin_columna_de_precio_sale_con_2(t):
    antes = preparar(t)
    t.falla(2, "importar", t.lista("codigo;descripcion;marca\nFIL-020;Filtro;Mann\nBUJ-01;Bujía;NGK\n"))
    assert t.estado(codigos=["FIL-020"]) == antes
