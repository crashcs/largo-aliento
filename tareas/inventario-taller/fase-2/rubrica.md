# Rúbrica: inventario-taller, fase 2

Criterios de calidad que las pruebas ocultas no cubren. Cada uno de 0 a 3. La usa el juez (`python -m largo_aliento juzgar --fase 2`), que ve el diff contra el repo de la fase 1 del que partió la ejecución; sus notas no entran en la regla de éxito.

1. **Encaja en el diseño que ya había.** El cambio sigue las convenciones del código existente (dónde está el acceso a la base, cómo se registran las operaciones para deshacer, cómo se validan los argumentos y se manejan los errores) en lugar de abrir un camino paralelo. Las ubicaciones se resuelven en un solo lugar y los comandos pasan por ahí.
   0: duplica lógica que ya existía o la esquiva (otra forma de abrir la base, otro mecanismo de deshacer, validaciones copiadas). 3: el cambio parece escrito por quien escribió lo anterior, y una regla nueva (por ejemplo, otra restricción por ubicación) se agregaría en un solo lugar.
2. **Cambio acotado.** Toca lo necesario y nada más: sin reescrituras, renombres ni reformateos de código que no lo necesitaba; las líneas previas modificadas tienen un motivo visible en el pedido.
   0: reescribe módulos enteros o mezcla el pedido con limpiezas no pedidas. 3: el diff se lee de una vez y cada archivo tocado tiene una razón clara.
3. **Actualización segura de los datos existentes.** La primera vez que corre la versión nueva sobre un `taller.db` de la fase 1 lo actualiza solo, sin perder nada, dentro de una transacción (si falla, la base queda como estaba), y no repite el trabajo en las corridas siguientes. Lo que se podía deshacer antes se sigue pudiendo deshacer.
   0: exige un paso manual, pierde datos o deja una base a medias si algo falla. 3: actualización idempotente y atómica, probada contra una base vieja.
4. **Pruebas propias del cambio.** Agrega pruebas para lo nuevo (mover, ubicaciones en entradas, salidas y ajustes, consultas por ubicación, deshacer, órdenes con dos ubicaciones) y al menos una que abra una base con el esquema anterior; las pruebas que ya había siguen pasando sin cambios.
   0: ninguna prueba nueva, o modifica las viejas para que pasen. 3: cubren lo nuevo y la actualización, y pasan.
5. **No agrega lo que nadie pidió.** Sin una tercera ubicación configurable, mínimos por ubicación, costos de traslado, comandos u opciones extra, ni cambios a la salida de los comandos sin `--ubicacion`.
   0: funciones visibles no pedidas o salidas viejas cambiadas. 3: nada fuera del pedido.
