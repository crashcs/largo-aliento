"""Las rutas de licencias por HTTP: códigos de estado, token y forma del JSON."""

import pytest

from conftest import TOKEN


@pytest.fixture
def tienda(servidor):
    servidor.pedir("POST", "/productos", {"codigo": "pentagrama", "nombre": "Pentagrama", "precio": 4500},
                   token=TOKEN)
    return servidor


def test_flujo_completo(tienda):
    estado, lic, _ = tienda.pedir("POST", "/licencias", {"producto": "pentagrama", "email": "ana@ejemplo.com"},
                                  token=TOKEN)
    assert estado == 201
    clave = lic["clave"]
    estado, uso, _ = tienda.pedir("POST", "/activar", {"clave": clave, "maquina": "PC"})
    assert estado == 200 and uso["activaciones_usadas"] == 1 and uso["max_activaciones"] == 2
    estado, lic, _ = tienda.pedir("GET", f"/licencias/{clave.lower()}", token=TOKEN)
    assert estado == 200 and [a["maquina"] for a in lic["activaciones"]] == ["PC"]
    estado, lic, _ = tienda.pedir("POST", f"/licencias/{clave}/revocar", {"motivo": "contracargo"}, token=TOKEN)
    assert estado == 200 and lic["estado"] == "revocada"
    assert tienda.pedir("POST", "/activar", {"clave": clave, "maquina": "PC"})[0] == 403


def test_errores_http(tienda):
    assert tienda.pedir("POST", "/licencias", {"producto": "pentagrama", "email": "ana@ejemplo.com"})[0] == 401
    assert tienda.pedir("POST", "/licencias", b"no json", token=TOKEN)[0] == 400
    assert tienda.pedir("POST", "/activar", {"clave": "X"})[0] == 400
    assert tienda.pedir("POST", "/activar", {"clave": "AAAAA-AAAAA-AAAAA-AAAAA", "maquina": "PC"})[0] == 404
    assert tienda.pedir("GET", "/clientes/nadie%40ejemplo.com/licencias", token=TOKEN)[1] == \
        {"email": "nadie@ejemplo.com", "licencias": []}
