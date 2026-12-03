# taller

Stock de repuestos del taller, por línea de comandos (solución de referencia A).

```
python -m taller listar | agregar CODIGO DESCRIPCION CANTIDAD | buscar TEXTO
python -m taller entrada|salida CODIGO CANTIDAD [--nota TEXTO] [--ubicacion taller|deposito|camioneta]
python -m taller ajuste CODIGO STOCK_CONTADO --motivo TEXTO [--ubicacion taller|deposito|camioneta]
python -m taller mover CODIGO CANTIDAD --desde UBICACION --hacia UBICACION
python -m taller descargar
python -m taller minimo CODIGO CANTIDAD
python -m taller stock CODIGO [--ubicacion U] [--formato texto|json]
python -m taller historial [CODIGO] [--ubicacion U] [--formato texto|json]
python -m taller importar ARCHIVO
python -m taller ot abrir|reservar|cerrar|cancelar|ver ...
python -m taller pedido abrir|agregar|recibir|cancelar|ver ...
python -m taller reporte bajo-stock|valorizacion|pendientes|ubicaciones [--formato texto|json]   (valorizacion acepta --ubicacion)
python -m taller deshacer
```

Los datos están en `taller.db` (SQLite) en la carpeta de `TALLER_DIR` o, si no está definida, en la carpeta actual. La primera vez, si hay un `inventario.csv` del programa anterior, se migra y se renombra a `inventario.csv.migrado`.

## Ubicaciones (taller, depósito y camioneta)

`repuestos.stock` sigue siendo el total; `repuestos.deposito` y `repuestos.camioneta` son lo que está en el depósito y en la camioneta, y el taller es la diferencia. Así los comandos sin `--ubicacion` (listar, buscar, agregar, stock, reportes) no cambiaron. Cada línea de `historial` guarda su `ubicacion` y su `stock` es el de esa ubicación. Las reservas de las órdenes son siempre del taller: lo disponible del taller es su stock menos lo reservado, y el depósito y la camioneta no tienen reservas. `mover` agrega el stock de la camioneta a lo que imprime solo si la camioneta es el origen o el destino; `descargar` es un `mover` de la camioneta al taller por cada repuesto, en una sola operación (con la camioneta vacía no abre ninguna). `abrir()` llama a `actualizar_esquema()`, que agrega a una base de la versión anterior las columnas nuevas (todo queda en el taller) en una transacción.

## Pedidos a proveedores

Dos tablas nuevas: `pedidos` (número, estado, proveedor) y `renglones` (número, código, pedido, recibido, precio en centavos). El precio se lee con el mismo `interpretar_precio` de las listas. `pedido recibir` hace una `entrada` por renglón que trajo algo (con `mover_stock`, en la ubicación pedida y con la referencia `pedido NUMERO`) y le pone al repuesto como costo el precio del renglón (respuesta del cliente: el costo es lo último que se pagó). `reporte pendientes` suma los renglones de los pedidos abiertos. `actualizar_esquema()` también crea las tablas que falten, así una base de la versión anterior se actualiza sola.

## Módulos

| Módulo | Qué hace |
|---|---|
| `__main__.py` | argumentos (argparse), una transacción por comando, códigos de salida |
| `comandos.py` | una función por comando; devuelve las líneas a imprimir y el código |
| `base.py` | esquema, apertura y migración, historial, diario de operaciones y deshacer |
| `listas.py` | lectura de listas de proveedores (codificación, separador, columnas, precios) |
| `valores.py` | validación de argumentos y formato de la plata (centavos enteros) |
| `errores.py` | `ErrorDeDatos` (código 2) y `NoSePuede` (código 3) |

## Deshacer

Cada comando que cambia algo abre una fila en `operaciones`. Antes de modificar una fila de `repuestos`, `ordenes`, `reservas`, `pedidos` o `renglones` por primera vez dentro de esa operación, `recordar()` guarda en `imagenes` cómo estaba (o que no existía). `deshacer` toma la última operación no deshecha, agrega al historial una línea `deshacer` por cada línea de esa operación (en orden inverso) y restaura las imágenes. El historial nunca se borra.

Para un comando nuevo que cambie datos: llamar a `empezar_operacion()` y a `recordar()` antes de cada escritura; deshacer funciona sin código extra.

Pruebas: `python -m pytest tests`.
