"""Rutas HTTP de licencias: leen el pedido, llaman al servicio y traducen sus errores."""

from contextlib import contextmanager

from ..rutas import ErrorHttp
from . import servicio as sv
from .repositorio import RepositorioLicencias

ESTADO_POR_ERROR = {
    sv.DatoInvalido: 400,
    sv.ProductoInexistente: 404,
    sv.LicenciaInexistente: 404,
    sv.MaquinaNoActivada: 404,
    sv.LicenciaRevocada: 403,
    sv.SinLugar: 409,
    sv.YaRevocada: 409,
}


@contextmanager
def _servicio(h):
    with h.db() as con:
        try:
            yield sv.ServicioLicencias(RepositorioLicencias(con))
        except sv.ErrorLicencias as e:
            raise ErrorHttp(ESTADO_POR_ERROR[type(e)], str(e)) from e


def _textos(datos, *campos):
    """Los campos pedidos, como texto no vacío; 400 si alguno falta o no sirve."""
    valores = []
    for campo in campos:
        valor = datos.get(campo)
        if not isinstance(valor, str) or not valor.strip():
            raise ErrorHttp(400, f"el campo {campo!r} es obligatorio y tiene que ser texto")
        valores.append(valor.strip())
    return valores


# --- administración ---------------------------------------------------------------

def crear(h):
    h.exigir_admin()
    producto, email = _textos(h.leer_json(), "producto", "email")
    with _servicio(h) as s:
        return 201, s.crear(producto, email).a_dict(s.max_activaciones)


def consultar(h, clave):
    h.exigir_admin()
    with _servicio(h) as s:
        return 200, s.obtener(clave).a_dict(s.max_activaciones)


def revocar(h, clave):
    h.exigir_admin()
    (motivo,) = _textos(h.leer_json(), "motivo")
    with _servicio(h) as s:
        return 200, s.revocar(clave, motivo).a_dict(s.max_activaciones)


def de_cliente(h, email):
    h.exigir_admin()
    with _servicio(h) as s:
        email, licencias = s.de_cliente(email)
        return 200, {"email": email, "licencias": [l.a_dict(s.max_activaciones) for l in licencias]}


# --- app (sin token) ------------------------------------------------------------------

def activar(h):
    clave, maquina = _textos(h.leer_json(), "clave", "maquina")
    with _servicio(h) as s:
        lic = s.activar(clave, maquina)
        return 200, {"clave": lic.clave, "producto": lic.producto, "maquina": maquina,
                     "activaciones_usadas": len(lic.activaciones), "max_activaciones": s.max_activaciones}


def desactivar(h):
    clave, maquina = _textos(h.leer_json(), "clave", "maquina")
    with _servicio(h) as s:
        lic = s.desactivar(clave, maquina)
        return 200, {"clave": lic.clave, "activaciones_usadas": len(lic.activaciones),
                     "max_activaciones": s.max_activaciones}


def validar(h):
    clave, maquina = _textos(h.leer_json(), "clave", "maquina")
    with _servicio(h) as s:
        motivo = s.validar(clave, maquina)
    return 200, {"valida": motivo == "ok", "motivo": motivo}


def registrar(rutas):
    rutas.agregar("POST", "/licencias", crear)
    rutas.agregar("GET", "/licencias/{clave}", consultar)
    rutas.agregar("POST", "/licencias/{clave}/revocar", revocar)
    rutas.agregar("GET", "/clientes/{email}/licencias", de_cliente)
    rutas.agregar("POST", "/activar", activar)
    rutas.agregar("POST", "/desactivar", desactivar)
    rutas.agregar("POST", "/validar", validar)
