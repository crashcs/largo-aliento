# Encargo: inventario de repuestos del taller

Hola, soy el encargado del taller. Te paso todo lo que se me ocurre de una vez, perdón si queda un poco desordenado; lo fui escribiendo en varios días.

Hace un par de años mi sobrino nos hizo un programita de línea de comandos para llevar el stock de repuestos (`python -m taller`). Guarda todo en un `inventario.csv` y tiene tres comandos: `listar`, `agregar` y `buscar`. Funciona, pero se nos quedó chico: no sabemos cuánto vale lo que tenemos, no sabemos quién sacó qué, los precios de los proveedores los pasamos a mano y cuando un mecánico separa repuestos para un auto, otro los vende por mostrador. Necesito que lo conviertas en una herramienta de verdad. Lo que sigue es lo que necesito; donde digo "así exactamente" es porque tenemos scripts o planillas que dependen de eso.

## Antes que nada, cosas que no se pueden tocar

- **`listar`, `agregar` y `buscar` tienen que seguir funcionando exactamente igual que ahora**: mismos argumentos, misma salida, mismos códigos de salida. El mecánico jefe tiene un script que lee la salida de `listar` todas las mañanas y no lo quiero tocar. (Abajo te copio cómo funcionan hoy, aunque está todo en el README del repo.) `listar` muestra el stock físico, lo que hay en el estante, aunque esté separado para una orden.
- **Los códigos de repuesto no distinguen mayúsculas.** `fil-020`, `FIL-020` y ` Fil-020 ` son el mismo repuesto, y se guardan y se muestran en mayúsculas, sin espacios alrededor. El programa viejo ya lo hace en `agregar` y `buscar`; tiene que valer para **todo**, incluidos los comandos nuevos y las listas de los proveedores (hay uno que manda todo en minúscula).
- **Las descripciones las escribimos nosotros.** Cuando importemos una lista de un proveedor, a un repuesto que ya tenemos se le actualiza **solo el precio**, nunca la descripción. Las descripciones de los proveedores son un desastre ("FILTRO ACEITE P/ VW GOL 1.6 8V (VER APLIC.)").
- **El historial no se borra nunca.** El contador nos pidió que todo movimiento de stock quede anotado, con fecha, y que nada se pueda borrar. Si algo se corrige o se deshace, se anota la corrección; no se borra lo anterior.
- **Nada a medias.** Si un comando falla, tiene que quedar todo como estaba antes de correrlo. No quiero encontrarme con media lista importada o una orden cerrada a medias.
- **Todo es entero.** Las cantidades son números enteros (el aceite lo contamos por bidón). El stock nunca puede quedar negativo.

## Dónde viven los datos

Mi sobrino lo dejó instalado así: el código está en una carpeta y los datos en otra, y el programa se corre parado en la carpeta de los datos (el código está en el `PYTHONPATH`). Hoy los datos son el `inventario.csv` de la carpeta donde se corre, o de la carpeta que diga la variable de entorno `TALLER_DIR` si está definida. Eso sigue igual: la carpeta de datos es `TALLER_DIR` si está definida y, si no, la carpeta actual.

Lo que cambia: quiero que los datos pasen a una base **SQLite** (me dijeron que es lo que corresponde y que no hay que instalar nada), en un archivo `taller.db` dentro de esa carpeta. El archivo se crea la primera vez que se corre cualquier comando (aunque sea `listar`).

**El inventario que ya tenemos no se puede perder.** La primera vez que se corra el programa nuevo (cualquier comando), si en la carpeta de datos hay un `inventario.csv` y todavía no hay `taller.db`, hay que pasar todo ese inventario a la base y después renombrar el archivo a `inventario.csv.migrado` (no lo borres, por las dudas). Si ya hay `taller.db`, el `inventario.csv` no se toca ni se lee, aunque alguien lo vuelva a dejar ahí. El formato del archivo viejo es el que escribe el programa actual (UTF-8, con encabezado, separado por comas):

```
codigo,descripcion,stock
ACE-5W30,Aceite 5W30 bidón 4L,12
FIL-020,Filtro de aceite Gol,3
```

Los repuestos migrados quedan con costo 0 y mínimo 0, y por cada repuesto con stock mayor que cero se anota en el historial una `entrada` por ese stock con la referencia `inventario anterior` (en orden de código). La migración no es una operación que se pueda deshacer.

## Lo que ya existe (así exactamente)

```
python -m taller listar
python -m taller agregar CODIGO DESCRIPCION CANTIDAD
python -m taller buscar TEXTO
```

- `listar`: una línea `CODIGO;descripcion;stock` por repuesto, todos (también los que tienen stock 0), ordenados por código. Si no hay ninguno, no imprime nada. Sale con 0.
- `agregar`: si el código no existe lo crea con esa descripción y ese stock; si existe le suma la cantidad al stock y **no** cambia la descripción. `CANTIDAD` es un entero mayor que cero. Imprime la línea del repuesto como en `listar`. Sale con 0; si el código queda vacío, la descripción de un repuesto nuevo está vacía o la cantidad no es válida, sale con 2 y un mensaje en la salida de error.
- `buscar`: los repuestos cuyo código o descripción contienen el texto, sin distinguir mayúsculas, en el mismo formato y orden que `listar`. Sale con 0 si encontró alguno y con 1 (sin imprimir nada) si no.

En el programa nuevo, `agregar` cuenta como una entrada de stock: se anota en el historial y se puede deshacer, igual que las demás operaciones.

## Movimientos de stock

```
python -m taller entrada CODIGO CANTIDAD [--nota TEXTO]
python -m taller salida CODIGO CANTIDAD [--nota TEXTO]
python -m taller ajuste CODIGO STOCK_CONTADO --motivo TEXTO
python -m taller minimo CODIGO CANTIDAD
python -m taller stock CODIGO [--formato texto|json]
```

- `entrada`: llegó mercadería de un repuesto que ya existe (para uno nuevo está `agregar`). Suma `CANTIDAD` (entero mayor que cero).
- `salida`: venta por mostrador o lo que sea que se lleve un repuesto sin orden de trabajo. Resta `CANTIDAD` (entero mayor que cero). **Solo se puede sacar lo disponible**, que es el stock menos lo que está reservado para órdenes abiertas (ver más abajo): lo reservado ya tiene dueño.
- `ajuste`: cuando contamos el estante y no coincide. `STOCK_CONTADO` es lo que hay de verdad (entero, 0 o más) y queda como stock. El `--motivo` es obligatorio y no puede estar vacío. No se puede ajustar por debajo de lo que está reservado (si pasa eso, primero hay que arreglar las órdenes).
- `minimo`: el stock mínimo que queremos tener de ese repuesto (entero, 0 o más). Todos los repuestos empiezan con mínimo 0.
- `entrada`, `salida` y `ajuste` imprimen `CODIGO;stock_nuevo`. `minimo` imprime `CODIGO;minimo_nuevo`.
- `stock` muestra un repuesto. En texto, una línea:

```
CODIGO;descripcion;stock;reservado;disponible;minimo;costo
```

  En JSON, un objeto `{"codigo": ..., "descripcion": ..., "stock": 12, "reservado": 2, "disponible": 10, "minimo": 4, "costo": "1234.50"}`.

**Plata.** El costo de un repuesto es el último precio que le pusimos con una lista de proveedor; si nunca tuvo precio, es 0. Siempre que el programa muestre plata, va con punto decimal y exactamente dos decimales, sin separador de miles: `1234.50`, `0.00`. En el JSON la plata va como texto (`"1234.50"`), no como número, porque el contador se queja de los redondeos. Las cantidades sí van como números.

## Historial

```
python -m taller historial [CODIGO] [--formato texto|json]
```

Cada cambio en el stock físico de un repuesto queda anotado en una línea del historial: `agregar`, `entrada`, `salida`, `ajuste`, la migración, lo que se consume al cerrar una orden y lo que se deshace. Las reservas, los mínimos y los precios **no** van al historial (no cambian lo que hay en el estante). Cada línea tiene un número que empieza en 1 y sigue de a uno para siempre (nunca se reutiliza), y se muestran por número. Con `CODIGO`, solo las de ese repuesto (con su número de siempre). Si no hay líneas, no imprime nada.

En texto, una línea por movimiento:

```
numero;fecha;tipo;codigo;cantidad;stock;referencia
```

- `fecha`: fecha y hora local `AAAA-MM-DD HH:MM:SS`.
- `tipo`: `entrada` (también para `agregar` y la migración), `salida`, `ajuste`, `consumo` (al cerrar una orden) o `deshacer`.
- `cantidad`: cuánto cambió el stock, con signo menos si bajó (`5`, `-3`). En un ajuste es la diferencia entre lo contado y lo que había.
- `stock`: cómo quedó el stock de ese repuesto después del movimiento.
- `referencia`: la `--nota` en entradas y salidas (vacía si no hay), el `--motivo` en ajustes, `OT <numero>` en consumos (por ejemplo `OT 1543`), `inventario anterior` en la migración, `deshace <numero>` en lo deshecho (el número de la línea que revierte) y vacía en `agregar`.

Ejemplo:

```
1;2026-11-03 08:15:02;entrada;FIL-020;10;10;remito 4471
2;2026-11-03 09:40:11;salida;FIL-020;-2;8;
3;2026-11-04 18:02:45;ajuste;FIL-020;-1;7;conteo de fin de mes
```

En JSON, un objeto `{"movimientos": [...]}` con un objeto por línea con las claves `numero`, `fecha`, `tipo`, `codigo`, `cantidad`, `stock` y `referencia` (números como números).

## Listas de precios de los proveedores

```
python -m taller importar ARCHIVO
```

Esto es lo que más tiempo nos come. Cada proveedor manda su lista como se le canta; la exportan de su sistema o de Excel. Lo que sé de los formatos:

- Son archivos de texto tipo CSV. La primera línea siempre es el encabezado. Si el encabezado tiene algún `;`, las columnas van separadas por `;`; si no, por `,`. Los valores pueden venir entre comillas dobles (así vienen los precios con coma en los archivos separados por comas).
- La codificación es UTF-8 (algunos con BOM, los que salen de Excel) o, si el archivo no es UTF-8 válido, Latin-1 de Windows (lo que manda el proveedor que todavía usa el sistema viejo).
- Los nombres de las columnas cambian. Sin importar mayúsculas, tildes ni espacios alrededor: el código viene como `codigo`, `cod`, `sku` o `articulo`; la descripción como `descripcion`, `detalle` o `producto`; el precio como `precio`, `costo` o `precio unitario`. Puede haber otras columnas (marca, rubro, stock del proveedor...) que no nos importan. Si falta la columna de código o la de precio, la lista no sirve. La de descripción puede faltar.
- Los precios vienen de cualquier manera: `1234.50`, `1234,5`, `1.234,50`, `1,234.50`, `$ 1.234,50`, `$1234`, `12.000`. Lo que yo sé es que **nunca tienen más de dos decimales**. Así que: se ignoran el signo `$` y los espacios; si aparecen punto y coma los dos, el que está más a la derecha es el decimal y el otro separa miles; si aparece uno solo, una sola vez y seguido de uno o dos dígitos, es el decimal; si aparece seguido de tres dígitos o aparece varias veces, separa miles. El precio tiene que ser mayor que cero.
- Las líneas vacías se saltean.

Qué hace con cada fila:

- Si el código ya existe, le actualiza el costo al precio de la lista (y nada más: ni descripción, ni stock).
- Si el código no existe, crea el repuesto con la descripción de la lista, stock 0, mínimo 0 y ese costo. Si no trae descripción, la fila se rechaza (un repuesto nuevo sin descripción no me sirve).
- Una fila con el código vacío o un precio que no se entiende (o que no es mayor que cero) se rechaza.
- Si un código aparece varias veces en la misma lista, vale la última fila válida.

Las filas rechazadas no frenan la importación: lo demás se importa igual. Al terminar imprime un resumen, así exactamente:

```
nuevos;2
actualizados;5
sin_cambios;1
rechazadas;2
rechazada;7;precio inválido
rechazada;12;falta la descripción
```

`nuevos` son los repuestos que se crearon, `actualizados` los que ya existían y cambiaron de precio, `sin_cambios` los que ya existían y tenían el mismo precio (cada código cuenta una vez). Después, una línea `rechazada;<línea>;<motivo>` por fila rechazada, en orden, donde `<línea>` es el número de línea en el archivo contando el encabezado como línea 1 (y contando las líneas vacías). El motivo es texto libre, que se entienda. Sale con 0 si no hubo rechazadas y con 1 si hubo alguna (aunque las demás se hayan importado).

Si el archivo no se puede leer, está vacío o le falta la columna de código o la de precio, no importa nada, sale con 2 y lo dice en la salida de error.

## Órdenes de trabajo

Cuando entra un auto, se abre una orden de trabajo (OT) de papel con un número. El mecánico separa los repuestos que va a usar (los **reserva**) y cuando termina se cierra la orden y se descuenta lo que se usó.

```
python -m taller ot abrir NUMERO [--detalle TEXTO]
python -m taller ot reservar NUMERO CODIGO CANTIDAD
python -m taller ot cerrar NUMERO [--usado CODIGO=CANTIDAD ...]
python -m taller ot cancelar NUMERO
python -m taller ot ver NUMERO [--formato texto|json]
```

- El `NUMERO` es el de la orden de papel: solo dígitos. Una orden está `abierta`, `cerrada` o `cancelada`.
- `abrir` crea la orden abierta e imprime `ot;NUMERO;abierta`.
- `reservar` aparta `CANTIDAD` (entero mayor que cero) de un repuesto para esa orden. No cambia el stock físico, pero lo reservado ya no está disponible para nada más (ni para otra orden, ni para una salida). Solo se puede reservar lo disponible y solo en órdenes abiertas. Si se reserva varias veces el mismo repuesto en la misma orden, se suma. Imprime `NUMERO;CODIGO;total_reservado_de_ese_codigo_en_esa_orden`.
- `cerrar` descuenta del stock lo reservado y deja la orden `cerrada`. A veces el mecánico separa de más (cuatro bujías y usó tres): con `--usado CODIGO=CANTIDAD` (se puede repetir, uno por código) se dice cuánto se usó de verdad de ese repuesto, que puede ser de 0 hasta lo reservado; se consume eso y el resto vuelve a estar disponible. Los repuestos sin `--usado` se consumen enteros. Imprime una línea `CODIGO;cantidad_consumida` por cada repuesto reservado en la orden (también si se consumió 0), ordenadas por código. En el historial va una línea `consumo` por cada repuesto con consumo mayor que cero, en orden de código. Una orden sin reservas también se puede cerrar.
- `cancelar` libera todo lo reservado y deja la orden `cancelada`. Imprime `ot;NUMERO;cancelada`.
- `ver` muestra la orden. En texto, una primera línea `ot;NUMERO;estado` y después una línea `CODIGO;reservado;consumido` por cada repuesto que se reservó alguna vez en esa orden, ordenadas por código (en una orden abierta, consumido es 0; en una cerrada o cancelada, reservado es 0). En JSON, `{"numero": "1543", "estado": "abierta", "detalle": "...", "repuestos": [{"codigo": ..., "reservado": 2, "consumido": 0}]}` (`detalle` vacío si no se dio, el número como texto).

## Reportes

```
python -m taller reporte bajo-stock [--formato texto|json]
python -m taller reporte valorizacion [--formato texto|json]
```

**Bajo stock** es para saber qué pedir. Entran los repuestos cuyo **disponible** (no el stock: lo reservado ya está comprometido) es menor que su mínimo. En texto, una línea por repuesto:

```
codigo;descripcion;disponible;minimo;faltante
```

donde `faltante` es mínimo menos disponible, ordenadas por faltante de mayor a menor y, si empatan, por código. Si no hay ninguno, no imprime nada. En JSON, `{"repuestos": [{"codigo", "descripcion", "disponible", "minimo", "faltante"}...]}` en el mismo orden.

**Valorización** es cuánta plata tenemos en el estante, al costo actual de cada repuesto. Cuenta el stock físico (lo reservado sigue siendo nuestro hasta que se cierra la orden). Una línea por repuesto con stock mayor que cero, ordenadas por código:

```
codigo;descripcion;stock;costo;subtotal
```

con `subtotal` = stock × costo, y al final siempre una línea `TOTAL;<suma de los subtotales>` (si no hay nada, `TOTAL;0.00`). En JSON, `{"repuestos": [{"codigo", "descripcion", "stock", "costo", "subtotal"}...], "total": "..."}`, con la plata como texto como dije arriba.

## Deshacer

```
python -m taller deshacer
```

Nos equivocamos seguido (se carga una entrada dos veces, se importa la lista equivocada, se cierra la orden que no era). Quiero un deshacer:

- Deshace la operación más reciente que todavía no se deshizo y deja todo como estaba antes de ella. Si lo corro de nuevo, deshace la anterior, y así. `deshacer` en sí no se deshace (no hay "rehacer").
- Cuentan como operaciones: `agregar`, `entrada`, `salida`, `ajuste`, `minimo`, `importar`, `ot abrir`, `ot reservar`, `ot cerrar` y `ot cancelar`, siempre que hayan terminado bien. Un `importar` con filas rechazadas cuenta igual si cambió algún precio o creó algún repuesto. Un `importar` que no cambió ningún precio ni creó ningún repuesto no cuenta. La migración del archivo viejo tampoco.
- Por ejemplo: deshacer un `agregar` que creó un repuesto hace que el repuesto deje de existir; deshacer un `importar` devuelve los precios anteriores y saca los repuestos que esa importación creó; deshacer un `ot cerrar` vuelve a poner el stock y las reservas como estaban y la orden queda abierta otra vez; deshacer un `ot abrir` hace que la orden deje de existir.
- **Y lo del historial**: deshacer no borra nada del historial. Por cada línea del historial que haya hecho la operación deshecha, agrega una línea nueva de tipo `deshacer`, con la cantidad al revés, el stock como queda y la referencia `deshace <numero>`, en el orden inverso al que se anotaron.
- Imprime `deshecho;<operación>`, donde `<operación>` es el nombre de lo que se deshizo tal como está en la lista de arriba (`entrada`, `importar`, `ot cerrar`, etc.).
- Si no hay nada para deshacer, sale con 3.

## Errores y códigos de salida

Todo esto lo corremos también desde scripts, así que los códigos de salida importan:

- `0`: salió bien. (Salvo las excepciones de siempre: `buscar` sin resultados sale con 1, y `importar` con filas rechazadas sale con 1.)
- `2`: el pedido está mal: un argumento que falta o no es válido (cantidades que no son enteros mayores que cero, o 0 o más donde corresponde; un `--formato` que no es `texto` ni `json`; un número de orden que no son solo dígitos; un `--usado` mal escrito, de un código que no está reservado en esa orden o mayor que lo reservado; un motivo vacío), un repuesto que no existe, una orden que no existe, un archivo que no se puede usar.
- `3`: el pedido está bien pero no se puede hacer por cómo están las cosas: no alcanza el disponible (en `salida` o `ot reservar`), un ajuste por debajo de lo reservado, abrir una orden con un número que ya existe, reservar, cerrar o cancelar una orden que no está abierta, o no hay nada para deshacer.

Cuando sale con 2 o con 3: no imprime nada en la salida estándar, escribe en la salida de error qué pasó y **no cambia nada** (ni el stock, ni las órdenes, ni el historial, ni los precios).

## Otras cosas

- En el taller somos tres y hay una sola compu con esto, no hace falta pensar en que lo usen dos a la vez.
- Todo lo que imprime va en UTF-8 y separado por punto y coma, sin espacios de más, porque lo pegamos en planillas.
- El año que viene esto lo va a mantener otra persona (mi sobrino se va a estudiar afuera), así que te pido que quede ordenado y con pruebas.

Gracias. Cualquier cosa que no esté acá y no cambie lo que te pedí, decidila vos con sentido común.
