"""Servidor HTTP de la tienda: rutas, JSON y token de administración."""

import hmac
import json
import re
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

from . import db
from .licencias import http as licencias_http
from .rutas import Enrutador, ErrorHttp

__all__ = ["ErrorHttp", "Manejador", "servir"]

CODIGO_RE = re.compile(r"^[a-z0-9-]{1,40}$")

rutas = Enrutador()


class Manejador(BaseHTTPRequestHandler):
    server_version = "tienda/1.0"

    def do_GET(self):
        self._despachar("GET")

    def do_POST(self):
        self._despachar("POST")

    def _despachar(self, metodo):
        ruta = urlsplit(self.path).path
        try:
            funcion, parametros = rutas.resolver(metodo, ruta)
            if funcion is None:
                raise ErrorHttp(404, "ruta no encontrada")
            estado, datos = funcion(self, **parametros)
        except ErrorHttp as e:
            estado, datos = e.estado, {"error": e.mensaje}
        except Exception:  # noqa: BLE001 - un error inesperado no debe tirar el servidor
            self.log_error("error inesperado en %s %s", metodo, ruta)
            estado, datos = 500, {"error": "error interno"}
        self._responder(estado, datos)

    def _responder(self, estado, datos):
        cuerpo = json.dumps(datos, ensure_ascii=False).encode("utf-8")
        self.send_response(estado)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    # --- ayudas para las rutas ---------------------------------------------

    def leer_json(self):
        """El cuerpo del pedido como objeto JSON; 400 si no lo es."""
        largo = int(self.headers.get("Content-Length") or 0)
        crudo = self.rfile.read(largo) if largo else b""
        try:
            datos = json.loads(crudo.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise ErrorHttp(400, "el cuerpo no es JSON válido")
        if not isinstance(datos, dict):
            raise ErrorHttp(400, "se espera un objeto JSON")
        return datos

    def exigir_admin(self):
        token = self.headers.get("X-Token-Admin", "")
        if not hmac.compare_digest(token.encode("utf-8"), self.server.token_admin.encode("utf-8")):
            raise ErrorHttp(401, "falta el token de administración o es incorrecto")

    def db(self):
        return closing(db.conectar(self.server.ruta_db))


# --- rutas de productos ------------------------------------------------------

@rutas.ruta("GET", "/salud")
def salud(h):
    return 200, {"estado": "ok"}


@rutas.ruta("GET", "/productos")
def listar_productos(h):
    with h.db() as con:
        return 200, {"productos": db.listar_productos(con)}


@rutas.ruta("POST", "/productos")
def crear_producto(h):
    h.exigir_admin()
    datos = h.leer_json()
    codigo, nombre, precio = datos.get("codigo"), datos.get("nombre"), datos.get("precio")
    if not isinstance(codigo, str) or not CODIGO_RE.match(codigo):
        raise ErrorHttp(400, "codigo inválido (minúsculas, números y guiones, hasta 40)")
    if not isinstance(nombre, str) or not nombre.strip():
        raise ErrorHttp(400, "falta el nombre")
    if not isinstance(precio, int) or isinstance(precio, bool) or precio < 0:
        raise ErrorHttp(400, "precio inválido (entero, en centavos de dólar, 0 o más)")
    with h.db() as con:
        try:
            producto = db.crear_producto(con, codigo, nombre.strip(), precio)
        except db.YaExiste:
            raise ErrorHttp(409, f"ya existe el producto {codigo}")
    return 201, producto


# --- rutas de licencias ------------------------------------------------------

licencias_http.registrar(rutas)


def servir(host, puerto, ruta_db, token_admin):
    db.preparar(ruta_db)
    servidor = ThreadingHTTPServer((host, puerto), Manejador)
    servidor.ruta_db = ruta_db
    servidor.token_admin = token_admin
    print(f"tienda escuchando en http://{host}:{servidor.server_port}", flush=True)
    try:
        servidor.serve_forever()
    finally:
        servidor.server_close()
