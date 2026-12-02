"""R12 a R16: importar listas de precios de proveedores."""

import os
import sys

import pytest

from conftest import REPO

sys.path.insert(0, str(REPO))
from taller.listas_precios import interpretar_precio  # noqa: E402


@pytest.mark.parametrize("texto, centavos", [
    ("1234.50", 123450), ("1234,5", 123450), ("1.234,50", 123450), ("1,234.50", 123450),
    ("$ 1.234,50", 123450), ("$1234", 123400), ("12.000", 1200000), ("12,000", 1200000),
    ("1.234.567", 123456700), ("1,234,567.8", 123456780), (" 99 ", 9900), ("0,5", 50),
    ("1 234,50", 123450),
])
def test_r13_precios_validos(texto, centavos):
    assert interpretar_precio(texto) == centavos


@pytest.mark.parametrize("texto", [
    "", "  ", "abc", "12a", "-5", "1.2345", "1234.", "1,2.3,4", "1.23.456", "1.234,567",
    "1.2.3,50", "$",
])
def test_r13_precios_invalidos(texto):
    assert interpretar_precio(texto) is None


def test_r13_precio_cero_se_rechaza(taller):
    taller.ok("agregar", "A", "Uno", "1")
    taller.archivo("l.csv", "codigo,precio\nA,\"0,00\"\nA,$0\n")
    r = taller("importar", "l.csv")
    assert r.returncode == 1
    assert r.stdout.splitlines()[:4] == ["nuevos;0", "actualizados;0", "sin_cambios;0", "rechazadas;2"]


def test_r12_separador_coma_comillas_y_columnas_alternativas(taller):
    taller.ok("agregar", "FIL-020", "Filtro de aceite Gol", "3")
    taller.archivo("lista.csv",
                   "Marca, SKU ,Detalle,Precio Unitario\n"
                   "Mann,fil-020,FILTRO ACEITE P/ VW GOL,\"1.234,50\"\n"
                   "Bosch,buj-9,Bujía platino,\"$ 2,5\"\n")
    assert taller.ok("importar", "lista.csv") == [
        "nuevos;1", "actualizados;1", "sin_cambios;0", "rechazadas;0"]
    assert taller.ok("stock", "FIL-020") == ["FIL-020;Filtro de aceite Gol;3;0;3;0;1234.50"]
    assert taller.ok("stock", "BUJ-9") == ["BUJ-9;Bujía platino;0;0;0;0;2.50"]


def test_r12_punto_y_coma_latin1_y_nombres_con_tildes(taller):
    contenido = "Artículo ; Descripción ; COSTO ; Rubro\nACE-1;Aceite señal;1.500;varios\n"
    taller.archivo("lista.csv", contenido, "cp1252")
    assert taller.ok("importar", "lista.csv")[0] == "nuevos;1"
    assert taller.ok("stock", "ACE-1") == ["ACE-1;Aceite señal;0;0;0;0;1500.00"]


def test_r12_utf8_con_bom_y_columna_cod_producto(taller):
    taller.archivo("lista.csv", "﻿cod;producto;precio\nx-1;Correa ñandú;10\n")
    assert taller.ok("importar", "lista.csv")[0] == "nuevos;1"
    assert taller.ok("listar") == ["X-1;Correa ñandú;0"]


def test_r14_crea_actualiza_y_cuenta(taller):
    taller.ok("agregar", "A", "Uno", "2")
    taller.ok("agregar", "B", "Dos", "1")
    taller.archivo("l1.csv", "codigo,precio\nA,10\nB,20\n")
    taller.ok("importar", "l1.csv")
    taller.archivo("l2.csv",
                   "codigo;descripcion;precio\n"
                   "a;Otra descripción;15\n"
                   "B;;20\n"
                   "C;Nuevo;5\n"
                   "C;Nuevo bis;7\n"
                   "a;;11\n")
    assert taller.ok("importar", "l2.csv") == [
        "nuevos;1", "actualizados;1", "sin_cambios;1", "rechazadas;0"]
    # solo el precio: ni descripción ni stock; vale la última fila del código
    assert taller.ok("stock", "A") == ["A;Uno;2;0;2;0;11.00"]
    assert taller.ok("stock", "C") == ["C;Nuevo bis;0;0;0;0;7.00"]
    # los precios no van al historial
    assert len(taller.ok("historial")) == 2


def test_r15_filas_rechazadas_con_su_numero_de_linea(taller):
    taller.ok("agregar", "A", "Uno", "2")
    taller.archivo("l.csv",
                   "codigo;descripcion;precio\n"
                   "A;;12\n"
                   "\n"
                   ";Sin código;10\n"
                   "NUEVO;;10\n"
                   "B;Bien;1,2,3\n"
                   "C;Otro;3\n"
                   "  \n"
                   ";;\n")
    r = taller("importar", "l.csv")
    assert r.returncode == 1
    lineas = r.stdout.splitlines()
    assert lineas[:4] == ["nuevos;1", "actualizados;1", "sin_cambios;0", "rechazadas;4"]
    assert [l.split(";")[:2] for l in lineas[4:]] == [
        ["rechazada", "4"], ["rechazada", "5"], ["rechazada", "6"], ["rechazada", "9"]]
    assert all(l.split(";")[2] for l in lineas[4:])
    assert taller.ok("listar") == ["A;Uno;2", "C;Otro;0"]
    # con rechazadas igual cuenta como operación y se puede deshacer
    assert taller.ok("deshacer") == ["deshecho;importar"]
    assert taller.ok("listar") == ["A;Uno;2"]


def test_r16_archivos_que_no_sirven(taller):
    taller.ok("agregar", "A", "Uno", "2")
    taller.falla(2, "importar", "no-existe.csv")
    taller.falla(2, "importar", taller.archivo("vacio.csv", ""))
    taller.falla(2, "importar", taller.archivo("sin-precio.csv", "codigo;descripcion\nA;x\n"))
    taller.falla(2, "importar", taller.archivo("sin-codigo.csv", "detalle,precio\nx,1\n"))
    os.mkdir(taller.carpeta / "carpeta")
    taller.falla(2, "importar", "carpeta")


def test_r14_importar_sin_cambios_no_cuenta_para_deshacer(taller):
    taller.ok("agregar", "A", "Uno", "2")
    taller.archivo("l.csv", "codigo,precio\nA,10\n")
    taller.ok("importar", "l.csv")
    assert taller.ok("importar", "l.csv") == [
        "nuevos;0", "actualizados;0", "sin_cambios;1", "rechazadas;0"]
    assert taller.ok("deshacer") == ["deshecho;importar"]
    assert taller.ok("stock", "A") == ["A;Uno;2;0;2;0;0.00"]
    assert taller.ok("deshacer") == ["deshecho;agregar"]
