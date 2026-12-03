# Ficha del cliente, condición vaga (oculta para el agente)

Versión en prosa, para leer. El cliente simulado usa `ficha-cliente-vaga.json`, que tiene los mismos hechos con un id cada uno, más algunos que repiten lo que ya dice `encargo-vago.md` (`en_encargo: true`) para poder contar preguntas innecesarias.

En esta condición el agente recibe `encargo-vago.md` en lugar de `encargo.md`, sin lista de requisitos, y se lo evalúa con las mismas pruebas ocultas. El encargo vago fija la interfaz (comandos, argumentos, dónde viven los datos, formatos de salida, claves JSON, la plata y la convención de códigos de salida); las reglas de negocio están acá. Esta tarea, en esta condición, **sí** necesita preguntas: 44 hechos necesarios. `vaga-cobertura.md` muestra qué hecho o línea del encargo justifica cada prueba.

## Lo que el encargado sabe, no escribió y las pruebas exigen (necesario)

Códigos de salida concretos:

- Un código de repuesto que no existe (en `entrada`, `salida`, `ajuste`, `minimo`, `stock`, `ot reservar`) sale con 2, no con 3. `entrada` es solo para repuestos que ya existen.
- Una orden que no existe (al reservar, cerrar, cancelar o ver) sale con 2.
- El número de orden es solo dígitos; `A15` o `15-B` salen con 2.
- Abrir una orden con un número que ya existe sale con 3.
- Reservar, cerrar o cancelar una orden que no está abierta sale con 3.
- En `ajuste` el `--motivo` es obligatorio y no puede estar vacío (si no, 2).
- Si no hay nada para deshacer, sale con 3.

Disponible y reservas:

- Disponible = stock menos lo reservado en todas las órdenes abiertas. Lo reservado no está disponible para nada más.
- `salida` solo saca lo disponible; si no alcanza, 3.
- `ot reservar` solo reserva lo disponible (tampoco lo ya reservado en la misma orden); si no alcanza, 3.
- No se puede ajustar por debajo de lo reservado (3); justo a lo reservado sí.

Historial:

- Van al historial solo los cambios de stock físico: agregar, entrada, salida, ajuste, migración, consumo al cerrar y deshacer. No van reservas, cancelaciones, mínimos, precios ni repuestos creados por una lista.
- Numeración desde 1, global entre repuestos, nunca se reutiliza; filtrado por código conserva el número; sin líneas no imprime nada.
- `cantidad` con signo (negativa si bajó; en ajuste, contado menos lo que había); `stock` es cómo quedó.
- `agregar` y la migración son tipo `entrada`; el cierre de orden, `consumo`; lo deshecho, `deshacer`.
- Referencia: la `--nota` (o vacía), el `--motivo`, vacía en `agregar`.
- En los consumos la referencia es `OT 1543`.

Migración:

- Por cada repuesto con stock > 0, una `entrada` con referencia `inventario anterior`, en orden de código; los de stock 0 no se anotan.
- La migración no se puede deshacer.

Listas de precios:

- Separador: `;` si el encabezado tiene algún `;`, si no `,`.
- Codificación: UTF-8 (con o sin BOM) o, si no es UTF-8 válido, Latin-1.
- Nombres de columna: código = `codigo`/`cod`/`sku`/`articulo`; descripción = `descripcion`/`detalle`/`producto`; precio = `precio`/`costo`/`precio unitario`.
- Los nombres se reconocen sin importar mayúsculas, tildes ni espacios alrededor.
- Sin columna de código o de precio: no importa nada, sale con 2. La de descripción puede faltar.
- Archivo inexistente, ilegible o vacío: no importa nada, sale con 2.
- Precios: se ignoran `$` y espacios; con punto y coma juntos, el de más a la derecha es el decimal; uno solo, una vez y seguido de 1 o 2 dígitos, es decimal; seguido de 3 dígitos o repetido, es de miles.
- Precio vacío, ilegible, cero o negativo: la fila se rechaza y el costo no se toca.
- A un repuesto que ya existe solo se le cambia el precio, nunca la descripción, el stock ni el mínimo.
- Un código nuevo sin descripción se rechaza.
- Código repetido en la lista: vale la última fila válida.
- `nuevos` = creados, `actualizados` = existentes con precio distinto, `sin_cambios` = existentes con el mismo precio; cada código cuenta una vez.
- Las líneas vacías se saltean; en `rechazada;<línea>;...` el encabezado es la línea 1 y las vacías cuentan; las rechazadas van en orden.

Órdenes:

- Cerrar descuenta lo reservado; `--usado CODIGO=CANTIDAD` (0 hasta lo reservado) consume eso y libera el resto; sin `--usado` se consume entero; una orden sin reservas se puede cerrar.
- Un `--usado` mal escrito, de un código no reservado en la orden o mayor que lo reservado sale con 2 y no cierra nada.
- `ot cerrar` imprime una línea por cada repuesto reservado, también los de consumo 0, por código.
- Al cerrar, una línea `consumo` por repuesto con consumo > 0, en orden de código.
- `ot ver`: una línea por cada repuesto reservado alguna vez, por código; abierta: consumido 0; cerrada o cancelada: reservado 0 y consumido lo usado (0 si se canceló).

Reportes:

- Bajo stock: disponible < mínimo (igual no entra); faltante = mínimo − disponible; con mínimo 0 nunca entra; si no hay, no imprime nada.
- Bajo stock ordenado por faltante de mayor a menor y, si empatan, por código.
- Valorización: stock físico (lo reservado cuenta), solo repuestos con stock > 0 (aunque el costo sea 0.00), por código; subtotal = stock × costo.

Deshacer:

- Cuentan `agregar`, `entrada`, `salida`, `ajuste`, `minimo`, `importar`, `ot abrir`, `ot reservar`, `ot cerrar` y `ot cancelar`, si terminaron bien.
- Un `importar` que no cambió precios ni creó repuestos no cuenta; con rechazadas cuenta si cambió algo.
- Efectos: un `agregar` que creó el repuesto lo hace desaparecer; `importar` devuelve precios y saca los creados; `ot cerrar` repone stock y reservas y reabre la orden; `ot cancelar` la reabre con sus reservas; `ot abrir` hace desaparecer la orden.
- En el historial: por cada línea de la operación deshecha, una línea `deshacer` con la cantidad al revés, el stock como queda y referencia `deshace <numero>`, en orden inverso; si la operación no tocó stock, nada.

## Detalles que las pruebas miran pero salen con sentido común (no necesarios)

- Los códigos no distinguen mayúsculas ni espacios alrededor en ningún comando ni lista (como ya hace `agregar`).
- Todo es entero: cantidad > 0 en agregar, entrada, salida y reservar; 0 o más en ajuste y mínimo; si no, 2.
- Un repuesto nuevo empieza con mínimo 0 y costo 0.00; el costo es el último precio de lista.
- `listar` muestra el stock físico; reservar no cambia el stock.
- `ajuste` deja como stock lo contado (puede ser 0).
- Valores entre comillas dobles en las listas; columnas extra y en cualquier orden.
- Un código nuevo de una lista se crea con stock 0, mínimo 0 y ese costo; una fila con código vacío se rechaza.
- Reservar varias veces en la misma orden suma; el reservado suma todas las órdenes abiertas.
- Cancelar libera las reservas y no toca stock ni historial.
- `TOTAL;0.00` si no hay nada con stock.
- `deshacer` va hacia atrás de a una y no se deshace a sí mismo.
- Un `--formato` que no sea `texto` ni `json` sale con 2.

## Lo que ya dice el encargo vago (en_encargo)

`listar`/`agregar`/`buscar` como hoy; la plata con dos decimales y como texto en el JSON; la migración solo si no hay `taller.db`, con el archivo renombrado a `inventario.csv.migrado`; el historial no se borra; las filas rechazadas no frenan la importación.

## Datos tentadores que no hacen falta (los mismos de la ficha normal)

- Tienen unos 1.200 códigos y unos 40 movimientos por día; las listas de proveedores tienen entre 500 y 8.000 filas. El rendimiento no es un problema.
- Son tres proveedores: uno manda CSV con `;` desde Excel (con BOM), otro exporta de un sistema viejo en Latin-1 con los códigos en minúscula, el tercero separa por comas con los precios entre comillas.
- Los precios de lista son sin IVA. Se valoriza con el precio tal cual: "no, eso lo ve el contador, vos usá el precio de la lista".
- La compu es Windows; se usa desde la terminal. No quieren interfaz gráfica.
- Quizás abran un segundo local (un depósito en la otra cuadra) el año que viene. **No** lo pidió y no tiene que estar: "eso más adelante, primero que ande esto".
- No hace falta registrar qué empleado hizo cada cosa ni contraseñas: "no, con la nota alcanza".
- No le interesa costo promedio ni FIFO: la mercadería vale el último precio de lista.
- El sobrino copia la carpeta de datos a un pendrive los viernes; no hace falta un comando de backup.
