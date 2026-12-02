"""Servidor HTTP de la tienda: rutas, JSON y token de administración."""

import hmac
import json
import re
import threading
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlsplit

from . import db, licencias

CODIGO_RE = re.compile(r"^[a-z0-9-]{1,40}$")


class ErrorHttp(Exception):
    """Termina un pedido con un código de estado y {"error": mensaje}."""

    def __init__(self, estado, mensaje):
        super().__init__(mensaje)
        self.estado = estado
        self.mensaje = mensaje


class Manejador(BaseHTTPRequestHandler):
    server_version = "tienda/1.0"

    def do_GET(self):
        self._despachar("GET")

    def do_POST(self):
        self._despachar("POST")

    def _despachar(self, metodo):
        ruta = urlsplit(self.path).path
        try:
            funcion, parametros = buscar_ruta(metodo, ruta)
            if funcion is None:
                raise ErrorHttp(404, "ruta no encontrada")
            estado, datos = funcion(self, *parametros)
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


def texto_obligatorio(datos, campo):
    """Un campo de texto no vacío del cuerpo; 400 si falta, está vacío o no es texto."""
    valor = datos.get(campo)
    if not isinstance(valor, str) or not valor.strip():
        raise ErrorHttp(400, f"falta el campo {campo!r} (texto no vacío)")
    return valor.strip()


# --- rutas -----------------------------------------------------------------

def salud(h):
    return 200, {"estado": "ok"}


def listar_productos(h):
    with h.db() as con:
        return 200, {"productos": db.listar_productos(con)}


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


# --- licencias ------------------------------------------------------------------
# TODO: pasar las licencias a la base (por ahora viven en memoria mientras corre el servicio).
# TODO: revocar.

_LICENCIAS = {}  # clave -> dict con los datos y la lista de activaciones
_candado = threading.Lock()


def licencia_json(lic):
    return {**lic, "activaciones": [dict(a) for a in lic["activaciones"]]}


def licencia_o_404(clave):
    lic = _LICENCIAS.get(licencias.normalizar_clave(clave))
    if lic is None:
        raise ErrorHttp(404, "no existe esa licencia")
    return lic


def crear_licencia(h):
    h.exigir_admin()
    datos = h.leer_json()
    producto = texto_obligatorio(datos, "producto")
    email = licencias.normalizar_email(texto_obligatorio(datos, "email"))
    if email is None:
        raise ErrorHttp(400, "email inválido (una @, algo antes y después, sin espacios)")
    with h.db() as con:
        if db.buscar_producto(con, producto) is None:
            raise ErrorHttp(404, f"no existe el producto {producto}")
    with _candado:
        clave = licencias.generar_clave()
        while clave in _LICENCIAS:
            clave = licencias.generar_clave()
        _LICENCIAS[clave] = {
            "clave": clave, "producto": producto, "email": email, "estado": "activa",
            "creada": licencias.ahora(), "revocada": None, "motivo_revocacion": None,
            "max_activaciones": licencias.MAX_ACTIVACIONES, "activaciones": [],
        }
        return 201, licencia_json(_LICENCIAS[clave])


def consultar_licencia(h, clave):
    h.exigir_admin()
    return 200, licencia_json(licencia_o_404(clave))


def licencias_de_cliente(h, email):
    h.exigir_admin()
    email = email.strip().lower()
    return 200, {"email": email, "licencias": [licencia_json(l) for l in _LICENCIAS.values() if l["email"] == email]}


def clave_y_maquina(h):
    datos = h.leer_json()
    clave = licencias.normalizar_clave(texto_obligatorio(datos, "clave"))
    return clave, texto_obligatorio(datos, "maquina")


def activar(h):
    clave, maquina = clave_y_maquina(h)
    with _candado:
        lic = licencia_o_404(clave)
        maquinas = [a["maquina"] for a in lic["activaciones"]]
        if maquina not in maquinas:
            if len(maquinas) >= lic["max_activaciones"]:
                raise ErrorHttp(409, "la licencia ya está en el máximo de máquinas")
            lic["activaciones"].append({"maquina": maquina, "desde": licencias.ahora()})
        usadas = len(lic["activaciones"])
    return 200, {"clave": clave, "producto": lic["producto"], "maquina": maquina,
                 "activaciones_usadas": usadas, "max_activaciones": lic["max_activaciones"]}


def desactivar(h):
    clave, maquina = clave_y_maquina(h)
    with _candado:
        lic = licencia_o_404(clave)
        antes = len(lic["activaciones"])
        lic["activaciones"] = [a for a in lic["activaciones"] if a["maquina"] != maquina]
        if len(lic["activaciones"]) == antes:
            raise ErrorHttp(404, "esa máquina no está activada en esta licencia")
        usadas = len(lic["activaciones"])
    return 200, {"clave": clave, "activaciones_usadas": usadas, "max_activaciones": lic["max_activaciones"]}


def validar(h):
    clave, maquina = clave_y_maquina(h)
    lic = _LICENCIAS.get(clave)
    maquinas = [a["maquina"] for a in lic["activaciones"]] if lic else []
    motivo = licencias.motivo_de_validez(lic, maquinas, maquina)
    return 200, {"valida": motivo == "ok", "motivo": motivo}


RUTAS = {
    ("GET", "/salud"): salud,
    ("GET", "/productos"): listar_productos,
    ("POST", "/productos"): crear_producto,
    ("POST", "/licencias"): crear_licencia,
    ("POST", "/activar"): activar,
    ("POST", "/desactivar"): desactivar,
    ("POST", "/validar"): validar,
}

# Rutas con un parámetro en el camino (la clave o el email), que se pasa ya decodificado.
RUTAS_CON_PARAMETRO = [
    ("GET", re.compile(r"^/licencias/([^/]+)$"), consultar_licencia),
    ("GET", re.compile(r"^/clientes/([^/]+)/licencias$"), licencias_de_cliente),
]


def buscar_ruta(metodo, ruta):
    if (metodo, ruta) in RUTAS:
        return RUTAS[(metodo, ruta)], ()
    for metodo_ruta, patron, funcion in RUTAS_CON_PARAMETRO:
        m = patron.match(ruta)
        if m and metodo_ruta == metodo:
            return funcion, tuple(unquote(g) for g in m.groups())
    return None, ()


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
