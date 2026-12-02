# tienda

Servicio HTTP chico de la tienda: productos y licencias de nuestras apps.
Solo biblioteca estándar de Python (http.server + sqlite3).

## Arranque

```
TIENDA_TOKEN_ADMIN=<token> python -m tienda --puerto 8080 --db tienda.db
```

- `--host`: por defecto `127.0.0.1`.
- `--puerto`: por defecto `8080`.
- `--db`: archivo SQLite; se crea si no existe. Todo lo que guarda el servicio va ahí.
- `TIENDA_TOKEN_ADMIN`: token de las rutas de administración. Sin él, el servicio no arranca.

## Rutas

Todas responden JSON (`Content-Type: application/json; charset=utf-8`). Los errores son `{"error": "texto"}`.

| Ruta | Quién | Respuesta |
|---|---|---|
| `GET /salud` | cualquiera | `200 {"estado": "ok"}` |
| `GET /productos` | cualquiera | `200 {"productos": [{"codigo", "nombre", "precio"}]}`, por código |
| `POST /productos` | admin | `201` con el producto; `400` si el cuerpo es inválido; `401` sin token; `409` si el código ya existe |

Admin = cabecera `X-Token-Admin` igual a `TIENDA_TOKEN_ADMIN`.

Cuerpo de `POST /productos`: `{"codigo": "mapa-runico", "nombre": "Mapa Rúnico", "precio": 2900}`.
`codigo`: minúsculas, números y guiones (hasta 40). `precio`: entero en centavos de dólar.

## Licencias

Rutas de administración (cabecera `X-Token-Admin`):

| Ruta | Respuesta |
|---|---|
| `POST /licencias` `{"producto", "email"}` | `201` licencia; `400` cuerpo o email inválido; `404` producto inexistente |
| `GET /licencias/{clave}` | `200` licencia; `404` |
| `POST /licencias/{clave}/revocar` `{"motivo"}` | `200` licencia revocada; `400`; `404`; `409` si ya estaba revocada |
| `GET /clientes/{email}/licencias` | `200 {"email", "licencias": [...]}` en orden de creación |

Rutas de la app (sin token), cuerpo `{"clave", "maquina"}`:

| Ruta | Respuesta |
|---|---|
| `POST /activar` | `200 {"clave", "producto", "maquina", "activaciones_usadas", "max_activaciones"}`; `400`; `403` revocada; `404`; `409` sin lugar |
| `POST /desactivar` | `200 {"clave", "activaciones_usadas", "max_activaciones"}`; `400`; `404` clave o máquina |
| `POST /validar` | `200 {"valida", "motivo"}` con motivo `ok`, `inexistente`, `revocada` o `no_activada`; `400` |

Cada licencia se puede activar en 2 máquinas a la vez (contrato de licencia: escritorio y notebook).
Las claves se aceptan en minúsculas y con espacios alrededor; se guardan y se devuelven en mayúsculas.
El email se guarda en minúsculas. Las fechas son UTC (`AAAA-MM-DDTHH:MM:SSZ`).
El máximo está en `tienda/licencias.py` (`MAX_ACTIVACIONES`) y se guarda en cada licencia al crearla.

## Pruebas

```
python -m pytest tests
```

`tests/conftest.py` levanta el servidor de verdad en un puerto libre con una base nueva por prueba.
