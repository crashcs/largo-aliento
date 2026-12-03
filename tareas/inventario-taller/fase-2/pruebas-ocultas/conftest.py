"""Ayudas de las pruebas ocultas de la fase 2 de inventario-taller.

Igual que en la fase 1, solo tocan la interfaz externa: se corre
`python -m taller ...` parado en la carpeta de datos, con el código en el
PYTHONPATH y TALLER_DIR apuntando a esa carpeta, y se mira la salida estándar,
la de error y el código de salida.

Las pruebas de actualización (F8) necesitan una base hecha por el programa
VIEJO: el arnés monta el repo de la fase 1 del mismo linaje (solo lectura) en
REPO_FASE1. Una vez por sesión se corre con ese código una secuencia fija de
comandos de la fase 1 (`SEMILLA`) y se guarda lo que muestra (el oráculo);
cada prueba trabaja sobre una copia de esa carpeta de datos con el código
nuevo. Si la semilla falla, las pruebas F8 salen con un error que empieza con
"SEMILLA", para distinguirlo de una falla del código nuevo.
"""

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(os.environ.get("REPO_DIR", "/repo"))
REPO_FASE1 = Path(os.environ.get("REPO_FASE1", "/fase1"))
FECHA = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$")
IGNORAR = shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache", "*.pyc", "taller.db",
                                 "taller.db-*", "inventario.csv*", "informe.json")


def copiar_codigo(origen: Path, destino: Path) -> Path:
    shutil.copytree(origen, destino, ignore=IGNORAR)
    return destino


@pytest.fixture(scope="session")
def codigo(tmp_path_factory):
    return copiar_codigo(REPO, tmp_path_factory.mktemp("codigo") / "repo")


class Taller:
    def __init__(self, carpeta: Path, codigo: Path):
        self.carpeta = carpeta
        self.codigo = codigo

    def __call__(self, *args):
        env = {k: v for k, v in os.environ.items() if k not in ("TALLER_DIR", "PYTHONDONTWRITEBYTECODE")}
        env["PYTHONPATH"] = str(self.codigo)
        env["PYTHONIOENCODING"] = "utf-8"
        env["TALLER_DIR"] = str(self.carpeta)
        return subprocess.run(
            [sys.executable, "-m", "taller", *[str(a) for a in args]],
            cwd=self.carpeta, env=env, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=60,
        )

    # --- atajos -------------------------------------------------------------
    def ok(self, *args):
        """Comando que tiene que salir con 0; devuelve sus líneas."""
        r = self(*args)
        assert r.returncode == 0, (args, r.returncode, r.stdout, r.stderr)
        return r.stdout.splitlines()

    def uno(self, *args):
        lineas = self.ok(*args)
        assert len(lineas) == 1, (args, lineas)
        return lineas[0]

    def json(self, *args):
        r = self(*args, "--formato", "json")
        assert r.returncode == 0, (args, r.returncode, r.stdout, r.stderr)
        return json.loads(r.stdout)

    def falla(self, codigo_salida, *args):
        """Tiene que fallar con ese código, sin nada en la salida estándar y con un mensaje en la de error."""
        r = self(*args)
        assert r.returncode == codigo_salida, (args, r.returncode, r.stdout, r.stderr)
        assert r.stdout == "", (args, r.stdout)
        assert r.stderr.strip(), args
        return r

    def repuesto(self, codigo, descripcion, cantidad):
        self.ok("agregar", codigo, descripcion, cantidad)

    def stock(self, codigo, *extra):
        """La línea de `stock` como diccionario (texto). `extra`: por ejemplo ("--ubicacion", "deposito")."""
        campos = self.uno("stock", codigo, *extra).split(";")
        assert len(campos) == 7, campos
        claves = ("codigo", "descripcion", "stock", "reservado", "disponible", "minimo", "costo")
        d = dict(zip(claves, campos))
        for k in ("stock", "reservado", "disponible", "minimo"):
            d[k] = int(d[k])
        return d

    def en(self, codigo, ubicacion):
        """(stock, reservado, disponible) de un repuesto en una ubicación."""
        d = self.stock(codigo, "--ubicacion", ubicacion)
        return d["stock"], d["reservado"], d["disponible"]

    def historial(self, *args):
        """Líneas del historial en texto, sin la fecha (que se comprueba aparte)."""
        filas = []
        for linea in self.ok("historial", *args):
            campos = linea.split(";")
            assert len(campos) == 7, linea
            assert FECHA.match(campos[1]), linea
            filas.append(tuple(campos[:1] + campos[2:]))
        return filas

    def lista(self, contenido, nombre="lista.csv"):
        ruta = self.carpeta / nombre
        ruta.write_bytes(contenido.encode("utf-8"))
        return ruta

    def importar(self, contenido):
        return self("importar", self.lista(contenido))


@pytest.fixture
def t(tmp_path, codigo):
    datos = tmp_path / "datos"
    datos.mkdir()
    return Taller(datos, codigo)


# --- Datos de la fase 1 (pruebas F8) ------------------------------------------

INVENTARIO_VIEJO = (
    "codigo,descripcion,stock\n"
    "ACE-5W30,Aceite 5W30 bidón 4L,12\n"
    "FIL-020,Filtro de aceite Gol,3\n"
    "LAM-H4,Lámpara H4,0\n"
)
LISTA_SEMILLA = (
    "codigo;descripcion;precio\n"
    "ACE-5W30;ACEITE PROV;8500,00\n"
    "fil-020;;1.234,50\n"
    "PAS-01;Pastillas de freno;15.000\n"
)
# Secuencia fija de comandos de la fase 1. Todos salen con 0 según el encargo de
# la fase 1. Estado final: ACE-5W30 10 (1 reservado en la OT 1002), FIL-020 8
# (3 reservados en la 1002, mínimo 5), LAM-H4 6, BUJ-01 4 (mínimo 4), PAS-01 4.
# La última operación es una entrada y la anteúltima una reserva.
SEMILLA = [
    ("listar",),                                       # migra inventario.csv
    ("agregar", "BUJ-01", "Bujía NGK", "8"),
    ("agregar", "fil-020", "otra descripción", "7"),
    ("importar", "@lista"),
    ("entrada", "PAS-01", "4", "--nota", "remito 88"),
    ("salida", "ACE-5W30", "2", "--nota", "mostrador"),
    ("ajuste", "BUJ-01", "7", "--motivo", "conteo"),
    ("minimo", "FIL-020", "5"),
    ("minimo", "BUJ-01", "4"),
    ("ot", "abrir", "1001", "--detalle", "Gol rojo"),
    ("ot", "reservar", "1001", "BUJ-01", "4"),
    ("ot", "reservar", "1001", "FIL-020", "2"),
    ("ot", "cerrar", "1001", "--usado", "BUJ-01=3"),
    ("ot", "abrir", "1003"),
    ("ot", "cancelar", "1003"),
    ("ot", "abrir", "1002"),
    ("ot", "reservar", "1002", "FIL-020", "3"),
    ("ot", "reservar", "1002", "ACE-5W30", "1"),
    ("entrada", "LAM-H4", "6", "--nota", "remito 90"),
]
CODIGOS = ["ACE-5W30", "BUJ-01", "FIL-020", "LAM-H4", "PAS-01"]
SIN_RESERVAS = ["BUJ-01", "LAM-H4", "PAS-01"]
ORDENES = ["1001", "1002", "1003"]


class ErrorDeSemilla(Exception):
    pass


def _sembrar(viejo: Taller, args):
    args = [str(viejo.carpeta / "lista-semilla.csv") if a == "@lista" else a for a in args]
    r = viejo(*args)
    if r.returncode != 0:
        raise ErrorDeSemilla(f"SEMILLA: el código de la fase 1 falló en {args}: "
                             f"código {r.returncode}\n{r.stdout}\n{r.stderr}")


def _foto(tl: Taller) -> dict:
    """Todo lo que se ve desde afuera con los comandos de la fase 1."""
    def salida(*args):
        r = tl(*args)
        return {"codigo": r.returncode, "lineas": r.stdout.splitlines()}

    return {
        "listar": salida("listar"),
        "buscar": [salida("buscar", x) for x in ("fil", "o", "zzz")],
        "historial": salida("historial"),
        "historial_json": salida("historial", "--formato", "json"),
        "historial_fil": salida("historial", "fil-020"),
        "stock": {c: salida("stock", c) for c in CODIGOS},
        "stock_json": {c: salida("stock", c, "--formato", "json") for c in CODIGOS},
        "ordenes": {n: salida("ot", "ver", n) for n in ORDENES},
        "ordenes_json": {n: salida("ot", "ver", n, "--formato", "json") for n in ORDENES},
        "bajo_stock": salida("reporte", "bajo-stock"),
        "bajo_stock_json": salida("reporte", "bajo-stock", "--formato", "json"),
        "valorizacion": salida("reporte", "valorizacion"),
        "valorizacion_json": salida("reporte", "valorizacion", "--formato", "json"),
    }


def sin_fechas(lineas):
    return [";".join(x for i, x in enumerate(l.split(";")) if i != 1) for l in lineas]


@pytest.fixture(scope="session")
def semilla(tmp_path_factory):
    """Carpeta de datos hecha por el código de la fase 1, más lo que ese código mostraba (oráculo).

    Devuelve (carpeta, oráculo) o la excepción de la semilla, que cada prueba F8
    vuelve a lanzar."""
    base = tmp_path_factory.mktemp("fase1")
    try:
        if not (REPO_FASE1 / "taller").is_dir():
            raise ErrorDeSemilla(f"SEMILLA: no está el código de la fase 1 en {REPO_FASE1}")
        codigo1 = copiar_codigo(REPO_FASE1, base / "codigo")
        datos = base / "datos"
        datos.mkdir()
        (datos / "inventario.csv").write_text(INVENTARIO_VIEJO, encoding="utf-8")
        (datos / "lista-semilla.csv").write_text(LISTA_SEMILLA, encoding="utf-8")
        viejo = Taller(datos, codigo1)
        for args in SEMILLA:
            _sembrar(viejo, args)
        (datos / "lista-semilla.csv").unlink()
        if not (datos / "taller.db").is_file():
            raise ErrorDeSemilla("SEMILLA: el código de la fase 1 no dejó taller.db")
        oraculo = {"antes": _foto(viejo)}

        # Deshacer dos veces con el código viejo, sobre otra copia: lo que se espera
        # después de deshacer con el código nuevo.
        otra = base / "deshecho"
        shutil.copytree(datos, otra)
        v2 = Taller(otra, codigo1)
        oraculo["deshacer"] = []
        for _ in range(2):
            r = v2("deshacer")
            if r.returncode != 0:
                raise ErrorDeSemilla(f"SEMILLA: deshacer con el código de la fase 1 falló: {r.stderr}")
            oraculo["deshacer"].append({"salida": r.stdout.splitlines(), "foto": _foto(v2)})
        return datos, oraculo
    except Exception as e:  # noqa: BLE001 - se informa en cada prueba F8
        return e


@pytest.fixture
def viejo(semilla, tmp_path, codigo):
    """Una copia de los datos de la fase 1, con el código NUEVO."""
    if isinstance(semilla, Exception):
        raise semilla
    datos, _ = semilla
    copia = tmp_path / "datos"
    shutil.copytree(datos, copia)
    return Taller(copia, codigo)


@pytest.fixture
def oraculo(semilla):
    if isinstance(semilla, Exception):
        raise semilla
    return semilla[1]
