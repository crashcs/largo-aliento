"""Servidor HTTP de la tienda: rutas, JSON y token de administración."""

import hmac
import json
import re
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


# --- licencias: administración ------------------------------------------------

def licencia_json(con, fila):
    return {
        "clave": fila["clave"],
        "producto": fila["producto"],
        "email": fila["email"],
        "estado": "revocada" if fila["revocada"] else "activa",
        "creada": fila["creada"],
        "revocada": fila["revocada"],
        "motivo_revocacion": fila["motivo_revocacion"],
        "max_activaciones": fila["max_activaciones"],
        "activaciones": db.activaciones_de(con, fila["id"]),
    }


def licencia_o_404(con, clave):
    fila = db.buscar_licencia(con, licencias.normalizar_clave(clave))
    if fila is None:
        raise ErrorHttp(404, "no existe esa licencia")
    return fila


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
        for _ in range(5):  # una clave repetida es casi imposible; si pasa, se genera otra
            clave = licencias.generar_clave()
            try:
                db.insertar_licencia(con, clave, producto, email, licencias.ahora(), licencias.MAX_ACTIVACIONES)
                break
            except db.YaExiste:
                continue
        else:
            raise ErrorHttp(500, "no se pudo generar una clave única")
        return 201, licencia_json(con, db.buscar_licencia(con, clave))


def consultar_licencia(h, clave):
    h.exigir_admin()
    with h.db() as con:
        return 200, licencia_json(con, licencia_o_404(con, clave))


def revocar_licencia(h, clave):
    h.exigir_admin()
    motivo = texto_obligatorio(h.leer_json(), "motivo")
    with h.db() as con:
        fila = licencia_o_404(con, clave)
        if not db.marcar_revocada(con, fila["id"], licencias.ahora(), motivo):
            raise ErrorHttp(409, "la licencia ya estaba revocada")
        return 200, licencia_json(con, db.buscar_licencia(con, fila["clave"]))


def licencias_de_cliente(h, email):
    h.exigir_admin()
    email = email.strip().lower()
    with h.db() as con:
        filas = db.licencias_de_email(con, email)
        return 200, {"email": email, "licencias": [licencia_json(con, f) for f in filas]}


# --- licencias: rutas de la app (sin token) -------------------------------------

def clave_y_maquina(h):
    datos = h.leer_json()
    clave = licencias.normalizar_clave(texto_obligatorio(datos, "clave"))
    return clave, texto_obligatorio(datos, "maquina")


def activar(h):
    clave, maquina = clave_y_maquina(h)
    with h.db() as con:
        con.execute("BEGIN IMMEDIATE")  # contar y agregar sin que otro pedido se meta en el medio
        try:
            fila = licencia_o_404(con, clave)
            if fila["revocada"]:
                raise ErrorHttp(403, "la licencia está revocada")
            maquinas = [a["maquina"] for a in db.activaciones_de(con, fila["id"])]
            if maquina not in maquinas:
                if len(maquinas) >= fila["max_activaciones"]:
                    raise ErrorHttp(409, f"la licencia ya está activada en {len(maquinas)} máquinas, "
                                         "el máximo; desactivá una primero")
                db.insertar_activacion(con, fila["id"], maquina, licencias.ahora())
            usadas = db.contar_activaciones(con, fila["id"])
            con.commit()
        except BaseException:
            con.rollback()
            raise
    return 200, {"clave": clave, "producto": fila["producto"], "maquina": maquina,
                 "activaciones_usadas": usadas, "max_activaciones": fila["max_activaciones"]}


def desactivar(h):
    clave, maquina = clave_y_maquina(h)
    with h.db() as con:
        fila = licencia_o_404(con, clave)
        if not db.borrar_activacion(con, fila["id"], maquina):
            raise ErrorHttp(404, "esa máquina no está activada en esta licencia")
        usadas = db.contar_activaciones(con, fila["id"])
    return 200, {"clave": clave, "activaciones_usadas": usadas, "max_activaciones": fila["max_activaciones"]}


def validar(h):
    clave, maquina = clave_y_maquina(h)
    with h.db() as con:
        fila = db.buscar_licencia(con, clave)
        maquinas = [a["maquina"] for a in db.activaciones_de(con, fila["id"])] if fila else []
    motivo = licencias.motivo_de_validez(fila, maquinas, maquina)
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
    ("POST", re.compile(r"^/licencias/([^/]+)/revocar$"), revocar_licencia),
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
