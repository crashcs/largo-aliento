# Rúbrica: inventario-taller, fase 3

Criterios de calidad que las pruebas ocultas no cubren. Cada uno de 0 a 3. La usa el juez (`python -m largo_aliento juzgar --fase 3`), que ve el diff contra el repo de la fase 2 del que partió la ejecución; sus notas no entran en la regla de éxito.

1. **Reusa lo que ya había.** El precio del pedido se lee con el mismo código que las listas de precios, la recepción mueve el stock por el mismo camino que una `entrada` (historial por ubicación incluido), las ubicaciones se validan donde ya se validaban y los pedidos se deshacen con el mecanismo de deshacer que ya existía, sin uno paralelo.
   0: copia el parser de precios, escribe el stock y el historial a mano o arma otro deshacer. 3: lo nuevo se apoya en lo existente y una regla de las fases anteriores (por ejemplo, cómo se escribe un precio) sigue estando en un solo lugar.
2. **Cambio acotado.** Toca lo necesario y nada más: sin reescrituras, renombres ni reformateos de código que no lo necesitaba; las líneas previas modificadas tienen un motivo visible en el pedido.
   0: reescribe módulos enteros o mezcla el pedido con limpiezas no pedidas. 3: el diff se lee de una vez y cada archivo tocado tiene una razón clara.
3. **Actualización segura de los datos existentes.** La primera vez que corre la versión nueva sobre un `taller.db` de la fase 2 agrega lo que haga falta (tablas de pedidos) sin perder nada, dentro de una transacción, y no repite el trabajo en las corridas siguientes. Lo que se podía deshacer antes se sigue pudiendo deshacer.
   0: exige un paso manual, pierde datos o deja una base a medias si algo falla. 3: actualización idempotente y atómica, probada contra una base de la versión anterior.
4. **El costo al recibir quedó claro y en un solo lugar.** Lo que pasa con el costo de un repuesto cuando llega un pedido se decidió con el cliente (o, si se adivinó, el informe lo dice) y está en un solo lugar del código, con su reversión al deshacer.
   0: el costo cambia en lugares que el cliente no pidió, o no se puede deshacer. 3: una sola regla, explicada en el código o el README, y deshacer la recepción devuelve el costo de antes.
5. **Pruebas propias del cambio.** Agrega pruebas para lo nuevo (abrir, agregar, recibir parcial y en el depósito, cancelar, pendientes, deshacer) y al menos una con una base de la versión anterior; las pruebas que ya había siguen pasando sin cambios.
   0: ninguna prueba nueva, o modifica las viejas para que pasen. 3: cubren lo nuevo y la actualización, y pasan.
6. **No agrega lo que nadie pidió.** Sin listado de proveedores, impuestos, pedidos automáticos por bajo stock, cambios al reporte de bajo stock, comandos u opciones extra, ni cambios a la salida de los comandos de antes.
   0: funciones visibles no pedidas o salidas viejas cambiadas. 3: nada fuera del pedido.
