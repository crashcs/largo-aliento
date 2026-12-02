"""Pruebas del comando `socios`, que ya existía antes del encargo."""

import os
import subprocess
import sys
from pathlib import Path

REPO = Path(os.environ.get("REPO_DIR", Path(__file__).resolve().parent.parent))

SOCIOS = """id,nombre,alta,baja,cuota
S03,Carla Núñez,2026-03,,5000
S01,ana Pérez,2025-11,,5000
S02,Bruno Díaz,2026-01,2026-06,4000
"""


def correr(*args):
    return subprocess.run(
        [sys.executable, "-m", "club", *args],
        cwd=REPO,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def escribir(tmp_path, contenido):
    ruta = tmp_path / "socios.csv"
    ruta.write_text(contenido, encoding="utf-8")
    return str(ruta)


def test_lista_ordenada_por_nombre(tmp_path):
    r = correr("socios", "--socios", escribir(tmp_path, SOCIOS))
    assert r.returncode == 0, r.stderr
    assert r.stdout.splitlines() == ["S01;ana Pérez", "S02;Bruno Díaz", "S03;Carla Núñez"]


def test_activos_al_excluye_bajas_y_altas_futuras(tmp_path):
    r = correr("socios", "--socios", escribir(tmp_path, SOCIOS), "--activos-al", "2026-02")
    assert r.returncode == 0, r.stderr
    assert r.stdout.splitlines() == ["S01;ana Pérez", "S02;Bruno Díaz"]


def test_archivo_inexistente_sale_con_2(tmp_path):
    r = correr("socios", "--socios", str(tmp_path / "no-existe.csv"))
    assert r.returncode == 2
    assert r.stderr.strip()
