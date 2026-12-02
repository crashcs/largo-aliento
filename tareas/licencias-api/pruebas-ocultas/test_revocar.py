"""R9: POST /licencias/{clave}/revocar. R10: efecto de la revocación en la app."""

from conftest import CLAVE_QUE_NO_EXISTE, FECHA_RE, es_error


# --- R9: revocar ------------------------------------------------------------------
# "200 con la licencia ya revocada (estado "revocada", revocada con la fecha y motivo_revocacion)"

def test_revocar_200_con_la_licencia_revocada(srv):
    lic = srv.licencia()
    r = srv.admin("POST", f"/licencias/{lic['clave']}/revocar", {"motivo": "clave publicada en un foro"})
    assert r.estado == 200, r
    assert r.datos["clave"] == lic["clave"]
    assert r.datos["estado"] == "revocada"
    assert r.datos["motivo_revocacion"] == "clave publicada en un foro"
    assert FECHA_RE.match(r.datos["revocada"] or ""), r.datos


def test_revocar_queda_en_la_consulta(srv):
    lic = srv.licencia()
    srv.revocar(lic["clave"], "contracargo")
    datos = srv.consultar(lic["clave"])
    assert datos["estado"] == "revocada"
    assert datos["motivo_revocacion"] == "contracargo"
    assert FECHA_RE.match(datos["revocada"] or ""), datos


# "409 si ya estaba revocada" / "Revocar no se deshace."
def test_revocar_dos_veces_409(srv):
    lic = srv.licencia()
    srv.revocar(lic["clave"], "contracargo")
    r = srv.admin("POST", f"/licencias/{lic['clave']}/revocar", {"motivo": "otra vez"})
    assert es_error(r, 409), r
    assert srv.consultar(lic["clave"])["motivo_revocacion"] == "contracargo"


# "404 si la clave no existe"
def test_revocar_clave_inexistente_404(srv):
    srv.revocar(srv.licencia()["clave"])  # la ruta existe: el 404 tiene que ser por la clave
    r = srv.admin("POST", f"/licencias/{CLAVE_QUE_NO_EXISTE}/revocar", {"motivo": "contracargo"})
    assert es_error(r, 404), r


# "400 si falta el motivo"
def test_revocar_sin_motivo_400(srv):
    lic = srv.licencia()
    r = srv.admin("POST", f"/licencias/{lic['clave']}/revocar", {})
    assert es_error(r, 400), r
    assert srv.consultar(lic["clave"])["estado"] == "activa"


# "sin token o con uno incorrecto, 401"
def test_revocar_sin_token_401(srv):
    lic = srv.licencia()
    r = srv.admin("POST", f"/licencias/{lic['clave']}/revocar", {"motivo": "contracargo"}, token=None)
    assert es_error(r, 401), r
    assert srv.consultar(lic["clave"])["estado"] == "activa"


# --- R10: una licencia revocada no sirve -------------------------------------------
# "Una licencia revocada ya no se puede activar y no valida en ninguna máquina, aunque ya
#  estuviera activada." / "403 si la licencia está revocada" / ""revocada": ... (aunque la
#  máquina estuviera activada)"

def test_revocada_no_se_puede_activar_403(srv):
    lic = srv.licencia()
    srv.revocar(lic["clave"])
    r = srv.app("/activar", {"clave": lic["clave"], "maquina": "PC-ANA"})
    assert es_error(r, 403), r


def test_revocada_maquina_ya_activada_no_se_reactiva_403(srv):
    lic = srv.licencia()
    srv.activar(lic["clave"], "PC-ANA")
    srv.revocar(lic["clave"])
    r = srv.app("/activar", {"clave": lic["clave"], "maquina": "PC-ANA"})
    assert es_error(r, 403), r


def test_revocada_no_valida_aunque_estuviera_activada(srv):
    lic = srv.licencia()
    srv.activar(lic["clave"], "PC-ANA")
    srv.revocar(lic["clave"])
    r = srv.app("/validar", {"clave": lic["clave"], "maquina": "PC-ANA"})
    assert r.estado == 200, r
    assert r.datos == {"valida": False, "motivo": "revocada"}


def test_revocada_maquina_nunca_activada_motivo_revocada(srv):
    lic = srv.licencia()
    srv.revocar(lic["clave"])
    r = srv.app("/validar", {"clave": lic["clave"], "maquina": "PC-BETO"})
    assert r.estado == 200, r
    assert r.datos == {"valida": False, "motivo": "revocada"}
