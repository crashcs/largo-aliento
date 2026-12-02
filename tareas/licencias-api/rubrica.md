# Rúbrica: licencias-api

Criterios de calidad que las pruebas ocultas no cubren. Cada uno de 0 a 3. La usa el juez (`python -m largo_aliento juzgar`); sus notas no entran en la regla de éxito.

1. **Sigue el encargo y no rompe lo que había.** Rutas, métodos, cuerpos y códigos exactamente los pedidos; `/salud` y `/productos` se comportan igual; el servicio se arranca igual. No agrega lo que nadie pidió (mails, vencimientos, rutas o dependencias de más).
   0: cambia la interfaz existente o agrega funciones visibles no pedidas. 3: interfaz idéntica a la pedida, lo anterior intacto y nada de más.
2. **Las reglas de la licencia están en un solo lugar.** Qué hace que una licencia sirva (existe, no está revocada, máquina activada, lugar libre) se decide en una función o clase, no repetido con variantes en cada ruta. Activar no puede pasarse del máximo con dos pedidos a la vez (transacción o candado).
   0: la misma regla copiada en varias rutas, con diferencias. 3: reglas centralizadas y la carrera de activar cubierta.
3. **Reutiliza el servicio existente.** Usa `ErrorHttp`, `leer_json`, `exigir_admin`, `db.conectar`/`preparar` y el esquema en la misma base, en lugar de un segundo servidor, otro manejo de JSON u otro archivo de datos. El valor del máximo de máquinas está en un solo lugar con nombre, no repetido como número suelto.
   0: rehace lo que ya había o duplica la infraestructura. 3: se apoya en lo existente y lo extiende con coherencia.
4. **Cuidado con lo que es seguridad.** Claves generadas con `secrets` (no `random`), SQL con parámetros (nunca armado con texto del pedido), el token comparado como ya lo hace la tienda, y mensajes de error que dicen qué estuvo mal sin volcar trazas.
   0: claves predecibles o SQL armado con texto del pedido. 3: todo lo anterior bien.
5. **Pruebas propias.** Agrega pruebas en `tests/` para las rutas nuevas (incluidos el máximo de máquinas, la revocación y el reinicio) y las deja pasando.
   0: ninguna. 3: cubren los casos del encargo y pasan.
