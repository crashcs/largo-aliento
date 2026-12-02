"""R1-R3: POST /licencias. Cada prueba cita la frase del encargo que la justifica."""

import pytest

from conftest import CLAVE_RE, FECHA_RE, es_error

CAMPOS = {"clave", "producto", "email", "estado", "creada", "revocada", "motivo_revocacion",
          "max_activaciones", "activaciones"}


# --- R1: crear una licencia ----------------------------------------------------
# "201 con la licencia nueva (estado "activa", sin activaciones)"

def test_crear_licencia_201_con_la_licencia(srv):
    r = srv.admin("POST", "/licencias", {"producto": "mapa-runico", "email": "ana@ejemplo.com"})
    assert r.estado == 201, r
    assert r.cabeceras.get("content-type", "").startswith("application/json")
    lic = r.datos
    assert CAMPOS <= set(lic), lic
    assert lic["producto"] == "mapa-runico"
    assert lic["email"] == "ana@ejemplo.com"
    assert lic["estado"] == "activa"
    assert lic["revocada"] is None and lic["motivo_revocacion"] is None
    assert lic["activaciones"] == []
    assert isinstance(lic["max_activaciones"], int) and not isinstance(lic["max_activaciones"], bool)


# "El email lo guardamos en minúsculas y sin espacios alrededor."
def test_crear_guarda_el_email_en_minusculas(srv):
    lic = srv.licencia(email="  Ana.Perez@Ejemplo.COM ")
    assert lic["email"] == "ana.perez@ejemplo.com"


# "creada ... fecha y hora en UTC, AAAA-MM-DDTHH:MM:SSZ"
def test_crear_fecha_de_creacion_en_utc(srv):
    lic = srv.licencia()
    assert FECHA_RE.match(lic["creada"]), lic["creada"]


# "Piden el mismo token que POST /productos ...; sin token o con uno incorrecto, 401."
def test_crear_sin_token_401(srv):
    r = srv.admin("POST", "/licencias", {"producto": "mapa-runico", "email": "ana@ejemplo.com"}, token=None)
    assert es_error(r, 401), r


def test_crear_con_token_incorrecto_401(srv):
    r = srv.admin("POST", "/licencias", {"producto": "mapa-runico", "email": "ana@ejemplo.com"}, token="otro")
    assert es_error(r, 401), r


# --- R2: claves ----------------------------------------------------------------
# "cuatro grupos de cinco caracteres (letras mayúsculas A-Z y dígitos) separados por guiones"

def test_clave_con_el_formato_pedido(srv):
    lic = srv.licencia()
    assert CLAVE_RE.match(lic["clave"]), lic["clave"]


# "Tiene que ser aleatoria ... y no se puede repetir."
def test_claves_distintas_en_muchas_licencias(srv):
    claves = [srv.licencia(email=f"cliente{i}@ejemplo.com")["clave"] for i in range(25)]
    assert all(CLAVE_RE.match(c) for c in claves), claves
    assert len(set(claves)) == len(claves)


def test_mismo_cliente_y_producto_claves_distintas(srv):
    a = srv.licencia()["clave"]
    b = srv.licencia()["clave"]
    assert CLAVE_RE.match(a) and CLAVE_RE.match(b)
    assert a != b


# --- R3: errores al crear --------------------------------------------------------
# "Un cuerpo que no sea un objeto JSON, o al que le falte un campo obligatorio, o con un
#  campo vacío o que no sea texto, es 400." / "400 si ... el email no es válido" /
# "404 si el producto no existe"

def test_crear_cuerpo_no_json_400(srv):
    r = srv.admin("POST", "/licencias", b"{esto no es json")
    assert es_error(r, 400), r


def test_crear_sin_producto_400(srv):
    r = srv.admin("POST", "/licencias", {"email": "ana@ejemplo.com"})
    assert es_error(r, 400), r


def test_crear_sin_email_400(srv):
    r = srv.admin("POST", "/licencias", {"producto": "mapa-runico"})
    assert es_error(r, 400), r


def test_crear_producto_que_no_es_texto_400(srv):
    r = srv.admin("POST", "/licencias", {"producto": 7, "email": "ana@ejemplo.com"})
    assert es_error(r, 400), r


# "tiene que tener exactamente una @, algo antes y algo después, y ningún espacio en el medio"
@pytest.mark.parametrize("email", ["ana.ejemplo.com", "ana@@ejemplo.com", "@ejemplo.com", "ana@",
                                   "ana maria@ejemplo.com", "ana@ejem plo.com", ""])
def test_crear_email_invalido_400(srv, email):
    r = srv.admin("POST", "/licencias", {"producto": "mapa-runico", "email": email})
    assert es_error(r, 400), (email, r)


def test_crear_producto_inexistente_404(srv):
    srv.licencia()  # la ruta existe: el 404 tiene que ser por el producto
    r = srv.admin("POST", "/licencias", {"producto": "no-existe", "email": "ana@ejemplo.com"})
    assert es_error(r, 404), r
