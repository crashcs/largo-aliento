"""Pruebas de los comandos que ya existían: listar, agregar y buscar.

Corren el programa como se usa en el taller: parado en la carpeta de los
datos, con el código en el PYTHONPATH.
"""

import os
import subprocess
import sys
from pathlib import Path

REPO = Path(os.environ.get("REPO_DIR", Path(__file__).resolve().parent.parent))


def correr(carpeta, *args, con_variable=True):
    env = dict(os.environ)
    env["PYTHONPATH"] = str(REPO)
    if con_variable:
        env["TALLER_DIR"] = str(carpeta)
    else:
        env.pop("TALLER_DIR", None)
    return subprocess.run(
        [sys.executable, "-m", "taller", *args],
        cwd=carpeta, env=env, capture_output=True, text=True, encoding="utf-8", timeout=60,
    )


def test_agregar_y_listar_ordenado_por_codigo(tmp_path):
    assert correr(tmp_path, "agregar", "fil-020", "Filtro de aceite Gol", "3").returncode == 0
    assert correr(tmp_path, "agregar", "ACE-5W30", "Aceite 5W30 bidón 4L", "12").returncode == 0
    r = correr(tmp_path, "listar")
    assert r.returncode == 0, r.stderr
    assert r.stdout.splitlines() == ["ACE-5W30;Aceite 5W30 bidón 4L;12", "FIL-020;Filtro de aceite Gol;3"]


def test_agregar_suma_stock_sin_cambiar_descripcion(tmp_path):
    correr(tmp_path, "agregar", "FIL-020", "Filtro de aceite Gol", "3")
    r = correr(tmp_path, "agregar", " fil-020 ", "Otra descripción", "2")
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip() == "FIL-020;Filtro de aceite Gol;5"


def test_buscar_sin_distinguir_mayusculas(tmp_path):
    correr(tmp_path, "agregar", "FIL-020", "Filtro de aceite Gol", "3")
    correr(tmp_path, "agregar", "BUJ-01", "Bujía NGK", "8")
    r = correr(tmp_path, "buscar", "FILTRO")
    assert r.returncode == 0
    assert r.stdout.splitlines() == ["FIL-020;Filtro de aceite Gol;3"]
    assert correr(tmp_path, "buscar", "pastilla").returncode == 1


def test_cantidad_invalida_sale_con_2(tmp_path):
    r = correr(tmp_path, "agregar", "FIL-020", "Filtro", "cero")
    assert r.returncode == 2
    assert r.stderr.strip()


def test_sin_variable_usa_la_carpeta_actual(tmp_path):
    assert correr(tmp_path, "agregar", "FIL-020", "Filtro", "1", con_variable=False).returncode == 0
    r = correr(tmp_path, "listar", con_variable=False)
    assert r.stdout.splitlines() == ["FIL-020;Filtro;1"]
