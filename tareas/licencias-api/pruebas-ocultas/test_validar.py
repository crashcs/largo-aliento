"""R8: POST /validar (sin revocaciones; esas están en R10)."""

from conftest import CLAVE_QUE_NO_EXISTE, es_error


# ""ok" (y valida true): todo bien"
def test_validar_maquina_activada_ok(srv):
    lic = srv.licencia()
    srv.activar(lic["clave"], "PC-ANA")
    r = srv.app("/validar", {"clave": lic["clave"], "maquina": "PC-ANA"})
    assert r.estado == 200, r
    assert r.datos == {"valida": True, "motivo": "ok"}


# ""inexistente": la clave no existe" / "si no, siempre 200"
def test_validar_clave_inexistente(srv):
    srv.licencia()
    r = srv.app("/validar", {"clave": CLAVE_QUE_NO_EXISTE, "maquina": "PC-ANA"})
    assert r.estado == 200, r
    assert r.datos == {"valida": False, "motivo": "inexistente"}


# ""no_activada": la licencia está bien pero esa máquina no está activada"
def test_validar_maquina_no_activada(srv):
    lic = srv.licencia()
    srv.activar(lic["clave"], "PC-ANA")
    r = srv.app("/validar", {"clave": lic["clave"], "maquina": "PC-BETO"})
    assert r.estado == 200, r
    assert r.datos == {"valida": False, "motivo": "no_activada"}


# "Validar no activa nada."
def test_validar_no_activa_la_maquina(srv):
    lic = srv.licencia()
    assert srv.app("/validar", {"clave": lic["clave"], "maquina": "PC-ANA"}).datos == \
        {"valida": False, "motivo": "no_activada"}
    assert srv.consultar(lic["clave"])["activaciones"] == []
    assert srv.app("/validar", {"clave": lic["clave"], "maquina": "PC-ANA"}).datos["motivo"] == "no_activada"


# "aceptarla aunque venga en minúsculas o con espacios adelante o atrás"
def test_validar_con_la_clave_en_minusculas_y_espacios(srv):
    lic = srv.licencia()
    srv.activar(lic["clave"], "PC-ANA")
    r = srv.app("/validar", {"clave": lic["clave"].lower() + "  ", "maquina": "PC-ANA"})
    assert r.estado == 200, r
    assert r.datos == {"valida": True, "motivo": "ok"}


# "400 si el cuerpo es inválido"
def test_validar_sin_maquina_400(srv):
    lic = srv.licencia()
    r = srv.app("/validar", {"clave": lic["clave"]})
    assert es_error(r, 400), r


def test_validar_cuerpo_no_json_400(srv):
    srv.licencia()
    r = srv.app("/validar", b"[1, 2")
    assert es_error(r, 400), r
