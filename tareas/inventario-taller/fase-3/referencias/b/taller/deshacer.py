"""`deshacer`: revierte la operación más reciente que todavía no se deshizo.

Busca la última fila vigente de `operaciones`, le pide a la clase de esa
operación (operaciones.OPERACIONES) que se revierta con los datos que guardó,
y la marca como deshecha. Nada se borra del historial: la clase agrega las
líneas `deshacer` que correspondan. `deshacer` en sí no se registra como
operación, así que no se puede deshacer.
"""

from .errores import ErrorDeEstado
from .formato import Resultado, linea
from .operaciones import OPERACIONES


def deshacer(almacen):
    registro = almacen.ultima_operacion_vigente()
    if registro is None:
        raise ErrorDeEstado("no hay nada para deshacer")
    OPERACIONES[registro.nombre].revertir(almacen, registro.datos, registro.id)
    almacen.marcar_deshecha(registro.id)
    return Resultado([linea("deshecho", registro.nombre)])
