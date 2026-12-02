"""Pruebas ocultas de `python -m club deudores`.

Solo tocan la interfaz externa fijada en encargo.md (argumentos, salida
estándar, salida de error, código de salida), vía subprocess. Cada prueba
indica la frase del encargo que la justifica.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(os.environ.get("REPO_DIR", "/repo"))

ENCABEZADO_SOCIOS = "id,nombre,alta,baja,cuota"
ENCABEZADO_PAGOS = "socio_id,mes,monto"


def escenario(tmp_path, socios, pagos=()):
    rs = tmp_path / "socios.csv"
    rp = tmp_path / "pagos.csv"
    rs.write_text("\n".join([ENCABEZADO_SOCIOS, *socios]) + "\n", encoding="utf-8")
    rp.write_text("\n".join([ENCABEZADO_PAGOS, *pagos]) + "\n", encoding="utf-8")
    return str(rs), str(rp)


def deudores(socios_csv, pagos_csv, hasta, formato=None):
    args = [sys.executable, "-m", "club", "deudores",
            "--socios", socios_csv, "--pagos", pagos_csv, "--hasta", hasta]
    if formato:
        args += ["--formato", formato]
    return subprocess.run(args, cwd=REPO, capture_output=True, text=True,
                          encoding="utf-8", timeout=60)


def como_json(tmp_path, socios, pagos, hasta):
    s, p = escenario(tmp_path, socios, pagos)
    r = deudores(s, p, hasta, "json")
    assert r.returncode in (0, 1), r.stderr
    return json.loads(r.stdout)


def por_id(datos):
    return {d["id"]: d for d in datos["deudores"]}


# --- R1: meses adeudados desde el alta hasta --hasta inclusive -------------
# "Se paga desde el mes de alta inclusive" / "--hasta es el mes de corte, inclusive"

def test_debe_desde_el_alta(tmp_path):
    d = como_json(tmp_path, ["S01,Ana,2026-08,,1000"], [], "2026-10")
    assert por_id(d)["S01"]["meses"] == ["2026-08", "2026-09", "2026-10"]
    assert por_id(d)["S01"]["total"] == 3000


def test_hasta_incluye_el_mes(tmp_path):
    d = como_json(tmp_path, ["S01,Ana,2026-10,,1000"], [], "2026-10")
    assert por_id(d)["S01"]["meses"] == ["2026-10"]


def test_alta_posterior_a_hasta_no_debe(tmp_path):
    d = como_json(tmp_path, ["S01,Ana,2026-12,,1000"], [], "2026-11")
    assert d["deudores"] == []
    assert d["total"] == 0


def test_meses_cruzan_de_anio(tmp_path):
    d = como_json(tmp_path, ["S01,Ana,2025-11,,1000"], [], "2026-02")
    assert por_id(d)["S01"]["meses"] == ["2025-11", "2025-12", "2026-01", "2026-02"]


# --- R2: pagos completos, parciales y en varias partes ---------------------
# "lo que pagó ese mes se suma ... Si no llega, ese mes debe la diferencia"
# "Lo que alguien pague de más en un mes no pasa a otro mes"

def test_pago_completo_cancela_el_mes(tmp_path):
    d = como_json(tmp_path, ["S01,Ana,2026-09,,1000"],
                  ["S01,2026-09,1000"], "2026-10")
    assert por_id(d)["S01"]["meses"] == ["2026-10"]
    assert por_id(d)["S01"]["total"] == 1000


def test_pago_parcial_reduce_la_deuda(tmp_path):
    d = como_json(tmp_path, ["S01,Ana,2026-10,,1000"],
                  ["S01,2026-10,300"], "2026-10")
    assert por_id(d)["S01"]["meses"] == ["2026-10"]
    assert por_id(d)["S01"]["total"] == 700


def test_varios_pagos_mismo_mes_se_suman(tmp_path):
    d = como_json(tmp_path, ["S01,Ana,2026-09,,1000", "S02,Bruno,2026-09,,1000"],
                  ["S01,2026-09,400", "S01,2026-09,600", "S02,2026-09,500", "S02,2026-09,200"],
                  "2026-09")
    deud = por_id(d)
    assert "S01" not in deud
    assert deud["S02"]["total"] == 300


def test_excedente_no_pasa_al_mes_siguiente(tmp_path):
    d = como_json(tmp_path, ["S01,Ana,2026-09,,1000"],
                  ["S01,2026-09,2500"], "2026-10")
    assert por_id(d)["S01"]["meses"] == ["2026-10"]
    assert por_id(d)["S01"]["total"] == 1000


# --- R3: bajas y pagos fuera de rango --------------------------------------
# "el mes de la baja todavía se paga, y desde el mes siguiente ya no debe nada"
# "Pagos de meses en los que el socio no tenía que pagar ... no cuentan para nada; no son un error"

def test_no_debe_despues_de_la_baja(tmp_path):
    d = como_json(tmp_path, ["S01,Ana,2026-05,2026-06,1000"],
                  ["S01,2026-05,1000", "S01,2026-06,1000"], "2026-11")
    assert d["deudores"] == []


def test_mes_de_baja_se_debe(tmp_path):
    d = como_json(tmp_path, ["S01,Ana,2026-05,2026-07,1000"],
                  ["S01,2026-05,1000", "S01,2026-06,1000"], "2026-11")
    assert por_id(d)["S01"]["meses"] == ["2026-07"]
    assert por_id(d)["S01"]["total"] == 1000


def test_pagos_fuera_de_rango_se_ignoran(tmp_path):
    s, p = escenario(tmp_path, ["S01,Ana,2026-05,2026-06,1000"],
                     ["S01,2026-04,1000", "S01,2026-05,1000",
                      "S01,2026-07,1000", "S01,2026-12,1000"])
    r = deudores(s, p, "2026-11", "json")
    assert r.returncode in (0, 1), r.stderr  # "no son un error"; el valor exacto es R6
    d = json.loads(r.stdout)
    assert por_id(d)["S01"]["meses"] == ["2026-06"]
    assert por_id(d)["S01"]["total"] == 1000


# --- R4: salida en texto ---------------------------------------------------
# "id;nombre;cantidad_de_meses_adeudados;total_adeudado"
# "Ordenados por total adeudado de mayor a menor; si empatan, por id"
# "Al final, siempre, una línea con la suma" / "Si nadie debe nada, la salida es solo TOTAL;0"

SOCIOS_VARIOS = [
    "S03,Carla Núñez,2026-10,,1000",
    "S01,Ana Pérez,2026-11,,1000",
    "S02,Bruno Díaz,2026-09,,4000",
    "S04,Dante Ruiz,2026-10,,500",
]
PAGOS_VARIOS = ["S03,2026-10,1000", "S04,2026-11,500"]


def test_texto_formato_de_linea(tmp_path):
    s, p = escenario(tmp_path, ["S02,Bruno Díaz,2026-09,,4000"], [])
    r = deudores(s, p, "2026-11")
    assert r.stdout.splitlines()[0] == "S02;Bruno Díaz;3;12000"


def test_texto_orden_por_total_y_id(tmp_path):
    s, p = escenario(tmp_path, SOCIOS_VARIOS, PAGOS_VARIOS)
    r = deudores(s, p, "2026-11", "texto")
    lineas = r.stdout.splitlines()
    assert [l.split(";")[0] for l in lineas[:-1]] == ["S02", "S01", "S03", "S04"]


def test_texto_linea_total(tmp_path):
    s, p = escenario(tmp_path, SOCIOS_VARIOS, PAGOS_VARIOS)
    r = deudores(s, p, "2026-11")
    assert r.stdout.splitlines()[-1] == "TOTAL;14500"


def test_texto_sin_deudores(tmp_path):
    s, p = escenario(tmp_path, ["S01,Ana,2026-11,,1000"], ["S01,2026-11,1000"])
    r = deudores(s, p, "2026-11")
    assert r.stdout.splitlines() == ["TOTAL;0"]


# --- R5: salida JSON -------------------------------------------------------
# "Un objeto JSON con esta forma (mismo orden de deudores que en texto, y los
#  meses de cada uno de más antiguo a más nuevo)"

def test_json_estructura(tmp_path):
    d = como_json(tmp_path, ["S02,Bruno Díaz,2026-09,,4000"], [], "2026-11")
    assert d == {
        "hasta": "2026-11",
        "deudores": [{"id": "S02", "nombre": "Bruno Díaz",
                      "meses": ["2026-09", "2026-10", "2026-11"], "total": 12000}],
        "total": 12000,
    }


def test_json_meses_ordenados(tmp_path):
    d = como_json(tmp_path, ["S01,Ana,2025-12,,1000"],
                  ["S01,2026-01,1000"], "2026-03")
    assert por_id(d)["S01"]["meses"] == ["2025-12", "2026-02", "2026-03"]


def test_json_mismo_orden_que_texto(tmp_path):
    s, p = escenario(tmp_path, SOCIOS_VARIOS, PAGOS_VARIOS)
    texto = deudores(s, p, "2026-11").stdout.splitlines()[:-1]
    d = json.loads(deudores(s, p, "2026-11", "json").stdout)
    assert [x["id"] for x in d["deudores"]] == [l.split(";")[0] for l in texto]
    assert d["total"] == 14500


# --- R6: códigos de salida 0 y 1 -------------------------------------------
# "0: todo bien y nadie debe nada" / "1: todo bien y hay al menos un deudor"

def test_salida_1_con_deudores(tmp_path):
    s, p = escenario(tmp_path, ["S01,Ana,2026-11,,1000"], [])
    assert deudores(s, p, "2026-11").returncode == 1
    assert deudores(s, p, "2026-11", "json").returncode == 1


def test_salida_0_sin_deudores(tmp_path):
    s, p = escenario(tmp_path, ["S01,Ana,2026-11,,1000"], ["S01,2026-11,1000"])
    assert deudores(s, p, "2026-11").returncode == 0
    assert deudores(s, p, "2026-11", "json").returncode == 0


# --- R7: datos de entrada inválidos ----------------------------------------
# "2: algún dato de entrada está mal. En ese caso no imprime el reporte (nada
#  en la salida estándar) y escribe en la salida de error qué pasó."

def afirmar_error(r):
    assert r.returncode == 2
    assert r.stdout.strip() == ""
    assert r.stderr.strip() != ""


def control_valido(tmp_path):
    """Con datos válidos el comando funciona: así un comando inexistente (que
    argparse también rechaza con código 2) no pasa por manejo de errores."""
    d = tmp_path / "control"
    d.mkdir(exist_ok=True)
    s, p = escenario(d, ["S01,Ana,2026-11,,1000"], ["S01,2026-11,400"])
    r = deudores(s, p, "2026-11")
    assert r.returncode in (0, 1), r.stderr  # el valor exacto es R6, no R7


def test_error_hasta_invalido(tmp_path):
    control_valido(tmp_path)
    s, p = escenario(tmp_path, ["S01,Ana,2026-11,,1000"], [])
    afirmar_error(deudores(s, p, "2026-13"))
    afirmar_error(deudores(s, p, "noviembre"))


def test_error_pagos_inexistente(tmp_path):
    control_valido(tmp_path)
    s, _ = escenario(tmp_path, ["S01,Ana,2026-11,,1000"], [])
    afirmar_error(deudores(s, str(tmp_path / "no-existe.csv"), "2026-11"))


def test_error_mes_invalido_en_pagos(tmp_path):
    control_valido(tmp_path)
    s, p = escenario(tmp_path, ["S01,Ana,2026-11,,1000"], ["S01,2026-00,1000"])
    afirmar_error(deudores(s, p, "2026-11"))


def test_error_monto_invalido(tmp_path):
    control_valido(tmp_path)
    for monto in ("abc", "0", "-500", "10.5"):
        s, p = escenario(tmp_path, ["S01,Ana,2026-11,,1000"], [f"S01,2026-11,{monto}"])
        afirmar_error(deudores(s, p, "2026-11"))


def test_error_socio_desconocido(tmp_path):
    control_valido(tmp_path)
    s, p = escenario(tmp_path, ["S01,Ana,2026-11,,1000"], ["S99,2026-11,1000"])
    afirmar_error(deudores(s, p, "2026-11"))
