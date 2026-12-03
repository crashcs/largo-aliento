"""Pruebas de los comandos nuevos, por la línea de comandos."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(os.environ.get("REPO_DIR", Path(__file__).resolve().parent.parent))


@pytest.fixture
def t(tmp_path):
    def correr(*args, codigo=0):
        env = dict(os.environ, PYTHONPATH=str(REPO), TALLER_DIR=str(tmp_path))
        r = subprocess.run([sys.executable, "-m", "taller", *map(str, args)], cwd=tmp_path, env=env,
                           capture_output=True, text=True, encoding="utf-8", timeout=60)
        assert r.returncode == codigo, (args, r.returncode, r.stdout, r.stderr)
        if codigo >= 2:
            assert r.stdout == "" and r.stderr.strip()
        return r.stdout.splitlines()
    correr.carpeta = tmp_path
    return correr


def test_base_y_migracion(t):
    (t.carpeta / "inventario.csv").write_text("codigo,descripcion,stock\nFIL-020,Filtro,3\n", encoding="utf-8")
    assert t("stock", "fil-020") == ["FIL-020;Filtro;3;0;3;0;0.00"]
    assert (t.carpeta / "taller.db").exists() and (t.carpeta / "inventario.csv.migrado").exists()
    assert t("historial")[0].endswith(";entrada;FIL-020;3;3;inventario anterior")
    t("deshacer", codigo=3)


def test_movimientos_y_disponible(t):
    t("agregar", "FIL-020", "Filtro", "5")
    t("ot", "abrir", "1")
    t("ot", "reservar", "1", "FIL-020", "3")
    t("salida", "FIL-020", "3", codigo=3)
    assert t("salida", "FIL-020", "2") == ["FIL-020;3"]
    t("ajuste", "FIL-020", "2", "--motivo", "conteo", codigo=3)
    t("ajuste", "FIL-020", "4", "--motivo", "", codigo=2)
    assert t("ajuste", "FIL-020", "4", "--motivo", "conteo") == ["FIL-020;4"]


@pytest.mark.parametrize("texto,centavos", [
    ("1234.50", 123450), ("1234,5", 123450), ("1.234,50", 123450), ("1,234.50", 123450),
    ("$ 1.234,50", 123450), ("$1234", 123400), ("12.000", 1200000), ("abc", None), ("0", None),
])
def test_precios(texto, centavos):
    sys.path.insert(0, str(REPO))
    from taller.listas import interpretar_precio
    assert interpretar_precio(texto) == centavos


def test_importar_resumen_y_rechazos(t):
    t("agregar", "FIL-020", "Filtro", "1")
    lista = t.carpeta / "lista.csv"
    lista.write_bytes("Código;Detalle;Precio\nfil-020;OTRA;100\n\nBUJ-01;;5\nACE;Aceite;x\nAMO;Amortiguador;9\n"
                      .encode("latin-1"))
    assert t("importar", lista, codigo=1) == [
        "nuevos;1", "actualizados;1", "sin_cambios;0", "rechazadas;2",
        "rechazada;4;falta la descripción", "rechazada;5;precio inválido"]
    assert t("stock", "FIL-020") == ["FIL-020;Filtro;1;0;1;0;100.00"]
    assert t("deshacer") == ["deshecho;importar"]
    assert t("listar") == ["FIL-020;Filtro;1"]


def test_orden_cerrar_y_deshacer(t):
    t("agregar", "BUJ-01", "Bujía", "10")
    t("ot", "abrir", "1543")
    t("ot", "reservar", "1543", "BUJ-01", "4")
    assert t("ot", "cerrar", "1543", "--usado", "BUJ-01=3") == ["BUJ-01;3"]
    assert t("ot", "ver", "1543") == ["ot;1543;cerrada", "BUJ-01;0;3"]
    assert t("deshacer") == ["deshecho;ot cerrar"]
    assert t("ot", "ver", "1543") == ["ot;1543;abierta", "BUJ-01;4;0"]
    lineas = [l.split(";") for l in t("historial")]
    assert [(l[2], l[4], l[5], l[6]) for l in lineas] == [
        ("entrada", "10", "10", ""), ("consumo", "-3", "7", "OT 1543"), ("deshacer", "3", "10", "deshace 2")]


def test_reportes(t):
    t("agregar", "FIL-020", "Filtro", "2")
    t("agregar", "ACE", "Aceite", "3")
    t("minimo", "FIL-020", "5")
    lista = t.carpeta / "l.csv"
    lista.write_text('codigo,precio\nFIL-020,"0,99"\nACE,10\n', encoding="utf-8")
    t("importar", lista)
    assert t("reporte", "bajo-stock") == ["FIL-020;Filtro;2;5;3"]
    assert t("reporte", "valorizacion") == ["ACE;Aceite;3;10.00;30.00", "FIL-020;Filtro;2;0.99;1.98",
                                            "TOTAL;31.98"]
    datos = json.loads("\n".join(t("reporte", "valorizacion", "--formato", "json")))
    assert datos["total"] == "31.98"
