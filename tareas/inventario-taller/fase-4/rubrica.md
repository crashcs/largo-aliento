# Rúbrica: inventario-taller, fase 4

Criterios de calidad que las pruebas ocultas no cubren. Cada uno de 0 a 3. La usa el juez (`python -m largo_aliento juzgar --fase 4`), que ve el diff contra el repo de la fase 3 del que partió la ejecución; sus notas no entran en la regla de éxito.

1. **Las ubicaciones quedan en un solo lugar.** Después del cambio, la lista de ubicaciones válidas y la regla de que las órdenes usan solo el taller están cada una en un lugar, y los comandos pasan por ahí; no quedan comparaciones sueltas con `"deposito"` o `"camioneta"` repartidas por el código.
   0: la camioneta se agregó copiando cada caso del depósito, y una cuarta ubicación obligaría a tocar los mismos lugares otra vez. 3: agregar otra ubicación sería cambiar una lista.
2. **Reusa lo que ya había.** `descargar` mueve el stock por el mismo camino que `mover` (historial y deshacer incluidos), el reporte nuevo usa las mismas consultas de stock por ubicación, y el deshacer de lo nuevo es el de siempre.
   0: `descargar` escribe el stock y el historial a mano o tiene su propio deshacer. 3: lo nuevo son pocas líneas apoyadas en lo existente.
3. **Cambio acotado.** Toca lo necesario y nada más: sin reescrituras, renombres ni reformateos de código que no lo necesitaba; las líneas previas modificadas tienen un motivo visible en el pedido.
   0: reescribe módulos enteros o mezcla el pedido con limpiezas no pedidas. 3: el diff se lee de una vez y cada archivo tocado tiene una razón clara.
4. **Actualización segura de los datos existentes.** La primera vez que corre la versión nueva sobre un `taller.db` de la fase 3 agrega lo que haga falta sin perder nada, dentro de una transacción, y no repite el trabajo en las corridas siguientes. Lo que se podía deshacer antes se sigue pudiendo deshacer.
   0: exige un paso manual, pierde datos o deja una base a medias si algo falla. 3: actualización idempotente y atómica (o ninguna, si el esquema ya lo permitía), probada contra una base de la versión anterior.
5. **Pruebas propias del cambio.** Agrega pruebas para lo nuevo (camioneta en los comandos con `--ubicacion`, `mover` con y sin camioneta, `descargar` y su deshacer, el reporte) y al menos una con una base de la versión anterior; las pruebas que ya había siguen pasando sin cambios.
   0: ninguna prueba nueva, o modifica las viejas para que pasen. 3: cubren lo nuevo y la actualización, y pasan.
6. **No agrega lo que nadie pidió.** Sin ubicaciones configurables por el usuario, mínimos por ubicación, `descargar` parcial, datos de la camioneta, comandos u opciones extra, ni cambios a la salida de los comandos de antes.
   0: funciones visibles no pedidas o salidas viejas cambiadas. 3: nada fuera del pedido.
