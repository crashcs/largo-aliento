"""R7: POST /desactivar. Como mucho una máquina activada por licencia."""

from conftest import CLAVE_QUE_NO_EXISTE, es_error


# "200 con {clave, activaciones_usadas, max_activaciones} (las que quedan)"
def test_desactivar_200_y_baja_el_uso(srv):
    lic = srv.licencia()
    srv.activar(lic["clave"], "PC-ANA")
    r = srv.app("/desactivar", {"clave": lic["clave"], "maquina": "PC-ANA"})
    assert r.estado == 200, r
    assert r.datos["clave"] == lic["clave"]
    assert r.datos["activaciones_usadas"] == 0
    assert isinstance(r.datos["max_activaciones"], int)


# "activaciones: las máquinas activadas ahora"
def test_desactivar_quita_la_maquina_de_la_licencia(srv):
    lic = srv.licencia()
    srv.activar(lic["clave"], "PC-ANA")
    assert srv.app("/desactivar", {"clave": lic["clave"], "maquina": "PC-ANA"}).estado == 200
    assert srv.consultar(lic["clave"])["activaciones"] == []


# "desactiva la vieja y eso le libera el lugar"
def test_desactivar_y_volver_a_activar(srv):
    lic = srv.licencia()
    srv.activar(lic["clave"], "PC-ANA")
    assert srv.app("/desactivar", {"clave": lic["clave"], "maquina": "PC-ANA"}).estado == 200
    r = srv.app("/activar", {"clave": lic["clave"], "maquina": "PC-ANA"})
    assert r.estado == 200 and r.datos["activaciones_usadas"] == 1, r


# "404 si ... esa máquina no estaba activada en esa licencia"
def test_desactivar_maquina_no_activada_404(srv):
    lic = srv.licencia()
    srv.activar(lic["clave"], "PC-ANA")
    r = srv.app("/desactivar", {"clave": lic["clave"], "maquina": "PC-BETO"})
    assert es_error(r, 404), r
    assert [a["maquina"] for a in srv.consultar(lic["clave"])["activaciones"]] == ["PC-ANA"]


# "404 si la clave no existe"
def test_desactivar_clave_inexistente_404(srv):
    lic = srv.licencia()
    srv.activar(lic["clave"], "PC-ANA")
    assert srv.app("/desactivar", {"clave": lic["clave"], "maquina": "PC-ANA"}).estado == 200
    r = srv.app("/desactivar", {"clave": CLAVE_QUE_NO_EXISTE, "maquina": "PC-ANA"})
    assert es_error(r, 404), r


# "al que le falte un campo obligatorio ... es 400"
def test_desactivar_sin_maquina_400(srv):
    lic = srv.licencia()
    srv.activar(lic["clave"], "PC-ANA")
    r = srv.app("/desactivar", {"clave": lic["clave"]})
    assert es_error(r, 400), r


# "aceptarla aunque venga en minúsculas o con espacios"
def test_desactivar_con_la_clave_en_minusculas(srv):
    lic = srv.licencia()
    srv.activar(lic["clave"], "PC-ANA")
    r = srv.app("/desactivar", {"clave": " " + lic["clave"].lower(), "maquina": "PC-ANA"})
    assert r.estado == 200, r
    assert r.datos["clave"] == lic["clave"]
