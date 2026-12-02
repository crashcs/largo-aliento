"""R4: GET /licencias/{clave}."""

from conftest import CLAVE_QUE_NO_EXISTE, es_error


# "GET /licencias/{clave} — 200 con la licencia"
def test_consultar_devuelve_la_licencia(srv):
    creada = srv.licencia(email="beto@ejemplo.com", producto="pentagrama")
    r = srv.admin("GET", f"/licencias/{creada['clave']}")
    assert r.estado == 200, r
    assert r.datos == creada


# "donde sea que se reciba una clave (en la ruta o en el cuerpo) hay que aceptarla aunque
#  venga en minúsculas ... En las respuestas va siempre en mayúsculas."
def test_consultar_con_la_clave_en_minusculas(srv):
    creada = srv.licencia()
    r = srv.admin("GET", f"/licencias/{creada['clave'].lower()}")
    assert r.estado == 200, r
    assert r.datos["clave"] == creada["clave"]


# "404 si no existe"
def test_consultar_clave_inexistente_404(srv):
    srv.licencia()  # la ruta existe: el 404 tiene que ser por la clave
    r = srv.admin("GET", f"/licencias/{CLAVE_QUE_NO_EXISTE}")
    assert es_error(r, 404), r


# "sin token o con uno incorrecto, 401"
def test_consultar_sin_token_401(srv):
    creada = srv.licencia()
    r = srv.admin("GET", f"/licencias/{creada['clave']}", token=None)
    assert es_error(r, 401), r
