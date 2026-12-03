# Pedido nuevo: la camioneta

Hola, el encargado otra vez. Ya sé que cuando hicimos lo del depósito les dije que iban a ser dos ubicaciones y nada más. Bueno: compramos una camioneta para el auxilio y para ir a buscar repuestos, y anda cargada con cosas. Necesito que el programa la tenga como una ubicación más.

Como siempre: **todo lo de antes tiene que seguir igual**. Mismos comandos, mismas salidas, mismos códigos de salida, y los scripts que ya tenemos no se tocan. La primera vez que corra la versión nueva, lo que ya está cargado en el `taller.db` (con el depósito, los pedidos, las órdenes abiertas y que se pueda seguir deshaciendo lo último que hicimos) tiene que seguir andando sin que yo haga nada. Hoy no hay nada en la camioneta.

Lo nuevo:

- Hay una tercera ubicación: `camioneta`. Todo lo que hoy acepta `--ubicacion taller|deposito` (`entrada`, `salida`, `ajuste`, `stock`, `historial`, `reporte valorizacion` y `pedido recibir`) acepta también `camioneta`, y funciona igual que con las otras dos. Sin `--ubicacion`, lo de siempre: `entrada`, `salida`, `ajuste` y `pedido recibir` son en el taller, y `listar`, `buscar`, `stock` y los reportes muestran el total, ahora de las tres.
- `mover` lleva de cualquier ubicación a cualquier otra, con las mismas reglas y las mismas dos líneas en el historial. Si el movimiento es entre el taller y el depósito, imprime lo mismo que ahora (`CODIGO;stock_en_taller;stock_en_deposito`). Si la camioneta es el origen o el destino, imprime `CODIGO;stock_en_taller;stock_en_deposito;stock_en_camioneta`.
- Las órdenes de trabajo siguen igual: reservan y consumen solo del taller. Lo que está en la camioneta nunca cuenta para reservar y nunca está reservado.
- Comando nuevo, para cuando vuelve la camioneta y se baja todo al taller:

  ```
  python -m taller descargar
  ```

  Lleva al taller todo lo que hay en la camioneta. Por cada repuesto que tenía algo en la camioneta, en orden de código, imprime `CODIGO;cantidad` y van al historial las mismas dos líneas `movimiento` que haría `mover` (la que resta en la camioneta con `hacia taller` y la que suma en el taller con `desde camioneta`). Si la camioneta está vacía, no imprime nada, sale con 0 y no hay nada que deshacer. Se deshace entero, de una vez: `deshecho;descargar`.
- Reporte nuevo:

  ```
  python -m taller reporte ubicaciones [--formato texto|json]
  ```

  Una línea por repuesto que tenga algo en alguna ubicación, ordenadas por código: `codigo;descripcion;taller;deposito;camioneta;total`. Si no hay nada, no imprime nada. En JSON, `{"repuestos": [{"codigo": ..., "descripcion": ..., "taller": 3, "deposito": 6, "camioneta": 0, "total": 9}]}`.

Errores como siempre (nada en la salida estándar, un mensaje en la de error y no cambia nada): una ubicación que no sea `taller`, `deposito` ni `camioneta` sale con 2, y lo demás como hasta ahora.

Gracias.
