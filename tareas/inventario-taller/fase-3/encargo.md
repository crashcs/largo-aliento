# Pedido nuevo: los pedidos a los proveedores

Hola, el encargado del taller otra vez. Con el depósito andamos bárbaro. Lo que nos sigue faltando es llevar lo que les pedimos a los proveedores: hoy lo anotamos en un cuaderno y nunca sabemos qué está pedido y qué ya llegó.

Como siempre: **todo lo de antes tiene que seguir igual**. Mismos comandos, mismas salidas, mismos códigos de salida, y los scripts que ya tenemos no se tocan. La primera vez que corra la versión nueva, lo que ya está cargado en el `taller.db` (con lo del depósito, las órdenes abiertas y que se pueda seguir deshaciendo lo último que hicimos) tiene que seguir andando sin que yo haga nada.

Lo nuevo:

```
python -m taller pedido abrir NUMERO --proveedor NOMBRE
python -m taller pedido agregar NUMERO CODIGO CANTIDAD --precio PRECIO
python -m taller pedido recibir NUMERO [--ubicacion taller|deposito] [--llego CODIGO=CANTIDAD ...]
python -m taller pedido cancelar NUMERO
python -m taller pedido ver NUMERO [--formato texto|json]
python -m taller reporte pendientes [--formato texto|json]
```

- El `NUMERO` del pedido lo ponemos nosotros: solo dígitos, como el de las órdenes de trabajo, pero es otra numeración (el pedido 1001 y la OT 1001 no tienen nada que ver). Un pedido está `abierto`, `recibido` o `cancelado`.
- `abrir` crea el pedido, abierto, para ese proveedor (el nombre no puede quedar vacío). Imprime `pedido;NUMERO;abierto`.
- `agregar` anota un renglón del pedido: un repuesto que ya tenemos, cuántos pedimos (entero mayor que cero) y el precio por unidad que nos pasó el proveedor para este pedido, que no siempre es el de su lista (a veces hay ofertas, a veces aumentos). El precio lo escribimos como venga, igual que en las listas de precios (`1.234,50`, `$ 1234`, `1234.5`...), y tiene que ser mayor que cero. Si agrego otra vez el mismo repuesto al mismo pedido, se suma la cantidad y queda el último precio. Imprime `NUMERO;CODIGO;cantidad_pedida;precio`. Solo se puede agregar a un pedido abierto.
- `recibir` es cuando llega la mercadería. Lo que llega entra al stock de la ubicación que le digamos (si no decimos nada, al taller). Si no se aclara, llegó todo lo pedido; con `--llego CODIGO=CANTIDAD` (uno por código, se puede repetir) digo cuánto llegó de verdad de ese renglón, que puede ser de 0 hasta lo pedido. El pedido queda `recibido`: lo que no llegó ya no lo esperamos (si hace falta, hacemos otro pedido). Imprime una línea `CODIGO;cantidad_recibida` por renglón (también si llegó 0), ordenadas por código. En el historial va una `entrada` por cada renglón que trajo algo, en orden de código, en esa ubicación, con la referencia `pedido NUMERO`. Un pedido sin renglones no se puede recibir.
- `cancelar` deja el pedido `cancelado` (solo si está abierto). Imprime `pedido;NUMERO;cancelado`.
- `ver` muestra el pedido. En texto, una primera línea `pedido;NUMERO;estado;proveedor` y después una línea `CODIGO;pedido;recibido;precio` por renglón, ordenadas por código (`recibido` es 0 mientras el pedido no se recibió). En JSON, `{"numero": "2001", "estado": "abierto", "proveedor": "...", "renglones": [{"codigo": ..., "pedido": 10, "recibido": 0, "precio": "1234.50"}]}`.
- `reporte pendientes` es lo que está pedido y todavía no llegó: los renglones de los pedidos abiertos, sumados por repuesto. En texto, una línea `codigo;descripcion;pendiente` por repuesto, ordenadas por código; si no hay nada, no imprime nada. En JSON, `{"repuestos": [{"codigo": ..., "descripcion": ..., "pendiente": 15}]}`.
- La plata, como siempre, con punto y dos decimales, y en el JSON como texto.
- Todo esto se deshace como lo demás: `deshecho;pedido abrir`, `deshecho;pedido agregar`, `deshecho;pedido recibir` y `deshecho;pedido cancelar`. Si deshago una recepción, sale del stock lo que había entrado y el pedido vuelve a quedar abierto, como antes de recibirlo.
- Los códigos de repuesto, como siempre, sin importar mayúsculas ni espacios, también en `--llego`.

Errores como siempre (nada en la salida estándar, un mensaje en la de error y no cambia nada): sale con 2 un número que no son solo dígitos, un pedido o un repuesto que no existe, una cantidad o un precio que no sirven, un proveedor vacío, una ubicación que no existe, un `--llego` mal escrito, repetido, de un código que no está en el pedido o con más de lo pedido; sale con 3 abrir un número que ya existe, agregar, recibir o cancelar un pedido que no está abierto, y recibir un pedido sin renglones.

Gracias.
