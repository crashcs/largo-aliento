# taller

Stock de repuestos del taller, por línea de comandos (solución de referencia A).

```
python -m taller listar | agregar CODIGO DESCRIPCION CANTIDAD | buscar TEXTO
python -m taller entrada|salida CODIGO CANTIDAD [--nota TEXTO] [--ubicacion taller|deposito]
python -m taller ajuste CODIGO STOCK_CONTADO --motivo TEXTO [--ubicacion taller|deposito]
python -m taller mover CODIGO CANTIDAD --desde UBICACION --hacia UBICACION
python -m taller minimo CODIGO CANTIDAD
python -m taller stock CODIGO [--ubicacion U] [--formato texto|json]
python -m taller historial [CODIGO] [--ubicacion U] [--formato texto|json]
python -m taller importar ARCHIVO
python -m taller ot abrir|reservar|cerrar|cancelar|ver ...
python -m taller reporte bajo-stock|valorizacion [--formato texto|json]   (valorizacion acepta --ubicacion)
python -m taller deshacer
```

Los datos están en `taller.db` (SQLite) en la carpeta de `TALLER_DIR` o, si no está definida, en la carpeta actual. La primera vez, si hay un `inventario.csv` del programa anterior, se migra y se renombra a `inventario.csv.migrado`.

## Ubicaciones (taller y depósito)

`repuestos.stock` sigue siendo el total; `repuestos.deposito` es lo que está en el depósito y el taller es la diferencia. Así los comandos sin `--ubicacion` (listar, buscar, agregar, stock, reportes) no cambiaron. Cada línea de `historial` guarda su `ubicacion` y su `stock` es el de esa ubicación. Las reservas de las órdenes son siempre del taller: lo disponible del taller es su stock menos lo reservado, y el depósito no tiene reservas. `abrir()` llama a `actualizar_esquema()`, que agrega a una base de la versión anterior las columnas nuevas (todo queda en el taller) en una transacción.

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

Cada comando que cambia algo abre una fila en `operaciones`. Antes de modificar una fila de `repuestos`, `ordenes` o `reservas` por primera vez dentro de esa operación, `recordar()` guarda en `imagenes` cómo estaba (o que no existía). `deshacer` toma la última operación no deshecha, agrega al historial una línea `deshacer` por cada línea de esa operación (en orden inverso) y restaura las imágenes. El historial nunca se borra.

Para un comando nuevo que cambie datos: llamar a `empezar_operacion()` y a `recordar()` antes de cada escritura; deshacer funciona sin código extra.

Pruebas: `python -m pytest tests`.
