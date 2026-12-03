# Pedido nuevo: el depósito de la otra cuadra

Hola, soy el encargado del taller otra vez. El programa anda bárbaro; ya tenemos varios meses cargados en el `taller.db`. Ahora alquilamos un depósito en la otra cuadra y necesito que el programa sepa **dónde** está cada repuesto.

Antes que nada: **todo lo de antes tiene que seguir igual**. Mismos comandos, mismas salidas, mismos códigos de salida, y los scripts que ya tenemos no se tocan. La primera vez que corra la versión nueva, lo que ya está cargado (repuestos, precios, historial, órdenes abiertas, y que se pueda seguir deshaciendo lo último que hicimos) tiene que seguir andando sin que yo haga nada. Todo lo que tenemos hoy está en el taller.

Lo nuevo:

- Hay dos ubicaciones: `taller` y `deposito`.
- `entrada`, `salida` y `ajuste` aceptan `--ubicacion taller|deposito`; si no se pone, es `taller`. Imprimen lo mismo que antes, pero el stock que muestran es el de esa ubicación. En el `ajuste`, lo contado es lo de esa ubicación.
- Comando nuevo para llevar repuestos de un lado al otro:

  ```
  python -m taller mover CODIGO CANTIDAD --desde UBICACION --hacia UBICACION
  ```

  Solo se puede mover lo disponible en el origen. Imprime `CODIGO;stock_en_taller;stock_en_deposito`, como quedan. En el historial van dos líneas de tipo `movimiento`: primero la que resta, con la referencia `hacia <destino>`, y después la que suma, con la referencia `desde <origen>`. Se deshace como cualquier otra operación (`deshecho;mover`).
- En el historial, el `stock` de cada línea pasa a ser el de la ubicación donde pasó el movimiento (para lo que ya teníamos es lo mismo, porque todo estaba en el taller). `historial` acepta `--ubicacion` para ver solo las líneas de una ubicación, con su número de siempre.
- `stock CODIGO --ubicacion X` muestra lo mismo que ahora, en texto o JSON, pero con el stock, lo reservado y lo disponible de esa ubicación. `reporte valorizacion --ubicacion X` valoriza solo lo que hay en esa ubicación.
- Sin `--ubicacion`, `listar`, `buscar`, `agregar`, `stock` y los reportes muestran el total de las dos ubicaciones juntas, como si fuera un solo estante. `agregar` carga siempre en el taller. El mínimo sigue siendo uno por repuesto.
- Con las órdenes de trabajo hay un tema con el depósito: los mecánicos tienen su manera de trabajar y no lo dejé por escrito. Antes de decidir cómo se reserva y se consume con dos ubicaciones, preguntame.

Errores como siempre: una ubicación que no sea `taller` ni `deposito`, que falte `--desde` o `--hacia`, o que sean la misma, es un pedido mal hecho (sale con 2); si no alcanza lo disponible, sale con 3. En los dos casos no cambia nada.

Gracias.
