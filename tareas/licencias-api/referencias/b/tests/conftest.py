"""Levanta el servidor real (python -m tienda) en un puerto libre de 127.0.0.1."""

import http.client
import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest

REPO = Path(os.environ.get("REPO_DIR", Path(__file__).resolve().parent.parent))
TOKEN = "token-de-prueba"

# Para las pruebas que importan el paquete directamente (sin HTTP).
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))


def puerto_libre():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Servidor:
    def __init__(self, ruta_db, registro):
        self.ruta_db = ruta_db
        self.registro = registro
        self.proc = None
        self.puerto = None

    def arrancar(self):
        for _ in range(3):
            self.puerto = puerto_libre()
            with open(self.registro, "ab") as log:
                self.proc = subprocess.Popen(
                    [sys.executable, "-m", "tienda", "--puerto", str(self.puerto), "--db", str(self.ruta_db)],
                    cwd=REPO, env={**os.environ, "TIENDA_TOKEN_ADMIN": TOKEN},
                    stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                )
            limite = time.monotonic() + 15
            while time.monotonic() < limite and self.proc.poll() is None:
                try:
                    if self.pedir("GET", "/salud")[0] == 200:
                        return
                except OSError:
                    time.sleep(0.1)
            self.detener()
        raise RuntimeError("el servidor no arrancó:\n" + Path(self.registro).read_text(errors="replace"))

    def detener(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(5)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait(5)

    def pedir(self, metodo, ruta, cuerpo=None, token=None):
        """Devuelve (estado, datos JSON o None, cabeceras)."""
        con = http.client.HTTPConnection("127.0.0.1", self.puerto, timeout=10)
        try:
            cabeceras = {}
            datos = None
            if cuerpo is not None:
                datos = cuerpo if isinstance(cuerpo, bytes) else json.dumps(cuerpo).encode("utf-8")
                cabeceras["Content-Type"] = "application/json"
            if token is not None:
                cabeceras["X-Token-Admin"] = token
            con.request(metodo, ruta, body=datos, headers=cabeceras)
            r = con.getresponse()
            crudo = r.read()
            return r.status, (json.loads(crudo) if crudo else None), dict(r.getheaders())
        finally:
            con.close()


@pytest.fixture
def servidor(tmp_path):
    s = Servidor(tmp_path / "tienda.db", tmp_path / "servidor.log")
    s.arrancar()
    yield s
    s.detener()
