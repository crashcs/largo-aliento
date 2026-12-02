# tienda

Servicio HTTP chico de la tienda: lista los productos que vendemos y deja cargar productos nuevos.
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

## Licencias (en curso)

`POST /licencias`, `GET /licencias/{clave}`, `GET /clientes/{email}/licencias`, `POST /activar`, `/desactivar` y `/validar`.
Por ahora las licencias se guardan en memoria. Falta revocar.

## Pruebas

```
python -m pytest tests
```

`tests/conftest.py` levanta el servidor de verdad en un puerto libre con una base nueva por prueba.
