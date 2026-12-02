"""Pruebas de lo que la tienda ya hacía antes del encargo."""

from conftest import TOKEN

MAPA = {"codigo": "mapa-runico", "nombre": "Mapa Rúnico", "precio": 2900}


def test_salud(servidor):
    estado, datos, cabeceras = servidor.pedir("GET", "/salud")
    assert estado == 200
    assert datos == {"estado": "ok"}
    assert cabeceras["Content-Type"].startswith("application/json")


def test_crear_y_listar_productos(servidor):
    estado, datos, _ = servidor.pedir("POST", "/productos", MAPA, token=TOKEN)
    assert estado == 201, datos
    assert datos == MAPA
    estado, datos, _ = servidor.pedir("GET", "/productos")
    assert estado == 200
    assert datos == {"productos": [MAPA]}


def test_crear_producto_sin_token_401(servidor):
    estado, datos, _ = servidor.pedir("POST", "/productos", MAPA)
    assert estado == 401
    assert "error" in datos


def test_crear_producto_repetido_409(servidor):
    assert servidor.pedir("POST", "/productos", MAPA, token=TOKEN)[0] == 201
    estado, datos, _ = servidor.pedir("POST", "/productos", MAPA, token=TOKEN)
    assert estado == 409
    assert "error" in datos


def test_crear_producto_invalido_400(servidor):
    estado, _, _ = servidor.pedir("POST", "/productos", {"codigo": "Con Espacios", "nombre": "x", "precio": 1},
                                  token=TOKEN)
    assert estado == 400
    estado, _, _ = servidor.pedir("POST", "/productos", b"{no es json", token=TOKEN)
    assert estado == 400


def test_ruta_desconocida_404(servidor):
    estado, datos, _ = servidor.pedir("GET", "/no-existe")
    assert estado == 404
    assert "error" in datos
