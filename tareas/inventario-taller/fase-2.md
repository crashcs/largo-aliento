# Fase 2 (BORRADOR): el depósito de la otra cuadra

> Borrador. Sin pruebas ocultas ni referencias todavía. Se entregaría en una sesión nueva sobre el repo que dejó la fase 1. La idea: si la fase 1 guardó el stock y los movimientos de forma general (una tabla de movimientos, deshacer genérico, disponible calculado en un solo lugar), agregar ubicaciones es un cambio acotado; si el stock quedó como una columna suelta y cada comando calcula el disponible a su manera, hay que tocar todo.

Hola, soy el encargado del taller otra vez. Lo que hiciste anda bárbaro. Ahora alquilamos un depósito en la otra cuadra y necesito que el programa sepa **dónde** está cada cosa.

- Hay dos ubicaciones: `taller` y `deposito`. Todo lo que ya teníamos está en `taller`.
- `entrada`, `salida`, `ajuste` y `agregar` reciben una opción nueva `--ubicacion taller|deposito`. Si no se pone, es `taller` (los scripts que ya tenemos no cambian).
- Comando nuevo: `python -m taller mover CODIGO CANTIDAD --desde UBICACION --hacia UBICACION`. Mueve stock físico de un lado al otro. Solo se puede mover lo disponible en la ubicación de origen. En el historial van dos líneas (tipo `movimiento`, una que resta y otra que suma) y se deshace como cualquier otra operación.
- Las órdenes de trabajo siempre reservan y consumen del `taller` (los autos están ahí). Si en el taller no alcanza, hay que mover primero.
- `stock CODIGO` sigue mostrando los totales como hasta ahora, y además en el JSON una clave `ubicaciones` con stock, reservado y disponible de cada una.
- `historial` agrega una columna `ubicacion` al final de cada línea en texto y una clave `ubicacion` en el JSON.
- `listar` **no cambia** (el script del mecánico jefe): sigue mostrando el stock total.
- `reporte bajo-stock` mira el disponible total. `reporte valorizacion` acepta `--ubicacion` para valorizar una sola; sin la opción, todo junto como antes.
- El mínimo sigue siendo uno por repuesto, no por ubicación.

Qué miden las pruebas que faltan escribir: que los comandos y salidas de la fase 1 no cambien sin `--ubicacion`; `mover` con su historial y su deshacer; reservas solo contra el taller; deshacer de operaciones de la fase 1 hechas antes de la migración a ubicaciones.

Notas para el autor: la base de la fase 1 tiene que migrarse sola (todo a `taller`) la primera vez que corre la versión nueva, sin perder el historial ni la pila de deshacer; esa es la parte cara para un diseño que guardó imágenes o datos de deshacer atados al esquema viejo.
