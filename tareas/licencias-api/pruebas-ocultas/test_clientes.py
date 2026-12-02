"""R11: GET /clientes/{email}/licencias."""

from conftest import es_error


# "todas sus licencias completas, de todos los productos ..., en el orden en que se crearon"
def test_listar_licencias_del_cliente_en_orden(srv):
    a = srv.licencia(email="ana@ejemplo.com", producto="pentagrama")
    b = srv.licencia(email="ana@ejemplo.com", producto="mapa-runico")
    c = srv.licencia(email="ana@ejemplo.com", producto="pentagrama")
    r = srv.admin("GET", "/clientes/ana@ejemplo.com/licencias")
    assert r.estado == 200, r
    assert r.datos["email"] == "ana@ejemplo.com"
    assert [l["clave"] for l in r.datos["licencias"]] == [a["clave"], b["clave"], c["clave"]]
    assert r.datos["licencias"][0] == srv.consultar(a["clave"])


# "las licencias de un cliente"
def test_listar_solo_las_de_ese_email(srv):
    srv.licencia(email="beto@ejemplo.com")
    mia = srv.licencia(email="ana@ejemplo.com")
    srv.licencia(email="ana@otro.com")
    r = srv.admin("GET", "/clientes/ana@ejemplo.com/licencias")
    assert r.estado == 200, r
    assert [l["clave"] for l in r.datos["licencias"]] == [mia["clave"]]


# "El email de la ruta puede venir con mayúsculas" / "el email normalizado (minúsculas)"
def test_listar_email_en_mayusculas(srv):
    lic = srv.licencia(email="Ana@Ejemplo.com")
    r = srv.admin("GET", "/clientes/ANA@EJEMPLO.COM/licencias")
    assert r.estado == 200, r
    assert r.datos["email"] == "ana@ejemplo.com"
    assert [l["clave"] for l in r.datos["licencias"]] == [lic["clave"]]


# "o codificado como en cualquier URL (ana%40ejemplo.com)"
def test_listar_email_codificado(srv):
    lic = srv.licencia(email="ana+juegos@ejemplo.com")
    r = srv.admin("GET", "/clientes/ana%2Bjuegos%40ejemplo.com/licencias")
    assert r.estado == 200, r
    assert [l["clave"] for l in r.datos["licencias"]] == [lic["clave"]]


# "Si ese email no tiene licencias, 200 con la lista vacía."
def test_listar_email_sin_licencias(srv):
    srv.licencia(email="ana@ejemplo.com")
    r = srv.admin("GET", "/clientes/nadie@ejemplo.com/licencias")
    assert r.estado == 200, r
    assert r.datos == {"email": "nadie@ejemplo.com", "licencias": []}


# "sin token o con uno incorrecto, 401"
def test_listar_sin_token_401(srv):
    srv.licencia(email="ana@ejemplo.com")
    r = srv.admin("GET", "/clientes/ana@ejemplo.com/licencias", token="incorrecto")
    assert es_error(r, 401), r
