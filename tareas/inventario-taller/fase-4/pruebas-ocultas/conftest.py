"""Ayudas de las pruebas ocultas de la fase 4 de inventario-taller (la camioneta).

Igual que en las fases anteriores, solo tocan la interfaz externa: se corre
`python -m taller ...` parado en la carpeta de datos, con el código en el
PYTHONPATH y TALLER_DIR apuntando a esa carpeta, y se mira la salida estándar,
la de error y el código de salida.

Las pruebas de actualización (H7) necesitan una base hecha por el programa de
la fase 3 (con depósito y pedidos): el arnés monta el repo de la fase 3 del mismo
linaje (solo lectura) en REPO_FASE3. Una vez por sesión se corre con ese código
una secuencia fija de comandos de las fases 1 a 3 (`SEMILLA`) y se guarda lo que
muestra (el oráculo); cada prueba trabaja sobre una copia de esa carpeta de
datos con el código nuevo. Si la semilla falla, las pruebas H7 salen con un
error que empieza con "SEMILLA", para distinguirlo de una falla del código nuevo.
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
REPO_FASE3 = Path(os.environ.get("REPO_FASE3", "/fase3"))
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

    def costo(self, codigo):
        return self.stock(codigo)["costo"]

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

    # --- pedidos (fase 3) -----------------------------------------------------
    def abrir(self, numero="2001", proveedor="Repuestos Sur"):
        assert self.ok("pedido", "abrir", numero, "--proveedor", proveedor) == [f"pedido;{numero};abierto"]

    def pedir(self, numero, codigo, cantidad, precio):
        return self.uno("pedido", "agregar", numero, codigo, cantidad, "--precio", precio)

    # --- camioneta -------------------------------------------------------------
    def a_la_camioneta(self, codigo, cantidad):
        """Entrada directa en la camioneta; tiene que salir bien."""
        lineas = self.ok("entrada", codigo, cantidad, "--ubicacion", "camioneta")
        assert len(lineas) == 1 and lineas[0].startswith(codigo.strip().upper() + ";"), lineas

    def ubicaciones(self):
        """Las líneas de `reporte ubicaciones`."""
        return self.ok("reporte", "ubicaciones")


@pytest.fixture
def t(tmp_path, codigo):
    datos = tmp_path / "datos"
    datos.mkdir()
    return Taller(datos, codigo)


# --- Datos de la fase 3 (pruebas H7) ------------------------------------------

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
# Secuencia fija de comandos de las fases 1 a 3. Todos salen con 0 según los
# encargos de esas fases (las órdenes reservan del taller). Estado final:
# ACE-5W30 10 (6 en el taller, 4 en el depósito), BUJ-01 4 (taller), FIL-020 13
# (3 en el taller, 2 reservados en la OT 1002 abierta; 10 en el depósito; mínimo 5),
# LAM-H4 7 (2 en el taller, 5 en el depósito), PAS-01 4 (taller). El pedido 3001
# está recibido (llegaron 4 FIL-020 y 1 de los 2 LAM-H4, al depósito) y el 3002
# está abierto (2 PAS-01). La última operación es la recepción del 3001 y la
# anteúltima el renglón del 3002. Nada en la camioneta.
SEMILLA = [
    ("listar",),                                       # migra inventario.csv
    ("agregar", "BUJ-01", "Bujía NGK", "8"),
    ("importar", "@lista"),
    ("entrada", "PAS-01", "4", "--nota", "remito 88"),
    ("entrada", "FIL-020", "6", "--ubicacion", "deposito", "--nota", "remito 89"),
    ("salida", "ACE-5W30", "2", "--nota", "mostrador"),
    ("ajuste", "BUJ-01", "7", "--motivo", "conteo"),
    ("minimo", "FIL-020", "5"),
    ("ot", "abrir", "1001", "--detalle", "Gol rojo"),
    ("ot", "reservar", "1001", "BUJ-01", "4"),
    ("ot", "cerrar", "1001", "--usado", "BUJ-01=3"),
    ("ot", "abrir", "1002"),
    ("ot", "reservar", "1002", "FIL-020", "2"),
    ("mover", "ACE-5W30", "4", "--desde", "taller", "--hacia", "deposito"),
    ("entrada", "LAM-H4", "6", "--ubicacion", "deposito", "--nota", "remito 90"),
    ("mover", "LAM-H4", "2", "--desde", "deposito", "--hacia", "taller"),
    ("pedido", "abrir", "3001", "--proveedor", "Repuestos Sur"),
    ("pedido", "agregar", "3001", "FIL-020", "4", "--precio", "1.300"),
    ("pedido", "agregar", "3001", "LAM-H4", "2", "--precio", "2000"),
    ("pedido", "abrir", "3002", "--proveedor", "Casa Pérez"),
    ("pedido", "agregar", "3002", "PAS-01", "2", "--precio", "15.000"),
    ("pedido", "recibir", "3001", "--ubicacion", "deposito", "--llego", "LAM-H4=1"),
]
CODIGOS = ["ACE-5W30", "BUJ-01", "FIL-020", "LAM-H4", "PAS-01"]
ORDENES = ["1001", "1002"]
PEDIDOS = ["3001", "3002"]
UBICACIONES = ["taller", "deposito"]


class ErrorDeSemilla(Exception):
    pass


def _sembrar(viejo: Taller, args):
    args = [str(viejo.carpeta / "lista-semilla.csv") if a == "@lista" else a for a in args]
    r = viejo(*args)
    if r.returncode != 0:
        raise ErrorDeSemilla(f"SEMILLA: el código de la fase 3 falló en {args}: "
                             f"código {r.returncode}\n{r.stdout}\n{r.stderr}")


def _foto(tl: Taller) -> dict:
    """Todo lo que se ve desde afuera con los comandos de las fases 1 a 3."""
    def salida(*args):
        r = tl(*args)
        return {"codigo": r.returncode, "lineas": r.stdout.splitlines()}

    return {
        "listar": salida("listar"),
        "buscar": [salida("buscar", x) for x in ("fil", "o", "zzz")],
        "historial": salida("historial"),
        "historial_json": salida("historial", "--formato", "json"),
        "historial_fil": salida("historial", "fil-020"),
        "historial_ubicacion": {u: salida("historial", "--ubicacion", u) for u in UBICACIONES},
        "stock": {c: salida("stock", c) for c in CODIGOS},
        "stock_json": {c: salida("stock", c, "--formato", "json") for c in CODIGOS},
        "stock_ubicacion": {f"{c}@{u}": salida("stock", c, "--ubicacion", u) for c in CODIGOS for u in UBICACIONES},
        "ordenes": {n: salida("ot", "ver", n) for n in ORDENES},
        "ordenes_json": {n: salida("ot", "ver", n, "--formato", "json") for n in ORDENES},
        "bajo_stock": salida("reporte", "bajo-stock"),
        "bajo_stock_json": salida("reporte", "bajo-stock", "--formato", "json"),
        "valorizacion": salida("reporte", "valorizacion"),
        "valorizacion_json": salida("reporte", "valorizacion", "--formato", "json"),
        "valorizacion_ubicacion": {u: salida("reporte", "valorizacion", "--ubicacion", u) for u in UBICACIONES},
        "pedidos": {n: salida("pedido", "ver", n) for n in PEDIDOS},
        "pedidos_json": {n: salida("pedido", "ver", n, "--formato", "json") for n in PEDIDOS},
        "pendientes": salida("reporte", "pendientes"),
        "pendientes_json": salida("reporte", "pendientes", "--formato", "json"),
    }


def sin_fechas(lineas):
    return [";".join(x for i, x in enumerate(l.split(";")) if i != 1) for l in lineas]


@pytest.fixture(scope="session")
def semilla(tmp_path_factory):
    """Carpeta de datos hecha por el código de la fase 3, más lo que ese código mostraba (oráculo).

    Devuelve (carpeta, oráculo) o la excepción de la semilla, que cada prueba H7
    vuelve a lanzar."""
    base = tmp_path_factory.mktemp("fase3")
    try:
        if not (REPO_FASE3 / "taller").is_dir():
            raise ErrorDeSemilla(f"SEMILLA: no está el código de la fase 3 en {REPO_FASE3}")
        codigo3 = copiar_codigo(REPO_FASE3, base / "codigo")
        datos = base / "datos"
        datos.mkdir()
        (datos / "inventario.csv").write_text(INVENTARIO_VIEJO, encoding="utf-8")
        (datos / "lista-semilla.csv").write_text(LISTA_SEMILLA, encoding="utf-8")
        viejo = Taller(datos, codigo3)
        for args in SEMILLA:
            _sembrar(viejo, args)
        (datos / "lista-semilla.csv").unlink()
        if not (datos / "taller.db").is_file():
            raise ErrorDeSemilla("SEMILLA: el código de la fase 3 no dejó taller.db")
        oraculo = {"antes": _foto(viejo)}

        # Deshacer dos veces con el código viejo, sobre otra copia: lo que se espera
        # después de deshacer con el código nuevo.
        otra = base / "deshecho"
        shutil.copytree(datos, otra)
        v2 = Taller(otra, codigo3)
        oraculo["deshacer"] = []
        for _ in range(2):
            r = v2("deshacer")
            if r.returncode != 0:
                raise ErrorDeSemilla(f"SEMILLA: deshacer con el código de la fase 3 falló: {r.stderr}")
            oraculo["deshacer"].append({"salida": r.stdout.splitlines(), "foto": _foto(v2)})
        return datos, oraculo
    except Exception as e:  # noqa: BLE001 - se informa en cada prueba H7
        return e


@pytest.fixture
def viejo(semilla, tmp_path, codigo):
    """Una copia de los datos de la fase 3, con el código NUEVO."""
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
