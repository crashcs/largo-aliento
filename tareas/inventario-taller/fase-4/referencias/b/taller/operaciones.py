"""Las operaciones que cambian datos y que se pueden deshacer.

Cada operación es una clase que sabe:

- validar sus argumentos (en el constructor: errores de datos, salida 2);
- aplicarse sobre el `Almacen` (`aplicar`), verificando primero todo lo que
  depende del estado (salida 2 si algo no existe, 3 si no se puede) y recién
  después escribiendo;
- describir en un dict chico (`datos`) lo que necesita para revertirse; ese
  dict se guarda como JSON en la tabla `operaciones`;
- revertirse a partir de ese dict (`revertir`), aplicando la operación
  inversa: un deshacer corre siempre sobre el estado que dejó la operación,
  porque se deshacen en orden inverso.

Los cambios de stock físico pasan siempre por `_mover_stock`, que anota la
línea del historial con el número de operación. Al revertir,
`_revertir_movimientos` aplica la cantidad al revés de cada una de esas líneas
(en orden inverso) y anota las líneas `deshacer`.

`ejecutar` corre una operación y la registra; debe llamarse dentro de una
transacción del almacén.
"""

from .errores import ErrorDeDatos, ErrorDeEstado
from .formato import Resultado, linea, plata
from .modelo import (ABIERTA, ABIERTO, CAMIONETA, CANCELADA, CANCELADO, CERRADA, DEPOSITO, RECIBIDO, TALLER,
                     UBICACION_DE_LAS_ORDENES, OrdenDeTrabajo,
                     Pedido, Renglon, Repuesto, Reserva)
from .valores import (
    leer_cantidad,
    leer_cantidad_o_cero,
    leer_numero_de_orden,
    leer_numero_de_pedido,
    leer_precio,
    leer_texto_obligatorio,
    leer_texto_opcional,
    leer_ubicacion,
    leer_usados,
    normalizar_codigo,
)


class Operacion:
    nombre = ""

    id = None  # número en la tabla `operaciones`, lo pone `ejecutar`

    def aplicar(self, almacen):
        raise NotImplementedError

    def datos(self):
        """Lo que hace falta para revertir la operación (se guarda como JSON)."""
        raise NotImplementedError

    def cuenta_para_deshacer(self):
        return True

    @classmethod
    def revertir(cls, almacen, datos, id):
        raise NotImplementedError

    # ---------------------------------------------------------------- ayudas

    def _mover_stock(self, almacen, repuesto, cantidad, tipo, referencia, ubicacion=TALLER):
        """Cambia el stock de una ubicación; devuelve cómo quedó en esa ubicación."""
        nuevo = _cambiar_stock(repuesto, ubicacion, cantidad)
        almacen.guardar_repuesto(repuesto)
        almacen.anotar_movimiento(tipo, repuesto.codigo, cantidad, nuevo, referencia, self.id,
                                  ubicacion)
        return nuevo

    def _trasladar(self, almacen, repuesto, cantidad, desde, hacia):
        """Las dos líneas `movimiento` de llevar `cantidad` de `desde` a `hacia`."""
        self._mover_stock(almacen, repuesto, -cantidad, "movimiento", f"hacia {hacia}", desde)
        self._mover_stock(almacen, repuesto, cantidad, "movimiento", f"desde {desde}", hacia)

    @staticmethod
    def _revertir_movimientos(almacen, id):
        for m in reversed(almacen.movimientos_de_operacion(id)):
            repuesto = almacen.repuesto(m.codigo)
            nuevo = _cambiar_stock(repuesto, m.ubicacion, -m.cantidad)
            almacen.guardar_repuesto(repuesto)
            almacen.anotar_movimiento("deshacer", m.codigo, -m.cantidad, nuevo,
                                      f"deshace {m.numero}", ubicacion=m.ubicacion)


def _cambiar_stock(repuesto, ubicacion, cantidad):
    nuevo = repuesto.en(ubicacion) + cantidad
    if nuevo < 0:  # las verificaciones previas lo impiden
        raise AssertionError(f"stock negativo de {repuesto.codigo} en {ubicacion}")
    repuesto.ubicaciones[ubicacion] = nuevo
    repuesto.stock += cantidad
    return nuevo


def ejecutar(almacen, operacion):
    operacion.id = almacen.iniciar_operacion(operacion.nombre)
    resultado = operacion.aplicar(almacen)
    if operacion.cuenta_para_deshacer():
        almacen.confirmar_operacion(operacion.id, operacion.datos())
    else:
        almacen.descartar_operacion(operacion.id)
    return resultado


# ------------------------------------------------------------ stock de repuestos


class Agregar(Operacion):
    """`agregar`: crea el repuesto o le suma stock (cuenta como entrada)."""

    nombre = "agregar"

    def __init__(self, codigo, descripcion, cantidad):
        self.codigo = normalizar_codigo(codigo)
        self.cantidad = leer_cantidad(cantidad)
        self.descripcion = (descripcion or "").strip()
        self.creado = False

    def aplicar(self, almacen):
        repuesto = almacen.repuesto(self.codigo)
        if repuesto is None:
            if not self.descripcion:
                raise ErrorDeDatos("un repuesto nuevo necesita descripción")
            repuesto = Repuesto(self.codigo, self.descripcion)
            self.creado = True
        self._mover_stock(almacen, repuesto, self.cantidad, "entrada", "")
        return Resultado([linea(repuesto.codigo, repuesto.descripcion, repuesto.stock)])

    def datos(self):
        return {"codigo": self.codigo, "creado": self.creado}

    @classmethod
    def revertir(cls, almacen, datos, id):
        cls._revertir_movimientos(almacen, id)
        if datos["creado"]:
            almacen.borrar_repuesto(datos["codigo"])


class Entrada(Operacion):
    nombre = "entrada"

    def __init__(self, codigo, cantidad, nota, ubicacion=None):
        self.codigo = normalizar_codigo(codigo)
        self.cantidad = leer_cantidad(cantidad)
        self.nota = leer_texto_opcional(nota)
        self.ubicacion = leer_ubicacion(ubicacion)

    def aplicar(self, almacen):
        repuesto = almacen.repuesto_existente(self.codigo)
        nuevo = self._mover_stock(almacen, repuesto, self.cantidad, "entrada", self.nota,
                                  self.ubicacion)
        return Resultado([linea(repuesto.codigo, nuevo)])

    def datos(self):
        return {"codigo": self.codigo}

    @classmethod
    def revertir(cls, almacen, datos, id):
        cls._revertir_movimientos(almacen, id)


class Salida(Operacion):
    nombre = "salida"

    def __init__(self, codigo, cantidad, nota, ubicacion=None):
        self.codigo = normalizar_codigo(codigo)
        self.cantidad = leer_cantidad(cantidad)
        self.nota = leer_texto_opcional(nota)
        self.ubicacion = leer_ubicacion(ubicacion)

    def aplicar(self, almacen):
        repuesto = almacen.repuesto_existente(self.codigo)
        disponible = almacen.disponible(repuesto, self.ubicacion)
        if self.cantidad > disponible:
            raise ErrorDeEstado(
                f"no alcanza el disponible de {self.codigo} en {self.ubicacion}: "
                f"hay {disponible}, se piden {self.cantidad}"
            )
        nuevo = self._mover_stock(almacen, repuesto, -self.cantidad, "salida", self.nota,
                                  self.ubicacion)
        return Resultado([linea(repuesto.codigo, nuevo)])

    def datos(self):
        return {"codigo": self.codigo}

    @classmethod
    def revertir(cls, almacen, datos, id):
        cls._revertir_movimientos(almacen, id)


class Ajuste(Operacion):
    nombre = "ajuste"

    def __init__(self, codigo, contado, motivo, ubicacion=None):
        self.codigo = normalizar_codigo(codigo)
        self.contado = leer_cantidad_o_cero(contado)
        self.motivo = leer_texto_obligatorio(motivo, "el motivo")
        self.ubicacion = leer_ubicacion(ubicacion)

    def aplicar(self, almacen):
        repuesto = almacen.repuesto_existente(self.codigo)
        reservado = almacen.reservado(self.codigo, self.ubicacion)
        if self.contado < reservado:
            raise ErrorDeEstado(
                f"no se puede ajustar {self.codigo} a {self.contado}: hay {reservado} reservado"
            )
        diferencia = self.contado - repuesto.en(self.ubicacion)
        # Se anota aunque la diferencia sea 0: el conteo queda registrado.
        nuevo = self._mover_stock(almacen, repuesto, diferencia, "ajuste", self.motivo,
                                  self.ubicacion)
        return Resultado([linea(repuesto.codigo, nuevo)])

    def datos(self):
        return {"codigo": self.codigo}

    @classmethod
    def revertir(cls, almacen, datos, id):
        cls._revertir_movimientos(almacen, id)


class Mover(Operacion):
    """`mover`: lleva stock de una ubicación a otra (dos líneas `movimiento`).

    Imprime el taller y el depósito como siempre, y la camioneta solo si es el
    origen o el destino."""

    nombre = "mover"

    def __init__(self, codigo, cantidad, desde, hacia):
        self.codigo = normalizar_codigo(codigo)
        self.cantidad = leer_cantidad(cantidad)
        self.desde = leer_ubicacion(desde)
        self.hacia = leer_ubicacion(hacia)
        if self.desde == self.hacia:
            raise ErrorDeDatos(f"--desde y --hacia son la misma ubicación ({self.desde})")

    def aplicar(self, almacen):
        repuesto = almacen.repuesto_existente(self.codigo)
        disponible = almacen.disponible(repuesto, self.desde)
        if self.cantidad > disponible:
            raise ErrorDeEstado(
                f"no alcanza el disponible de {self.codigo} en {self.desde}: "
                f"hay {disponible}, se piden {self.cantidad}"
            )
        self._trasladar(almacen, repuesto, self.cantidad, self.desde, self.hacia)
        campos = [repuesto.codigo, repuesto.en(TALLER), repuesto.en(DEPOSITO)]
        if CAMIONETA in (self.desde, self.hacia):
            campos.append(repuesto.en(CAMIONETA))
        return Resultado([linea(*campos)])

    def datos(self):
        return {"codigo": self.codigo}

    @classmethod
    def revertir(cls, almacen, datos, id):
        cls._revertir_movimientos(almacen, id)


class Descargar(Operacion):
    """`descargar`: lleva al taller todo lo de la camioneta, un traslado por repuesto.
    Con la camioneta vacía no cambia nada y no cuenta para deshacer."""

    nombre = "descargar"

    def __init__(self):
        self.descargados = []

    def aplicar(self, almacen):
        lineas = []
        for repuesto in almacen.con_stock_en(CAMIONETA):
            cantidad = repuesto.en(CAMIONETA)
            self._trasladar(almacen, repuesto, cantidad, CAMIONETA, TALLER)
            self.descargados.append(repuesto.codigo)
            lineas.append(linea(repuesto.codigo, cantidad))
        return Resultado(lineas)

    def cuenta_para_deshacer(self):
        return bool(self.descargados)

    def datos(self):
        return {"codigos": self.descargados}

    @classmethod
    def revertir(cls, almacen, datos, id):
        cls._revertir_movimientos(almacen, id)


class Minimo(Operacion):
    nombre = "minimo"

    def __init__(self, codigo, cantidad):
        self.codigo = normalizar_codigo(codigo)
        self.minimo = leer_cantidad_o_cero(cantidad)
        self.anterior = None

    def aplicar(self, almacen):
        repuesto = almacen.repuesto_existente(self.codigo)
        self.anterior = repuesto.minimo
        repuesto.minimo = self.minimo
        almacen.guardar_repuesto(repuesto)
        return Resultado([linea(repuesto.codigo, repuesto.minimo)])

    def datos(self):
        return {"codigo": self.codigo, "anterior": self.anterior}

    @classmethod
    def revertir(cls, almacen, datos, id):
        repuesto = almacen.repuesto(datos["codigo"])
        repuesto.minimo = datos["anterior"]
        almacen.guardar_repuesto(repuesto)


# ------------------------------------------------------------ listas de precios


class Importar(Operacion):
    """`importar`: aplica una lista de precios de un proveedor.

    Cada fila se valida contra el estado de la base antes de la importación;
    de cada código vale la última fila válida (con su precio y, si el
    repuesto es nuevo, su descripción).
    """

    nombre = "importar"

    def __init__(self, archivo):
        self.archivo = archivo
        self.creados = []
        self.precios_anteriores = {}

    def aplicar(self, almacen):
        # Se importa acá para no cargarlo en los demás comandos.
        from .listas_precios import interpretar_precio, leer_lista_de_precios

        lista = leer_lista_de_precios(self.archivo)
        rechazos = []
        ganadoras = {}  # codigo -> (centavos, descripcion)
        for fila in lista.filas:
            codigo = (fila.codigo or "").strip().upper()
            if not codigo:
                rechazos.append((fila.linea, "falta el código"))
                continue
            precio = interpretar_precio(fila.precio)
            if precio is None:
                rechazos.append((fila.linea, "precio inválido"))
                continue
            if precio <= 0:
                rechazos.append((fila.linea, "precio inválido (tiene que ser mayor que cero)"))
                continue
            descripcion = (fila.descripcion or "").strip()
            if not descripcion and almacen.repuesto(codigo) is None:
                rechazos.append((fila.linea, "falta la descripción"))
                continue
            ganadoras[codigo] = (precio, descripcion)

        sin_cambios = 0
        actualizados = 0
        for codigo, (precio, descripcion) in ganadoras.items():
            repuesto = almacen.repuesto(codigo)
            if repuesto is None:
                almacen.guardar_repuesto(Repuesto(codigo, descripcion, costo=precio))
                self.creados.append(codigo)
            elif repuesto.costo != precio:
                self.precios_anteriores[codigo] = repuesto.costo
                repuesto.costo = precio
                almacen.guardar_repuesto(repuesto)
                actualizados += 1
            else:
                sin_cambios += 1

        lineas = [
            linea("nuevos", len(self.creados)),
            linea("actualizados", actualizados),
            linea("sin_cambios", sin_cambios),
            linea("rechazadas", len(rechazos)),
        ]
        lineas += [linea("rechazada", n, motivo) for n, motivo in rechazos]
        return Resultado(lineas, 1 if rechazos else 0)

    def cuenta_para_deshacer(self):
        return bool(self.creados or self.precios_anteriores)

    def datos(self):
        return {"creados": self.creados, "precios_anteriores": self.precios_anteriores}

    @classmethod
    def revertir(cls, almacen, datos, id):
        for codigo, costo in datos["precios_anteriores"].items():
            repuesto = almacen.repuesto(codigo)
            repuesto.costo = costo
            almacen.guardar_repuesto(repuesto)
        for codigo in datos["creados"]:
            almacen.borrar_repuesto(codigo)


# ----------------------------------------------------------- órdenes de trabajo


def _foto_de_reservas(orden):
    return [[r.codigo, r.reservado, r.consumido] for r in orden.reservas_ordenadas()]


def _restaurar_reservas(orden, foto):
    orden.reservas = {c: Reserva(c, reservado, consumido) for c, reservado, consumido in foto}


def _exigir_abierta(orden, accion):
    if not orden.abierta:
        raise ErrorDeEstado(f"no se puede {accion} la orden {orden.numero}: está {orden.estado}")


class AbrirOT(Operacion):
    nombre = "ot abrir"

    def __init__(self, numero, detalle):
        self.numero = leer_numero_de_orden(numero)
        self.detalle = leer_texto_opcional(detalle)

    def aplicar(self, almacen):
        if almacen.orden(self.numero) is not None:
            raise ErrorDeEstado(f"ya existe la orden {self.numero}")
        almacen.guardar_orden(OrdenDeTrabajo(self.numero, ABIERTA, self.detalle))
        return Resultado([linea("ot", self.numero, ABIERTA)])

    def datos(self):
        return {"numero": self.numero}

    @classmethod
    def revertir(cls, almacen, datos, id):
        almacen.borrar_orden(datos["numero"])


class Reservar(Operacion):
    nombre = "ot reservar"

    def __init__(self, numero, codigo, cantidad):
        self.numero = leer_numero_de_orden(numero)
        self.codigo = normalizar_codigo(codigo)
        self.cantidad = leer_cantidad(cantidad)
        self.fila_nueva = False

    def aplicar(self, almacen):
        orden = almacen.orden_existente(self.numero)
        repuesto = almacen.repuesto_existente(self.codigo)
        _exigir_abierta(orden, "reservar en")
        # Las órdenes reservan solo lo que hay en el taller.
        disponible = almacen.disponible(repuesto, UBICACION_DE_LAS_ORDENES)
        if self.cantidad > disponible:
            raise ErrorDeEstado(
                f"no alcanza el disponible de {self.codigo}: hay {disponible}, se piden {self.cantidad}"
            )
        reserva = orden.reservas.get(self.codigo)
        if reserva is None:
            reserva = orden.reservas[self.codigo] = Reserva(self.codigo)
            self.fila_nueva = True
        reserva.reservado += self.cantidad
        almacen.guardar_orden(orden)
        return Resultado([linea(self.numero, self.codigo, reserva.reservado)])

    def datos(self):
        return {"numero": self.numero, "codigo": self.codigo, "cantidad": self.cantidad,
                "fila_nueva": self.fila_nueva}

    @classmethod
    def revertir(cls, almacen, datos, id):
        orden = almacen.orden(datos["numero"])
        if datos["fila_nueva"]:
            del orden.reservas[datos["codigo"]]
        else:
            orden.reservas[datos["codigo"]].reservado -= datos["cantidad"]
        almacen.guardar_orden(orden)


class CerrarOT(Operacion):
    nombre = "ot cerrar"

    def __init__(self, numero, usados):
        self.numero = leer_numero_de_orden(numero)
        self.usados = leer_usados(usados)
        self.foto = None

    def aplicar(self, almacen):
        orden = almacen.orden_existente(self.numero)
        _exigir_abierta(orden, "cerrar")
        for codigo, usado in self.usados.items():
            reserva = orden.reservas.get(codigo)
            if reserva is None or reserva.reservado == 0:
                raise ErrorDeDatos(f"{codigo} no está reservado en la orden {self.numero}")
            if usado > reserva.reservado:
                raise ErrorDeDatos(
                    f"--usado {codigo}={usado} es mayor que lo reservado ({reserva.reservado})"
                )

        self.foto = _foto_de_reservas(orden)
        lineas = []
        for reserva in orden.reservas_ordenadas():
            consumido = self.usados.get(reserva.codigo, reserva.reservado)
            reserva.reservado = 0
            reserva.consumido = consumido
            if consumido > 0:
                repuesto = almacen.repuesto(reserva.codigo)
                self._mover_stock(almacen, repuesto, -consumido, "consumo", f"OT {self.numero}")
            lineas.append(linea(reserva.codigo, consumido))
        orden.estado = CERRADA
        almacen.guardar_orden(orden)
        return Resultado(lineas)

    def datos(self):
        return {"numero": self.numero, "reservas": self.foto}

    @classmethod
    def revertir(cls, almacen, datos, id):
        cls._revertir_movimientos(almacen, id)
        orden = almacen.orden(datos["numero"])
        orden.estado = ABIERTA
        _restaurar_reservas(orden, datos["reservas"])
        almacen.guardar_orden(orden)


class CancelarOT(Operacion):
    nombre = "ot cancelar"

    def __init__(self, numero):
        self.numero = leer_numero_de_orden(numero)
        self.foto = None

    def aplicar(self, almacen):
        orden = almacen.orden_existente(self.numero)
        _exigir_abierta(orden, "cancelar")
        self.foto = _foto_de_reservas(orden)
        for reserva in orden.reservas.values():
            reserva.reservado = 0
        orden.estado = CANCELADA
        almacen.guardar_orden(orden)
        return Resultado([linea("ot", self.numero, CANCELADA)])

    def datos(self):
        return {"numero": self.numero, "reservas": self.foto}

    @classmethod
    def revertir(cls, almacen, datos, id):
        orden = almacen.orden(datos["numero"])
        orden.estado = ABIERTA
        _restaurar_reservas(orden, datos["reservas"])
        almacen.guardar_orden(orden)


# ------------------------------------------------------- pedidos a proveedores


def _exigir_pedido_abierto(pedido, accion):
    if not pedido.abierto:
        raise ErrorDeEstado(f"no se puede {accion} el pedido {pedido.numero}: está {pedido.estado}")


class AbrirPedido(Operacion):
    nombre = "pedido abrir"

    def __init__(self, numero, proveedor):
        self.numero = leer_numero_de_pedido(numero)
        self.proveedor = leer_texto_obligatorio(proveedor, "el proveedor")

    def aplicar(self, almacen):
        if almacen.pedido(self.numero) is not None:
            raise ErrorDeEstado(f"ya existe el pedido {self.numero}")
        almacen.guardar_pedido(Pedido(self.numero, self.proveedor))
        return Resultado([linea("pedido", self.numero, ABIERTO)])

    def datos(self):
        return {"numero": self.numero}

    @classmethod
    def revertir(cls, almacen, datos, id):
        almacen.borrar_pedido(datos["numero"])


class AgregarAPedido(Operacion):
    """`pedido agregar`: suma la cantidad al renglón del repuesto y deja el último precio."""

    nombre = "pedido agregar"

    def __init__(self, numero, codigo, cantidad, precio):
        self.numero = leer_numero_de_pedido(numero)
        self.codigo = normalizar_codigo(codigo)
        self.cantidad = leer_cantidad(cantidad)
        self.precio = leer_precio(precio)
        self.anterior = None  # [pedido, precio] del renglón antes, o None si no estaba

    def aplicar(self, almacen):
        pedido = almacen.pedido_existente(self.numero)
        almacen.repuesto_existente(self.codigo)
        _exigir_pedido_abierto(pedido, "agregar a")
        renglon = pedido.renglones.get(self.codigo)
        if renglon is None:
            renglon = pedido.renglones[self.codigo] = Renglon(self.codigo, 0, self.precio)
        else:
            self.anterior = [renglon.pedido, renglon.precio]
        renglon.pedido += self.cantidad
        renglon.precio = self.precio
        almacen.guardar_pedido(pedido)
        return Resultado([linea(self.numero, self.codigo, renglon.pedido, plata(renglon.precio))])

    def datos(self):
        return {"numero": self.numero, "codigo": self.codigo, "anterior": self.anterior}

    @classmethod
    def revertir(cls, almacen, datos, id):
        pedido = almacen.pedido(datos["numero"])
        if datos["anterior"] is None:
            del pedido.renglones[datos["codigo"]]
        else:
            renglon = pedido.renglones[datos["codigo"]]
            renglon.pedido, renglon.precio = datos["anterior"]
        almacen.guardar_pedido(pedido)


class RecibirPedido(Operacion):
    """`pedido recibir`: entra al stock lo que llegó y el pedido queda recibido.

    A cada repuesto que llegó se le pone como costo el precio de su renglón (lo
    último que se pagó, según el cliente); al revertir se devuelve el anterior.
    """

    nombre = "pedido recibir"

    def __init__(self, numero, ubicacion, llego):
        self.numero = leer_numero_de_pedido(numero)
        self.ubicacion = leer_ubicacion(ubicacion)
        self.llego = leer_usados(llego, "--llego")
        self.costos_anteriores = {}

    def aplicar(self, almacen):
        pedido = almacen.pedido_existente(self.numero)
        _exigir_pedido_abierto(pedido, "recibir")
        if not pedido.renglones:
            raise ErrorDeEstado(f"el pedido {self.numero} no tiene renglones")
        for codigo, cantidad in self.llego.items():
            renglon = pedido.renglones.get(codigo)
            if renglon is None:
                raise ErrorDeDatos(f"{codigo} no está en el pedido {self.numero}")
            if cantidad > renglon.pedido:
                raise ErrorDeDatos(
                    f"--llego {codigo}={cantidad} es más de lo pedido ({renglon.pedido})")

        lineas = []
        for renglon in pedido.renglones_ordenados():
            renglon.recibido = self.llego.get(renglon.codigo, renglon.pedido)
            if renglon.recibido > 0:
                repuesto = almacen.repuesto(renglon.codigo)
                self.costos_anteriores[repuesto.codigo] = repuesto.costo
                repuesto.costo = renglon.precio
                self._mover_stock(almacen, repuesto, renglon.recibido, "entrada",
                                  f"pedido {self.numero}", self.ubicacion)
            lineas.append(linea(renglon.codigo, renglon.recibido))
        pedido.estado = RECIBIDO
        almacen.guardar_pedido(pedido)
        return Resultado(lineas)

    def datos(self):
        return {"numero": self.numero, "costos_anteriores": self.costos_anteriores}

    @classmethod
    def revertir(cls, almacen, datos, id):
        cls._revertir_movimientos(almacen, id)
        for codigo, costo in datos["costos_anteriores"].items():
            repuesto = almacen.repuesto(codigo)
            repuesto.costo = costo
            almacen.guardar_repuesto(repuesto)
        pedido = almacen.pedido(datos["numero"])
        pedido.estado = ABIERTO
        for renglon in pedido.renglones.values():
            renglon.recibido = 0
        almacen.guardar_pedido(pedido)


class CancelarPedido(Operacion):
    nombre = "pedido cancelar"

    def __init__(self, numero):
        self.numero = leer_numero_de_pedido(numero)

    def aplicar(self, almacen):
        pedido = almacen.pedido_existente(self.numero)
        _exigir_pedido_abierto(pedido, "cancelar")
        pedido.estado = CANCELADO
        almacen.guardar_pedido(pedido)
        return Resultado([linea("pedido", self.numero, CANCELADO)])

    def datos(self):
        return {"numero": self.numero}

    @classmethod
    def revertir(cls, almacen, datos, id):
        pedido = almacen.pedido(datos["numero"])
        pedido.estado = ABIERTO
        almacen.guardar_pedido(pedido)


# Por nombre, para encontrar la clase al deshacer.
OPERACIONES = {
    cls.nombre: cls
    for cls in (Agregar, Entrada, Salida, Ajuste, Mover, Descargar, Minimo, Importar,
                AbrirOT, Reservar, CerrarOT, CancelarOT,
                AbrirPedido, AgregarAPedido, RecibirPedido, CancelarPedido)
}
