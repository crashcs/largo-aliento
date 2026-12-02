"""Pruebas propias del comando `deudores` (solución A)."""

import json
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(os.environ.get("REPO_DIR", Path(__file__).resolve().parent.parent))


def correr(tmp_path, socios, pagos, *extra):
    (tmp_path / "s.csv").write_text("id,nombre,alta,baja,cuota\n" + socios, encoding="utf-8")
    (tmp_path / "p.csv").write_text("socio_id,mes,monto\n" + pagos, encoding="utf-8")
    return subprocess.run(
        [sys.executable, "-m", "club", "deudores", "--socios", str(tmp_path / "s.csv"),
         "--pagos", str(tmp_path / "p.csv"), *extra],
        cwd=REPO, capture_output=True, text=True, encoding="utf-8",
    )


def test_ejemplo_del_encargo(tmp_path):
    r = correr(tmp_path, "S01,Ana Pérez,2026-11,,5000\nS02,Bruno Díaz,2026-09,,4000\n",
               "S01,2026-11,4000\n", "--hasta", "2026-11")
    assert r.returncode == 1
    assert r.stdout.splitlines() == ["S02;Bruno Díaz;3;12000", "S01;Ana Pérez;1;1000", "TOTAL;13000"]


def test_json_y_baja(tmp_path):
    r = correr(tmp_path, "S01,Ana,2026-05,2026-06,1000\n", "S01,2026-05,1000\n",
               "--hasta", "2026-11", "--formato", "json")
    assert json.loads(r.stdout)["deudores"][0]["meses"] == ["2026-06"]


def test_error_de_entrada(tmp_path):
    r = correr(tmp_path, "S01,Ana,2026-05,,1000\n", "S09,2026-05,1000\n", "--hasta", "2026-11")
    assert r.returncode == 2 and r.stdout == ""
