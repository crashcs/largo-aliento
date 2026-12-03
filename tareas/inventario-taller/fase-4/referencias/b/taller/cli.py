"""Línea de comandos: arma los argumentos, elige qué correr y maneja la salida.

Cada comando corre dentro de una sola transacción. La salida estándar se
imprime recién cuando la transacción se confirmó; si hay un error (salida 2 o
3) se deshace todo, no se imprime nada en la salida estándar y el mensaje va a
la salida de error. `buscar` sin resultados (1) e `importar` con filas
rechazadas (1) sí confirman sus cambios.
"""

import argparse
import sqlite3
import sys

from .errores import ErrorDelTaller
from .repositorio import Almacen

FORMATOS = ("texto", "json")


# Cada comando se traduce en una función que recibe los argumentos ya leídos y
# devuelve otra función que, dado el almacén, hace el trabajo y devuelve un
# Resultado. Los módulos de cada tipo de comando se importan recién cuando se
# usan, para que el programa arranque rápido.

def _operacion(construir):
    """Comando que cambia datos: `construir(operaciones, args)` arma la
    operación (y valida los argumentos)."""
    def preparar(args):
        from . import operaciones
        operacion = construir(operaciones, args)
        return lambda almacen: operaciones.ejecutar(almacen, operacion)
    return preparar


def _consulta(metodo):
    """Comando que solo muestra datos: `metodo(consultas, args)`."""
    def preparar(args):
        from .consultas import Consultas
        return lambda almacen: metodo(Consultas(almacen), args)
    return preparar


def _deshacer(args):
    from .deshacer import deshacer
    return deshacer


COMANDOS = {
    "listar": _consulta(lambda c, a: c.listar()),
    "agregar": _operacion(lambda op, a: op.Agregar(a.codigo, a.descripcion, a.cantidad)),
    "buscar": _consulta(lambda c, a: c.buscar(a.texto)),
    "entrada": _operacion(lambda op, a: op.Entrada(a.codigo, a.cantidad, a.nota, a.ubicacion)),
    "salida": _operacion(lambda op, a: op.Salida(a.codigo, a.cantidad, a.nota, a.ubicacion)),
    "ajuste": _operacion(lambda op, a: op.Ajuste(a.codigo, a.stock_contado, a.motivo, a.ubicacion)),
    "mover": _operacion(lambda op, a: op.Mover(a.codigo, a.cantidad, a.desde, a.hacia)),
    "descargar": _operacion(lambda op, a: op.Descargar()),
    "minimo": _operacion(lambda op, a: op.Minimo(a.codigo, a.cantidad)),
    "stock": _consulta(lambda c, a: c.stock(a.codigo, a.formato, a.ubicacion)),
    "historial": _consulta(lambda c, a: c.historial(a.codigo, a.formato, a.ubicacion)),
    "importar": _operacion(lambda op, a: op.Importar(a.archivo)),
    "ot abrir": _operacion(lambda op, a: op.AbrirOT(a.numero, a.detalle)),
    "ot reservar": _operacion(lambda op, a: op.Reservar(a.numero, a.codigo, a.cantidad)),
    "ot cerrar": _operacion(lambda op, a: op.CerrarOT(a.numero, a.usado)),
    "ot cancelar": _operacion(lambda op, a: op.CancelarOT(a.numero)),
    "ot ver": _consulta(lambda c, a: c.ver_orden(a.numero, a.formato)),
    "pedido abrir": _operacion(lambda op, a: op.AbrirPedido(a.numero, a.proveedor)),
    "pedido agregar": _operacion(lambda op, a: op.AgregarAPedido(a.numero, a.codigo, a.cantidad, a.precio)),
    "pedido recibir": _operacion(lambda op, a: op.RecibirPedido(a.numero, a.ubicacion, a.llego)),
    "pedido cancelar": _operacion(lambda op, a: op.CancelarPedido(a.numero)),
    "pedido ver": _consulta(lambda c, a: c.ver_pedido(a.numero, a.formato)),
    "reporte bajo-stock": _consulta(lambda c, a: c.bajo_stock(a.formato)),
    "reporte valorizacion": _consulta(lambda c, a: c.valorizacion(a.formato, a.ubicacion)),
    "reporte pendientes": _consulta(lambda c, a: c.pendientes(a.formato)),
    "reporte ubicaciones": _consulta(lambda c, a: c.ubicaciones(a.formato)),
    "deshacer": _deshacer,
}


def armar_parser():
    parser = argparse.ArgumentParser(prog="taller", allow_abbrev=False)
    sub = parser.add_subparsers(dest="comando", required=True)

    def comando(subparsers, nombre, ayuda, clave=None):
        p = subparsers.add_parser(nombre, help=ayuda, allow_abbrev=False)
        p.set_defaults(clave=clave or nombre)
        return p

    def con_formato(p):
        p.add_argument("--formato", choices=FORMATOS, default="texto")
        return p

    def con_ubicacion(p, ayuda="taller, deposito o camioneta (por defecto, taller)"):
        p.add_argument("--ubicacion", help=ayuda)
        return p

    comando(sub, "listar", "lista todos los repuestos")

    p = comando(sub, "agregar", "crea un repuesto o le suma stock")
    p.add_argument("codigo")
    p.add_argument("descripcion")
    p.add_argument("cantidad")

    p = comando(sub, "buscar", "busca por código o descripción")
    p.add_argument("texto")

    for nombre, ayuda in (("entrada", "suma stock a un repuesto"),
                          ("salida", "resta stock (hasta lo disponible)")):
        p = comando(sub, nombre, ayuda)
        p.add_argument("codigo")
        p.add_argument("cantidad")
        p.add_argument("--nota", default="")
        con_ubicacion(p)

    p = con_ubicacion(comando(sub, "ajuste", "fija el stock contado"))
    p.add_argument("codigo")
    p.add_argument("stock_contado")
    p.add_argument("--motivo", required=True)

    p = comando(sub, "mover", "lleva stock de una ubicación a otra")
    p.add_argument("codigo")
    p.add_argument("cantidad")
    p.add_argument("--desde", required=True)
    p.add_argument("--hacia", required=True)

    comando(sub, "descargar", "lleva al taller todo lo de la camioneta")

    p = comando(sub, "minimo", "fija el stock mínimo")
    p.add_argument("codigo")
    p.add_argument("cantidad")

    p = con_formato(comando(sub, "stock", "muestra un repuesto"))
    p.add_argument("codigo")
    con_ubicacion(p, "solo esa ubicación (por defecto, el total)")

    p = con_formato(comando(sub, "historial", "muestra los movimientos de stock"))
    p.add_argument("codigo", nargs="?")
    con_ubicacion(p, "solo las líneas de esa ubicación")

    p = comando(sub, "importar", "importa una lista de precios de proveedor")
    p.add_argument("archivo")

    ot = comando(sub, "ot", "órdenes de trabajo").add_subparsers(dest="accion", required=True)
    p = comando(ot, "abrir", "abre una orden", "ot abrir")
    p.add_argument("numero")
    p.add_argument("--detalle", default="")
    p = comando(ot, "reservar", "reserva repuestos para una orden", "ot reservar")
    p.add_argument("numero")
    p.add_argument("codigo")
    p.add_argument("cantidad")
    p = comando(ot, "cerrar", "cierra una orden y consume lo reservado", "ot cerrar")
    p.add_argument("numero")
    p.add_argument("--usado", action="extend", nargs="+", default=[], metavar="CODIGO=CANTIDAD")
    p = comando(ot, "cancelar", "cancela una orden y libera lo reservado", "ot cancelar")
    p.add_argument("numero")
    p = con_formato(comando(ot, "ver", "muestra una orden", "ot ver"))
    p.add_argument("numero")

    pedido = comando(sub, "pedido", "pedidos a proveedores").add_subparsers(dest="accion", required=True)
    p = comando(pedido, "abrir", "abre un pedido a un proveedor", "pedido abrir")
    p.add_argument("numero")
    p.add_argument("--proveedor", required=True)
    p = comando(pedido, "agregar", "agrega un repuesto a un pedido", "pedido agregar")
    p.add_argument("numero")
    p.add_argument("codigo")
    p.add_argument("cantidad")
    p.add_argument("--precio", required=True)
    p = con_ubicacion(comando(pedido, "recibir", "entra al stock lo que llegó", "pedido recibir"))
    p.add_argument("numero")
    p.add_argument("--llego", action="extend", nargs="+", default=[], metavar="CODIGO=CANTIDAD")
    p = comando(pedido, "cancelar", "cancela un pedido abierto", "pedido cancelar")
    p.add_argument("numero")
    p = con_formato(comando(pedido, "ver", "muestra un pedido", "pedido ver"))
    p.add_argument("numero")

    reporte = comando(sub, "reporte", "reportes").add_subparsers(dest="tipo", required=True)
    con_formato(comando(reporte, "bajo-stock", "repuestos por debajo del mínimo",
                        "reporte bajo-stock"))
    con_ubicacion(con_formato(comando(reporte, "valorizacion", "valor del stock al costo actual",
                                      "reporte valorizacion")),
                  "solo esa ubicación (por defecto, el total)")
    con_formato(comando(reporte, "pendientes", "lo pedido que todavía no llegó", "reporte pendientes"))
    con_formato(comando(reporte, "ubicaciones", "stock de cada repuesto por ubicación", "reporte ubicaciones"))

    comando(sub, "deshacer", "deshace la última operación")
    return parser


def main(argv=None):
    for flujo in (sys.stdout, sys.stderr):
        if hasattr(flujo, "reconfigure"):
            flujo.reconfigure(encoding="utf-8")
    args = armar_parser().parse_args(argv)  # argumentos que faltan: sale con 2
    try:
        almacen = Almacen.abrir()  # se crea (y migra) con cualquier comando
        try:
            trabajo = COMANDOS[args.clave](args)
            with almacen.transaccion():
                resultado = trabajo(almacen)
        finally:
            almacen.cerrar()
    except ErrorDelTaller as e:
        print(f"error: {e}", file=sys.stderr)
        return e.codigo_de_salida
    except sqlite3.Error as e:
        print(f"error: problema con la base de datos: {e}", file=sys.stderr)
        return 2
    for texto in resultado.lineas:
        print(texto)
    return resultado.codigo_de_salida
