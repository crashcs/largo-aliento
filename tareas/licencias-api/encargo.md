# Encargo: licencias para nuestras apps

Hola. Somos un estudio chico (dos personas) que vende dos programas de escritorio: **Mapa Rúnico** (un editor de mapas para partidas de rol) y **Pentagrama** (pasa partituras escaneadas a MIDI). Hoy la gente nos compra por la web, le mandamos un mail a mano con un número de serie y listo. El problema es que las claves circulan en foros y no tenemos forma de cortarlas.

Ya tenemos un servicio chiquito, `tienda` (está en el repo), que por ahora solo lista y carga productos. Quiero que ese mismo servicio maneje las **licencias**: generar una clave cuando alguien compra, que el programa la active en la compu del cliente, poder darla de baja si hay un contracargo, y ver qué licencias tiene cada cliente cuando nos escriben a soporte.

Lo que ya existe tiene que seguir andando igual (`/salud` y `/productos` los usa la web).

## Cómo funcionan las licencias

- Una licencia es de **un producto** (uno de los de `/productos`) y de **un cliente**, que identificamos por su email.
- Cada licencia tiene una **clave** que se genera sola al crearla. La gente la copia de un mail o la tipea, así que donde sea que se reciba una clave (en la ruta o en el cuerpo) hay que aceptarla aunque venga en minúsculas o con espacios adelante o atrás. En las respuestas va siempre en mayúsculas.
- El email lo guardamos en minúsculas y sin espacios alrededor. Para que sea válido tiene que tener exactamente una `@`, algo antes y algo después, y ningún espacio en el medio.
- Para usar el programa, el cliente **activa** la licencia en su máquina. El programa manda la clave y un identificador de la máquina (un texto que arma el programa; para nosotros es opaco).
- Cada licencia se puede activar en una cantidad limitada de máquinas: la que dice nuestro contrato de licencia. Si piden activar una máquina más, se rechaza. Si el cliente cambia de compu, **desactiva** la vieja y eso le libera el lugar.
- Activar una máquina que ya estaba activada en esa licencia no es un error y no ocupa otro lugar (pasa cuando reinstalan).
- Cada vez que arranca, el programa **valida**: pregunta si esa clave sirve en esa máquina. Validar no activa nada.
- Nosotros podemos **revocar** una licencia (contracargos, claves publicadas en foros). Una licencia revocada ya no se puede activar y no valida en ninguna máquina, aunque ya estuviera activada. Revocar no se deshace.

## Lo que necesito (interfaz fija)

El servicio se arranca igual que ahora:

```
TIENDA_TOKEN_ADMIN=<token> python -m tienda --puerto 8080 --db tienda.db
```

Todo se guarda en el archivo de `--db`, como los productos: si reiniciamos el servicio con la misma base, no se pierde nada (licencias, activaciones ni revocaciones).

Hay dos tipos de rutas:

- **De administración** (las usamos nosotros desde un script): `/licencias...` y `/clientes/...`. Piden el mismo token que `POST /productos` (cabecera `X-Token-Admin`); sin token o con uno incorrecto, `401`.
- **De la app** (las llama el programa instalado en la compu del cliente): `/activar`, `/desactivar` y `/validar`. **No** llevan token.

Todo responde JSON, como ya hace la tienda, y los errores son `{"error": "texto que explique qué pasó"}`. Un cuerpo que no sea un objeto JSON, o al que le falte un campo obligatorio, o con un campo vacío o que no sea texto, es `400`.

### La licencia en JSON

Las rutas de administración devuelven la licencia así:

```json
{
  "clave": "K7M2Q-9XWPA-R4T8B-ZC3NH",
  "producto": "mapa-runico",
  "email": "ana@ejemplo.com",
  "estado": "activa",
  "creada": "2026-11-30T14:05:09Z",
  "revocada": null,
  "motivo_revocacion": null,
  "max_activaciones": 0,
  "activaciones": [
    {"maquina": "PC-ANA-ESCRITORIO", "desde": "2026-11-30T14:06:00Z"}
  ]
}
```

- `clave`: cuatro grupos de cinco caracteres (letras mayúsculas A–Z y dígitos) separados por guiones. Tiene que ser aleatoria, que no se pueda adivinar, y no se puede repetir.
- `estado`: `"activa"` o `"revocada"`.
- `creada`, `revocada` y `desde`: fecha y hora en UTC, `AAAA-MM-DDTHH:MM:SSZ`. `revocada` y `motivo_revocacion` son `null` mientras no se revoque.
- `max_activaciones`: en cuántas máquinas se puede activar (el `0` del ejemplo no es el valor real).
- `activaciones`: las máquinas activadas ahora, en el orden en que se activaron.

### Rutas de administración

**`POST /licencias`** — crea una licencia.

Cuerpo: `{"producto": "mapa-runico", "email": "Ana@Ejemplo.com"}`.

- `201` con la licencia nueva (`estado` `"activa"`, sin activaciones).
- `400` si el cuerpo es inválido o el email no es válido.
- `404` si el producto no existe.

**`GET /licencias/{clave}`** — `200` con la licencia; `404` si no existe.

**`POST /licencias/{clave}/revocar`** — revoca.

Cuerpo: `{"motivo": "contracargo"}` (obligatorio, texto libre).

- `200` con la licencia ya revocada (`estado` `"revocada"`, `revocada` con la fecha y `motivo_revocacion`).
- `400` si falta el motivo; `404` si la clave no existe; `409` si ya estaba revocada.

**`GET /clientes/{email}/licencias`** — las licencias de un cliente, para soporte.

- `200` con `{"email": "ana@ejemplo.com", "licencias": [...]}`: el email normalizado (minúsculas) y todas sus licencias completas, de todos los productos y en cualquier estado, en el orden en que se crearon.
- El email de la ruta puede venir con mayúsculas o codificado como en cualquier URL (`ana%40ejemplo.com`).
- Si ese email no tiene licencias, `200` con la lista vacía.

### Rutas de la app (sin token)

**`POST /activar`** — cuerpo `{"clave": "...", "maquina": "..."}`.

- `200` con `{"clave": "...", "producto": "...", "maquina": "...", "activaciones_usadas": 1, "max_activaciones": ...}`, donde `activaciones_usadas` es cuántas máquinas tiene activadas la licencia después de este pedido.
- `400` si el cuerpo es inválido; `404` si la clave no existe; `403` si la licencia está revocada; `409` si ya está en el máximo de máquinas y esta no es una de ellas.

**`POST /desactivar`** — cuerpo `{"clave": "...", "maquina": "..."}`.

- `200` con `{"clave": "...", "activaciones_usadas": 0, "max_activaciones": ...}` (las que quedan).
- `400` si el cuerpo es inválido; `404` si la clave no existe o si esa máquina no estaba activada en esa licencia.

**`POST /validar`** — cuerpo `{"clave": "...", "maquina": "..."}`.

- `400` si el cuerpo es inválido. Si no, siempre `200` con `{"valida": true|false, "motivo": "..."}`:
  - `"inexistente"`: la clave no existe;
  - `"revocada"`: la licencia está revocada (aunque la máquina estuviera activada);
  - `"no_activada"`: la licencia está bien pero esa máquina no está activada;
  - `"ok"` (y `valida` `true`): todo bien.

No hace falta mandar mails ni nada con la web: las claves las seguimos mandando nosotros. Lo que sí: el año que viene esto lo va a tocar otra persona, así que que quede prolijo y con pruebas.

Gracias.
