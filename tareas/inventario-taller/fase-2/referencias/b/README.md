# taller

Stock de repuestos del taller, por línea de comandos.

```
python -m taller listar
python -m taller agregar CODIGO DESCRIPCION CANTIDAD
python -m taller buscar TEXTO

python -m taller entrada CODIGO CANTIDAD [--nota TEXTO] [--ubicacion taller|deposito]
python -m taller salida CODIGO CANTIDAD [--nota TEXTO] [--ubicacion taller|deposito]
python -m taller ajuste CODIGO STOCK_CONTADO --motivo TEXTO [--ubicacion taller|deposito]
python -m taller mover CODIGO CANTIDAD --desde UBICACION --hacia UBICACION
python -m taller minimo CODIGO CANTIDAD
python -m taller stock CODIGO [--ubicacion U] [--formato texto|json]
python -m taller historial [CODIGO] [--ubicacion U] [--formato texto|json]
python -m taller importar ARCHIVO
python -m taller ot abrir NUMERO [--detalle TEXTO]
python -m taller ot reservar NUMERO CODIGO CANTIDAD
python -m taller ot cerrar NUMERO [--usado CODIGO=CANTIDAD ...]
python -m taller ot cancelar NUMERO
python -m taller ot ver NUMERO [--formato texto|json]
python -m taller reporte bajo-stock [--formato texto|json]
python -m taller reporte valorizacion [--ubicacion U] [--formato texto|json]
python -m taller deshacer
```

Se corre parado en la carpeta de los datos, con esta carpeta en el `PYTHONPATH`.
Los datos están en `taller.db` (SQLite), en la carpeta que diga la variable
`TALLER_DIR` o, si no está definida, en la carpeta actual. La primera vez, si
hay un `inventario.csv` del programa anterior y no hay `taller.db`, se migra y
el archivo se renombra a `inventario.csv.migrado`.

Códigos de salida: 0 bien (salvo `buscar` sin resultados y `importar` con
filas rechazadas: 1); 2 pedido mal hecho o algo que no existe; 3 no se puede
por el estado actual. Con 2 o 3 no se imprime nada en la salida estándar y no
cambia nada.

## Cómo está organizado el código

| módulo | qué tiene |
|---|---|
| `cli.py` | argumentos (argparse), qué correr para cada comando, transacción y salida |
| `modelo.py` | clases del dominio: `Repuesto`, `OrdenDeTrabajo`, `Reserva`, `Movimiento` |
| `repositorio.py` | `Almacen`: el único lugar con SQL; esquema, transacciones, lectura y escritura de las clases del modelo |
| `migracion.py` | pasar `inventario.csv` a la base |
| `operaciones.py` | una clase por operación que cambia datos (`Agregar`, `Entrada`, `Salida`, `Ajuste`, `Minimo`, `Importar`, `AbrirOT`, `Reservar`, `CerrarOT`, `CancelarOT`); cada una sabe aplicarse y revertirse |
| `deshacer.py` | el comando `deshacer` |
| `consultas.py` | comandos que solo muestran: `listar`, `buscar`, `stock`, `historial`, `ot ver`, reportes |
| `listas_precios.py` | leer listas de proveedores (codificación, separador, columnas, precios) |
| `valores.py` | validar argumentos (códigos, cantidades, número de orden) |
| `formato.py` | plata con dos decimales, JSON, líneas con `;` |
| `errores.py` | `ErrorDeDatos` (sale con 2) y `ErrorDeEstado` (sale con 3) |

### Ubicaciones

Hay dos: `taller` y `deposito`. `Repuesto.stock` es el total y `Repuesto.ubicaciones` el reparto, que el `Almacen` guarda en la tabla `existencias`; cada `Movimiento` sabe en qué ubicación pasó. Las reservas de las órdenes son siempre del taller (`Almacen.disponible(repuesto, TALLER)`); el depósito no tiene reservas. `Mover` es una operación más, y se revierte como las demás. Al abrir una base de la versión anterior (sin `existencias`), el `Almacen` la pasa a ubicaciones dentro de la misma transacción: todo lo que había queda en el taller.

### Deshacer

Cada operación que termina bien queda registrada en la tabla `operaciones`
con su nombre y un JSON chico con lo necesario para revertirla (por ejemplo,
el mínimo anterior, los precios anteriores y los repuestos creados por una
importación, o las reservas que tenía una orden antes de cerrarla). Las
líneas del historial que anotó la operación quedan marcadas con su número.

`deshacer` toma la última operación no deshecha y llama a `revertir` de su
clase, que aplica la operación inversa: por cada línea de historial de la
operación, en orden inverso, devuelve la cantidad y anota una línea
`deshacer` con referencia `deshace <numero>`; después restaura lo que no es
stock (repuesto creado, reservas, estado de la orden, precios, mínimo). Como
se deshace siempre la más reciente, la inversa corre sobre el mismo estado que
dejó la operación. Nada se borra del historial.

Pruebas: `python -m pytest tests`.
