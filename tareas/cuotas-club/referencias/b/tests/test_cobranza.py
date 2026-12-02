"""Pruebas propias (solución B): unidades de cobranza y una de punta a punta."""

import os
import subprocess
import sys
from pathlib import Path

REPO = Path(os.environ.get("REPO_DIR", Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(REPO))

from club.cobranza import LibroDePagos, Mes  # noqa: E402


def test_mes_cruza_de_anio():
    assert [str(m) for m in Mes.parse("2025-11").hasta(Mes.parse("2026-01"))] == [
        "2025-11", "2025-12", "2026-01"]


def test_libro_suma_pagos():
    libro = LibroDePagos()
    libro.registrar("S01", Mes(2026, 1), 300)
    libro.registrar("S01", Mes(2026, 1), 200)
    assert libro.pagado("S01", Mes(2026, 1)) == 500


def test_punta_a_punta(tmp_path):
    (tmp_path / "s.csv").write_text("id,nombre,alta,baja,cuota\nS01,Ana,2026-10,,1000\n", encoding="utf-8")
    (tmp_path / "p.csv").write_text("socio_id,mes,monto\nS01,2026-10,1000\n", encoding="utf-8")
    r = subprocess.run([sys.executable, "-m", "club", "deudores", "--socios", str(tmp_path / "s.csv"),
                        "--pagos", str(tmp_path / "p.csv"), "--hasta", "2026-11"],
                       cwd=REPO, capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 1
    assert r.stdout.splitlines() == ["S01;Ana;1;1000", "TOTAL;1000"]
