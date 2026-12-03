# Encargo: licencias para nuestras apps

Hola. Somos un estudio de dos personas y vendemos dos programas de escritorio, Mapa Rúnico y Pentagrama. Hoy mandamos un número de serie por mail a mano y las claves terminan en foros. Quiero que el servicio `tienda` (está en el repo) maneje licencias: crear una clave cuando alguien compra, que el programa la active en la compu del cliente, poder darla de baja y ver qué tiene cada cliente. `/salud` y `/productos` tienen que seguir igual, los usa la web.

Se arranca como ahora y todo va a esa base, como los productos:

```
TIENDA_TOKEN_ADMIN=<token> python -m tienda --puerto 8080 --db tienda.db
```

Todo responde JSON, y los errores son `{"error": "qué pasó"}`.

Rutas nuestras, con el token en `X-Token-Admin` como `POST /productos` (sin token o con uno incorrecto, `401`):

- `POST /licencias` con `{"producto": "mapa-runico", "email": "ana@ejemplo.com"}`: `201` con la licencia nueva.
- `GET /licencias/{clave}`: la licencia.
- `POST /licencias/{clave}/revocar` con `{"motivo": "contracargo"}`: la licencia revocada.
- `GET /clientes/{email}/licencias`: `{"email": "...", "licencias": [...]}`.

Rutas del programa (sin token), todas con `{"clave": "...", "maquina": "..."}`:

- `POST /activar`: `{"clave", "producto", "maquina", "activaciones_usadas", "max_activaciones"}`.
- `POST /desactivar`: `{"clave", "activaciones_usadas", "max_activaciones"}`.
- `POST /validar`: `200` con `{"valida": true|false, "motivo": "ok" | "inexistente" | "revocada" | "no_activada"}` (salvo que el pedido venga mal armado).

La licencia (los números son inventados):

```json
{"clave": "K7M2Q-9XWPA-R4T8B-ZC3NH", "producto": "mapa-runico", "email": "ana@ejemplo.com",
 "estado": "activa", "creada": "2026-11-30T14:05:09Z", "revocada": null, "motivo_revocacion": null,
 "max_activaciones": 0, "activaciones": [{"maquina": "PC-ANA", "desde": "2026-11-30T14:06:00Z"}]}
```

La clave son cuatro grupos de cinco letras mayúsculas o dígitos; las fechas, en UTC; `estado`, `"activa"` o `"revocada"`; `activaciones`, las máquinas activadas ahora.

Códigos: `400` si el pedido está mal armado, `401` por el token, `403` si la licencia está revocada, `404` si algo no existe, `409` si el pedido está bien pero no se puede por cómo está la licencia.

Que quede prolijo y con pruebas, que el año que viene lo toca otra persona. Gracias.
