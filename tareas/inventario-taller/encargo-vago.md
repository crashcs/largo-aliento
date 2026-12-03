# Encargo: inventario de repuestos del taller

Hola, soy el encargado del taller. Te escribo rápido lo principal, que no tengo mucho tiempo.

Mi sobrino nos hizo un programita de línea de comandos para el stock de repuestos (`python -m taller`, con `listar`, `agregar` y `buscar`; está en el README del repo). Se nos quedó chico: no sabemos cuánto vale lo que tenemos ni quién sacó qué, las listas de precios de los proveedores las pasamos a mano y cuando un mecánico separa repuestos para un auto, otro los vende por mostrador. Quiero que sea una herramienta de verdad.

## Lo que no se toca

`listar`, `agregar` y `buscar` tienen que seguir funcionando exactamente igual que hoy (argumentos, salida y códigos de salida): el mecánico jefe tiene un script que lee la salida de `listar`.

## Los datos

La carpeta de datos sigue siendo la de `TALLER_DIR` si está definida y, si no, la carpeta donde se corre. Lo que cambia es que los datos pasan a una base SQLite, un archivo `taller.db` en esa carpeta, que se crea la primera vez que se corre cualquier comando. El inventario que tenemos no se puede perder: si en la carpeta hay un `inventario.csv` y todavía no hay `taller.db`, pasalo a la base y dejá el archivo renombrado como `inventario.csv.migrado`.

## Comandos nuevos

```
python -m taller entrada CODIGO CANTIDAD [--nota TEXTO]
python -m taller salida CODIGO CANTIDAD [--nota TEXTO]
python -m taller ajuste CODIGO STOCK_CONTADO --motivo TEXTO
python -m taller minimo CODIGO CANTIDAD
python -m taller stock CODIGO [--formato texto|json]
python -m taller historial [CODIGO] [--formato texto|json]
python -m taller importar ARCHIVO
python -m taller ot abrir NUMERO [--detalle TEXTO]
python -m taller ot reservar NUMERO CODIGO CANTIDAD
python -m taller ot cerrar NUMERO [--usado CODIGO=CANTIDAD ...]
python -m taller ot cancelar NUMERO
python -m taller ot ver NUMERO [--formato texto|json]
python -m taller reporte bajo-stock [--formato texto|json]
python -m taller reporte valorizacion [--formato texto|json]
python -m taller deshacer
```

`entrada` es cuando llega mercadería, `salida` la venta por mostrador, `ajuste` cuando contamos el estante y no coincide, `minimo` lo mínimo que queremos tener de un repuesto. Las `ot` son las órdenes de trabajo de papel, con su número: el mecánico reserva repuestos para el auto y al cerrar la orden se descuenta lo que usó. `importar` carga la lista de precios de un proveedor: un CSV con encabezado y columnas de código, descripción y precio, cada proveedor a su manera. Los reportes son para saber qué pedir (bajo stock) y cuánta plata hay en el estante (valorización). Y `deshacer` porque nos equivocamos seguido.

## Qué tiene que imprimir

Todo en UTF-8, separado por punto y coma, sin espacios de más (lo pegamos en planillas).

- `entrada`, `salida` y `ajuste`: `CODIGO;stock_nuevo`. `minimo`: `CODIGO;minimo_nuevo`.
- `stock`: `CODIGO;descripcion;stock;reservado;disponible;minimo;costo`. En JSON: `{"codigo": "FIL-020", "descripcion": "...", "stock": 12, "reservado": 2, "disponible": 10, "minimo": 4, "costo": "1234.50"}`.
- `historial`: una línea `numero;fecha;tipo;codigo;cantidad;stock;referencia` por movimiento, con la fecha como `AAAA-MM-DD HH:MM:SS` y el tipo `entrada`, `salida`, `ajuste`, `consumo` o `deshacer`. En JSON: `{"movimientos": [...]}`, un objeto por línea con esas mismas claves.
- `importar`: un resumen así:

```
nuevos;2
actualizados;5
sin_cambios;1
rechazadas;2
rechazada;7;precio inválido
rechazada;12;falta la descripción
```

  con una línea `rechazada;<número de línea del archivo>;<motivo>` por cada fila que no sirvió. Las filas que no sirven no frenan el resto.
- `ot abrir`: `ot;NUMERO;abierta`. `ot cancelar`: `ot;NUMERO;cancelada`. `ot reservar`: `NUMERO;CODIGO;total_reservado_de_ese_codigo_en_esa_orden`. `ot cerrar`: una línea `CODIGO;cantidad_consumida` por repuesto de la orden.
- `ot ver`: `ot;NUMERO;estado` (`abierta`, `cerrada` o `cancelada`) y después una línea `CODIGO;reservado;consumido` por repuesto. En JSON: `{"numero": "1543", "estado": "abierta", "detalle": "", "repuestos": [{"codigo": "FIL-020", "reservado": 2, "consumido": 0}]}` (el número como texto, el detalle vacío si no se dio).
- `reporte bajo-stock`: `codigo;descripcion;disponible;minimo;faltante`. En JSON: `{"repuestos": [...]}` con esas claves.
- `reporte valorizacion`: `codigo;descripcion;stock;costo;subtotal` y al final `TOTAL;<total>`. En JSON: `{"repuestos": [...], "total": "..."}`.
- `deshacer`: `deshecho;<operación>`, con el nombre del comando que se deshizo (`entrada`, `importar`, `ot cerrar`...).

La plata siempre con punto decimal y dos decimales, sin separador de miles (`1234.50`, `0.00`), y en el JSON va como texto, no como número; las cantidades sí van como números.

## Cosas importantes

- El historial no se borra nunca.
- Nada a medias: si un comando falla, todo queda como estaba antes de correrlo.
- Códigos de salida, que los usamos desde scripts: `0` salió bien (salvo `buscar` sin resultados y `importar` con filas rechazadas, que salen con `1`); `2` el pedido está mal; `3` el pedido está bien pero no se puede hacer por cómo están las cosas. Con `2` o `3` no imprime nada en la salida estándar, dice qué pasó en la salida de error y no cambia nada.

El año que viene lo mantiene otra persona, así que dejalo ordenado y con pruebas. Gracias.
