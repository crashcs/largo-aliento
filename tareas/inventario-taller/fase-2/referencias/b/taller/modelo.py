"""Clases del dominio: repuestos, órdenes de trabajo, reservas y movimientos.

Son objetos simples en memoria; el `Almacen` (repositorio.py) los lee y los
guarda en SQLite. La plata se maneja siempre en centavos enteros.
"""

from dataclasses import dataclass, field

TALLER = "taller"
DEPOSITO = "deposito"
UBICACIONES = (TALLER, DEPOSITO)

ABIERTA = "abierta"
CERRADA = "cerrada"
CANCELADA = "cancelada"


@dataclass
class Repuesto:
    codigo: str
    descripcion: str
    stock: int = 0
    minimo: int = 0
    costo: int = 0  # centavos; último precio de una lista de proveedor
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
