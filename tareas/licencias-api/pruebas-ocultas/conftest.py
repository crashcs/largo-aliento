"""Ayudas de las pruebas ocultas de licencias-api.

Solo tocan la interfaz externa fijada en encargo.md: arrancan `python -m tienda
--puerto N --db ARCHIVO` con TIENDA_TOKEN_ADMIN, y hablan HTTP por 127.0.0.1.
Cada prueba usa una base nueva. El servidor se detiene siempre al terminar.
"""

import http.client
import json
import os
import re
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest

REPO = Path(os.environ.get("REPO_DIR", "/repo"))
TOKEN = "token-oculto-7f3a"
CLAVE_RE = re.compile(r"^[A-Z0-9]{5}-[A-Z0-9]{5}-[A-Z0-9]{5}-[A-Z0-9]{5}$")
FECHA_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
CLAVE_QUE_NO_EXISTE = "ZZZZZ-ZZZZZ-ZZZZZ-ZZZZ9"

PRODUCTOS = [
    {"codigo": "mapa-runico", "nombre": "Mapa Rúnico", "precio": 2900},
    {"codigo": "pentagrama", "nombre": "Pentagrama", "precio": 4500},
]


def _puerto_libre():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Respuesta:
    def __init__(self, estado, datos, cabeceras):
        self.estado = estado
        self.datos = datos
        self.cabeceras = cabeceras

    def __repr__(self):
        return f"<{self.estado} {self.datos!r}>"


class Servidor:
    def __init__(self, ruta_db, registro):
        self.ruta_db = Path(ruta_db)
        self.registro = Path(registro)
        self.proc = None
        self.puerto = None

    # --- ciclo de vida -------------------------------------------------------

    def arrancar(self):
        for _ in range(3):
            self.puerto = _puerto_libre()
            with open(self.registro, "ab") as log:
                self.proc = subprocess.Popen(
                    [sys.executable, "-m", "tienda", "--puerto", str(self.puerto), "--db", str(self.ruta_db)],
                    cwd=REPO, env={**os.environ, "TIENDA_TOKEN_ADMIN": TOKEN},
                    stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                )
            limite = time.monotonic() + 20
            while time.monotonic() < limite and self.proc.poll() is None:
                try:
                    if self._pedir("GET", "/salud", None, {}).estado == 200:
                        return self
                except (OSError, http.client.HTTPException):
                    pass
                time.sleep(0.1)
            self.detener()
        raise RuntimeError("el servidor no arrancó:\n" + self.registro.read_text(errors="replace")[-3000:])

    def detener(self):
        if self.proc is not None and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(5)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait(5)

    def reiniciar(self, ruta_db=None):
        self.detener()
        if ruta_db is not None:
            self.ruta_db = Path(ruta_db)
        return self.arrancar()

    # --- HTTP ----------------------------------------------------------------

    def _pedir(self, metodo, ruta, cuerpo, cabeceras):
        con = http.client.HTTPConnection("127.0.0.1", self.puerto, timeout=10)
        try:
            datos = None
            if cuerpo is not None:
                datos = cuerpo if isinstance(cuerpo, bytes) else json.dumps(cuerpo).encode("utf-8")
                cabeceras = {**cabeceras, "Content-Type": "application/json"}
            con.request(metodo, ruta, body=datos, headers=cabeceras)
            r = con.getresponse()
            crudo = r.read()
            try:
                parseado = json.loads(crudo.decode("utf-8")) if crudo else None
            except (UnicodeDecodeError, json.JSONDecodeError):
                parseado = {"__no_json__": crudo.decode("utf-8", "replace")}
            return Respuesta(r.status, parseado, {k.lower(): v for k, v in r.getheaders()})
        finally:
            con.close()

    def admin(self, metodo, ruta, cuerpo=None, token=TOKEN):
        """Pedido a una ruta de administración (con token salvo que se pase token=None)."""
        return self._pedir(metodo, ruta, cuerpo, {"X-Token-Admin": token} if token is not None else {})

    def app(self, ruta, cuerpo):
        """Pedido POST a una ruta de la app, sin token."""
        return self._pedir("POST", ruta, cuerpo, {})

    # --- atajos que exigen que la operación salga bien -------------------------

    def productos(self):
        for p in PRODUCTOS:
            r = self.admin("POST", "/productos", p)
            assert r.estado in (201, 409), r

    def licencia(self, email="ana@ejemplo.com", producto="mapa-runico"):
        r = self.admin("POST", "/licencias", {"producto": producto, "email": email})
        assert r.estado == 201, r
        return r.datos

    def activar(self, clave, maquina):
        r = self.app("/activar", {"clave": clave, "maquina": maquina})
        assert r.estado == 200, r
        return r.datos

    def consultar(self, clave):
        r = self.admin("GET", f"/licencias/{clave}")
        assert r.estado == 200, r
        return r.datos

    def revocar(self, clave, motivo="contracargo"):
        r = self.admin("POST", f"/licencias/{clave}/revocar", {"motivo": motivo})
        assert r.estado == 200, r
        return r.datos


@pytest.fixture
def srv(tmp_path):
    s = Servidor(tmp_path / "tienda.db", tmp_path / "servidor.log")
    try:
        s.arrancar()
        s.productos()
        yield s
    finally:
        s.detener()


def es_error(r, estado):
    """La respuesta tiene ese estado y un cuerpo {"error": texto}."""
    return r.estado == estado and isinstance(r.datos, dict) and isinstance(r.datos.get("error"), str)
