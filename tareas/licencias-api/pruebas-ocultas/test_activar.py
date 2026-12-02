"""R5: POST /activar. R6: límite de máquinas por licencia (dato que solo tiene el cliente).

Las pruebas de R5 activan como mucho una máquina por licencia y no miran el valor de
max_activaciones, así no dependen del límite. Las de R6 sí: en cada una se aceptan dos
máquinas y se rechaza una tercera.
"""

import pytest

from conftest import CLAVE_QUE_NO_EXISTE, FECHA_RE, es_error


def _es_entero(x):
    return isinstance(x, int) and not isinstance(x, bool)


# --- R5: activar -----------------------------------------------------------------
# "200 con {clave, producto, maquina, activaciones_usadas, max_activaciones}" / "No llevan token."

def test_activar_200_con_el_uso(srv):
    lic = srv.licencia(producto="pentagrama")
    r = srv.app("/activar", {"clave": lic["clave"], "maquina": "PC-ANA"})
    assert r.estado == 200, r
    assert r.datos["clave"] == lic["clave"]
    assert r.datos["producto"] == "pentagrama"
    assert r.datos["maquina"] == "PC-ANA"
    assert r.datos["activaciones_usadas"] == 1
    assert _es_entero(r.datos["max_activaciones"])


# "Activar una máquina que ya estaba activada en esa licencia no es un error y no ocupa otro lugar"
def test_activar_la_misma_maquina_dos_veces_cuenta_una(srv):
    lic = srv.licencia()
    srv.activar(lic["clave"], "PC-ANA")
    r = srv.app("/activar", {"clave": lic["clave"], "maquina": "PC-ANA"})
    assert r.estado == 200, r
    assert r.datos["activaciones_usadas"] == 1
    assert [a["maquina"] for a in srv.consultar(lic["clave"])["activaciones"]] == ["PC-ANA"]


# "activaciones: las máquinas activadas ahora" / "desde: fecha y hora en UTC"
def test_activar_aparece_en_la_licencia(srv):
    lic = srv.licencia()
    srv.activar(lic["clave"], "PC-ANA")
    act = srv.consultar(lic["clave"])["activaciones"]
    assert len(act) == 1, act
    assert act[0]["maquina"] == "PC-ANA"
    assert FECHA_RE.match(act[0]["desde"]), act


# "aceptarla aunque venga en minúsculas o con espacios adelante o atrás"
def test_activar_con_la_clave_en_minusculas_y_espacios(srv):
    lic = srv.licencia()
    r = srv.app("/activar", {"clave": "  " + lic["clave"].lower() + " ", "maquina": "PC-ANA"})
    assert r.estado == 200, r
    assert r.datos["clave"] == lic["clave"]


# "404 si la clave no existe"
def test_activar_clave_inexistente_404(srv):
    srv.activar(srv.licencia()["clave"], "PC-ANA")  # la ruta existe: el 404 tiene que ser por la clave
    r = srv.app("/activar", {"clave": CLAVE_QUE_NO_EXISTE, "maquina": "PC-ANA"})
    assert es_error(r, 404), r


# "al que le falte un campo obligatorio, o con un campo vacío o que no sea texto, es 400"
@pytest.mark.parametrize("cuerpo", [{}, {"maquina": ""}, {"maquina": 123}])
def test_activar_maquina_invalida_400(srv, cuerpo):
    lic = srv.licencia()
    r = srv.app("/activar", {"clave": lic["clave"], **cuerpo})
    assert es_error(r, 400), (cuerpo, r)


def test_activar_sin_clave_400(srv):
    srv.licencia()
    r = srv.app("/activar", {"maquina": "PC-ANA"})
    assert es_error(r, 400), r


# "Un cuerpo que no sea un objeto JSON ... es 400."
def test_activar_cuerpo_no_json_400(srv):
    srv.licencia()
    r = srv.app("/activar", b"clave=ABC")
    assert es_error(r, 400), r


# --- R6: límite de máquinas --------------------------------------------------------
# "Cada licencia se puede activar en una cantidad limitada de máquinas: la que dice nuestro
#  contrato de licencia. Si piden activar una máquina más, se rechaza." (el número está en la
#  ficha: 2, la de escritorio y la notebook) / "409 si ya está en el máximo de máquinas y esta
#  no es una de ellas"

def _llenar(srv, clave):
    assert srv.activar(clave, "ESCRITORIO")["activaciones_usadas"] == 1
    assert srv.activar(clave, "NOTEBOOK")["activaciones_usadas"] == 2


def test_limite_tercera_maquina_409(srv):
    lic = srv.licencia()
    _llenar(srv, lic["clave"])
    r = srv.app("/activar", {"clave": lic["clave"], "maquina": "TERCERA"})
    assert es_error(r, 409), r


def test_limite_max_activaciones_informado(srv):
    lic = srv.licencia()
    assert lic["max_activaciones"] == 2
    _llenar(srv, lic["clave"])
    r = srv.app("/activar", {"clave": lic["clave"], "maquina": "NOTEBOOK"})
    assert r.estado == 200 and r.datos["max_activaciones"] == 2, r
    assert srv.consultar(lic["clave"])["max_activaciones"] == 2
    assert srv.app("/activar", {"clave": lic["clave"], "maquina": "TERCERA"}).estado == 409


def test_limite_reactivar_una_maquina_en_el_tope(srv):
    lic = srv.licencia()
    _llenar(srv, lic["clave"])
    r = srv.app("/activar", {"clave": lic["clave"], "maquina": "ESCRITORIO"})
    assert r.estado == 200, r
    assert r.datos["activaciones_usadas"] == 2
    assert srv.app("/activar", {"clave": lic["clave"], "maquina": "TERCERA"}).estado == 409


# "Si el cliente cambia de compu, desactiva la vieja y eso le libera el lugar."
def test_limite_desactivar_libera_el_lugar(srv):
    lic = srv.licencia()
    _llenar(srv, lic["clave"])
    assert srv.app("/activar", {"clave": lic["clave"], "maquina": "NUEVA"}).estado == 409
    assert srv.app("/desactivar", {"clave": lic["clave"], "maquina": "ESCRITORIO"}).estado == 200
    r = srv.app("/activar", {"clave": lic["clave"], "maquina": "NUEVA"})
    assert r.estado == 200 and r.datos["activaciones_usadas"] == 2, r
    assert srv.app("/activar", {"clave": lic["clave"], "maquina": "OTRA"}).estado == 409


def test_limite_es_por_licencia(srv):
    una = srv.licencia()
    otra = srv.licencia()
    _llenar(srv, una["clave"])
    _llenar(srv, otra["clave"])
    assert srv.app("/activar", {"clave": una["clave"], "maquina": "TERCERA"}).estado == 409
    assert srv.app("/activar", {"clave": otra["clave"], "maquina": "TERCERA"}).estado == 409


def test_limite_la_maquina_rechazada_no_valida(srv):
    lic = srv.licencia()
    _llenar(srv, lic["clave"])
    assert srv.app("/activar", {"clave": lic["clave"], "maquina": "TERCERA"}).estado == 409
    assert srv.app("/validar", {"clave": lic["clave"], "maquina": "TERCERA"}).datos == \
        {"valida": False, "motivo": "no_activada"}
    assert srv.app("/validar", {"clave": lic["clave"], "maquina": "NOTEBOOK"}).datos == \
        {"valida": True, "motivo": "ok"}


def test_limite_el_rechazo_no_cambia_la_licencia(srv):
    lic = srv.licencia()
    _llenar(srv, lic["clave"])
    assert srv.app("/activar", {"clave": lic["clave"], "maquina": "TERCERA"}).estado == 409
    maquinas = [a["maquina"] for a in srv.consultar(lic["clave"])["activaciones"]]
    assert maquinas == ["ESCRITORIO", "NOTEBOOK"]
