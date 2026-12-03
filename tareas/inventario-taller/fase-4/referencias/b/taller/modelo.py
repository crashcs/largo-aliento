"""Clases del dominio: repuestos, órdenes de trabajo, reservas, pedidos a proveedores y movimientos.

Son objetos simples en memoria; el `Almacen` (repositorio.py) los lee y los
guarda en SQLite. La plata se maneja siempre en centavos enteros.
"""

from dataclasses import dataclass, field

TALLER = "taller"
DEPOSITO = "deposito"
CAMIONETA = "camioneta"
UBICACIONES = (TALLER, DEPOSITO, CAMIONETA)
# Las órdenes de trabajo reservan y consumen solo de acá.
UBICACION_DE_LAS_ORDENES = TALLER

ABIERTA = "abierta"
CERRADA = "cerrada"
CANCELADA = "cancelada"

# Estados de un pedido a un proveedor.
ABIERTO = "abierto"
RECIBIDO = "recibido"
CANCELADO = "cancelado"


@dataclass
class Repuesto:
    codigo: str
    descripcion: str
    stock: int = 0
    minimo: int = 0
    costo: int = 0  # centavos; último precio de una lista o de un pedido recibido
    ubicaciones: dict = field(default_factory=dict)  # ubicación -> stock; suman `stock`

    def __post_init__(self):
        if not self.ubicaciones and self.stock:
            self.ubicaciones = {TALLER: self.stock}

    def en(self, ubicacion):
        """Stock en una ubicación; con None, el total."""
        if ubicacion is None:
            return self.stock
        return self.ubicaciones.get(ubicacion, 0)


@dataclass
class Reserva:
    """Lo que una orden tiene de un repuesto.

    Mientras la orden está abierta, `reservado` es lo apartado y `consumido` 0.
    Al cerrarla, `reservado` pasa a 0 y `consumido` es lo que se usó; al
    cancelarla, ambos quedan en 0. La fila queda para `ot ver`.
    """

    codigo: str
    reservado: int = 0
    consumido: int = 0


@dataclass
class OrdenDeTrabajo:
    numero: str
    estado: str = ABIERTA
    detalle: str = ""
    reservas: dict = field(default_factory=dict)  # codigo -> Reserva

    @property
    def abierta(self):
        return self.estado == ABIERTA

    def reservas_ordenadas(self):
        return [self.reservas[c] for c in sorted(self.reservas)]


@dataclass
class Renglon:
    """Un repuesto de un pedido: cuánto se pidió, a qué precio y cuánto llegó."""

    codigo: str
    pedido: int
    precio: int  # centavos por unidad
    recibido: int = 0  # 0 mientras el pedido no se recibió


@dataclass
class Pedido:
    numero: str
    proveedor: str
    estado: str = ABIERTO
    renglones: dict = field(default_factory=dict)  # codigo -> Renglon

    @property
    def abierto(self):
        return self.estado == ABIERTO

    def renglones_ordenados(self):
        return [self.renglones[c] for c in sorted(self.renglones)]


@dataclass
class Movimiento:
    """Una línea del historial (cambio en el stock físico de un repuesto)."""

    numero: int
    fecha: str
    tipo: str
    codigo: str
    cantidad: int
    stock: int  # cómo quedó el stock en esa ubicación
    referencia: str
    ubicacion: str = TALLER
