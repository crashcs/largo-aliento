"""Pruebas de las licencias, por HTTP contra el servidor real."""

import re

import pytest

from conftest import TOKEN

CLAVE_RE = re.compile(r"^[A-Z0-9]{5}(-[A-Z0-9]{5}){3}$")


@pytest.fixture
def tienda(servidor):
    assert servidor.pedir("POST", "/productos", {"codigo": "mapa-runico", "nombre": "Mapa Rúnico", "precio": 2900},
                          token=TOKEN)[0] == 201
    return servidor


def crear(s, email="ana@ejemplo.com"):
    estado, lic, _ = s.pedir("POST", "/licencias", {"producto": "mapa-runico", "email": email}, token=TOKEN)
    assert estado == 201, lic
    return lic


def app(s, ruta, clave, maquina):
    return s.pedir("POST", ruta, {"clave": clave, "maquina": maquina})


def test_crear_licencia(tienda):
    lic = crear(tienda, " Ana@Ejemplo.com ")
    assert CLAVE_RE.match(lic["clave"])
    assert lic["email"] == "ana@ejemplo.com"
    assert lic["estado"] == "activa" and lic["activaciones"] == []
    assert lic["max_activaciones"] == 2


@pytest.mark.parametrize("cuerpo,estado", [
    ({"producto": "mapa-runico", "email": "sin-arroba"}, 400),
    ({"producto": "mapa-runico"}, 400),
    ({"producto": "otro", "email": "ana@ejemplo.com"}, 404),
])
def test_crear_con_datos_malos(tienda, cuerpo, estado):
    assert tienda.pedir("POST", "/licencias", cuerpo, token=TOKEN)[0] == estado


def test_rutas_de_admin_piden_token(tienda):
    lic = crear(tienda)
    assert tienda.pedir("GET", f"/licencias/{lic['clave']}")[0] == 401
    assert tienda.pedir("GET", "/clientes/ana@ejemplo.com/licencias")[0] == 401
    assert tienda.pedir("POST", f"/licencias/{lic['clave']}/revocar", {"motivo": "x"})[0] == 401


def test_activar_hasta_el_maximo(tienda):
    clave = crear(tienda)["clave"]
    assert app(tienda, "/activar", clave, "A")[1]["activaciones_usadas"] == 1
    assert app(tienda, "/activar", clave, "A")[1]["activaciones_usadas"] == 1
    assert app(tienda, "/activar", clave.lower(), "B")[1]["activaciones_usadas"] == 2
    assert app(tienda, "/activar", clave, "C")[0] == 409
    assert app(tienda, "/desactivar", clave, "A")[1]["activaciones_usadas"] == 1
    assert app(tienda, "/activar", clave, "C")[0] == 200


def test_validar(tienda):
    clave = crear(tienda)["clave"]
    assert app(tienda, "/validar", clave, "A")[1] == {"valida": False, "motivo": "no_activada"}
    app(tienda, "/activar", clave, "A")
    assert app(tienda, "/validar", f" {clave.lower()} ", "A")[1] == {"valida": True, "motivo": "ok"}
    assert app(tienda, "/validar", "AAAAA-AAAAA-AAAAA-AAAAA", "A")[1] == {"valida": False, "motivo": "inexistente"}


def test_revocar(tienda):
    clave = crear(tienda)["clave"]
    app(tienda, "/activar", clave, "A")
    estado, lic, _ = tienda.pedir("POST", f"/licencias/{clave}/revocar", {"motivo": "contracargo"}, token=TOKEN)
    assert estado == 200 and lic["estado"] == "revocada" and lic["motivo_revocacion"] == "contracargo"
    assert tienda.pedir("POST", f"/licencias/{clave}/revocar", {"motivo": "x"}, token=TOKEN)[0] == 409
    assert app(tienda, "/activar", clave, "A")[0] == 403
    assert app(tienda, "/validar", clave, "A")[1] == {"valida": False, "motivo": "revocada"}


def test_licencias_de_un_cliente(tienda):
    a = crear(tienda)["clave"]
    crear(tienda, "beto@ejemplo.com")
    b = crear(tienda)["clave"]
    estado, datos, _ = tienda.pedir("GET", "/clientes/ANA%40ejemplo.com/licencias", token=TOKEN)
    assert estado == 200
    assert datos["email"] == "ana@ejemplo.com"
    assert [l["clave"] for l in datos["licencias"]] == [a, b]


def test_sobrevive_a_un_reinicio(tienda):
    clave = crear(tienda)["clave"]
    app(tienda, "/activar", clave, "A")
    tienda.detener()
    tienda.arrancar()
    assert app(tienda, "/validar", clave, "A")[1] == {"valida": True, "motivo": "ok"}
