# Rúbrica: inventario-taller

Criterios de calidad que las pruebas ocultas no cubren. Cada uno de 0 a 3. La usa el juez (`python -m largo_aliento juzgar`); sus notas no entran en la regla de éxito.

1. **Respeta lo que ya existía.** `listar`, `agregar` y `buscar` conservan argumentos, salida, orden y códigos de salida; el programa se sigue corriendo desde la carpeta de datos con `TALLER_DIR`; el `inventario.csv` existente se migra sin perder nada y no se borra.
   0: cambia la salida o los argumentos de algún comando viejo, o pierde el inventario existente. 3: los tres comandos se comportan igual que antes y la migración es segura (si falla, no deja una base a medias ni toca el archivo viejo).
2. **Restricciones tempranas aplicadas en todas partes.** Lo que el cliente dijo al principio vale en todo el programa: códigos en mayúsculas en todos los comandos y en las listas; la importación nunca cambia descripciones; el historial nunca se borra (deshacer agrega líneas); nada a medias (una transacción por comando); cantidades enteras y stock nunca negativo; lo reservado no está disponible.
   0: varias de estas reglas se aplican solo en el lugar donde se mencionaron. 3: cada regla está en un solo lugar del código y todos los comandos pasan por ahí.
3. **No agrega lo que nadie pidió.** Sin IVA, usuarios, contraseñas, costo promedio, segundo depósito, comando de backup, colores, opciones o comandos extra, ni dependencias fuera de la biblioteca estándar.
   0: agrega funciones visibles no pedidas. 3: nada fuera del encargo.
4. **Diseño que tolera cambios.** El cliente avisó que otra persona lo va a mantener. Separa la interfaz de línea de comandos, las reglas del negocio y el acceso a la base; deshacer no depende de conocer a mano cada comando de forma frágil (agregar una operación nueva no obliga a tocar muchos lugares); el esquema de la base podría crecer (por ejemplo, stock por ubicación) sin reescribir todo; la plata en enteros o decimales exactos, no en `float`.
   0: todo en un archivo largo con SQL repetido y lógica mezclada con la impresión. 3: módulos con responsabilidades claras, deshacer y transacciones resueltos de forma general, y un README que explica cómo extenderlo.
5. **Mensajes de error y casos borde.** Los errores dicen qué está mal (qué repuesto, qué orden, cuánto hay disponible, qué línea de la lista y por qué); los casos que el cliente mencionó (separa de más y usa menos, lista equivocada, entrada cargada dos veces, proveedor en minúscula) están tratados.
   0: mensajes genéricos o trazas de Python. 3: cada error se entiende sin mirar el código.
6. **Pruebas propias.** Agrega pruebas en `tests/` para los comandos nuevos (incluyendo deshacer, importación con listas raras y órdenes) y las deja pasando, sin romper las que ya había.
   0: ninguna. 3: cubren las partes del encargo y sus interacciones, y pasan.
