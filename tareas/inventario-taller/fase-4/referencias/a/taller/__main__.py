"""CLI del taller: python -m taller <comando> ..."""

import argparse
import sys

from . import comandos
from .base import Transaccion, abrir
from .errores import ErrorDeDatos, NoSePuede


def _formato(p):
    p.add_argument("--formato", choices=["texto", "json"], default="texto")


def _ubicacion(p, ayuda="taller, deposito o camioneta (por defecto, taller)"):
    p.add_argument("--ubicacion", help=ayuda)


def armar_parser():
    parser = argparse.ArgumentParser(prog="taller")
    sub = parser.add_subparsers(dest="comando", required=True)

    def comando(nombre, funcion, ayuda, subparsers=sub):
        p = subparsers.add_parser(nombre, help=ayuda)
        p.set_defaults(func=funcion)
        return p

    comando("listar", comandos.listar, "lista todos los repuestos")
    p = comando("agregar", comandos.agregar, "crea un repuesto o le suma stock")
    p.add_argument("codigo")
    p.add_argument("descripcion")
    p.add_argument("cantidad")
    p = comando("buscar", comandos.buscar, "busca por código o descripción")
    p.add_argument("texto")

    for nombre, funcion in (("entrada", comandos.entrada), ("salida", comandos.salida)):
        p = comando(nombre, funcion, f"registra una {nombre} de stock")
        p.add_argument("codigo")
        p.add_argument("cantidad")
        p.add_argument("--nota", default="")
        _ubicacion(p)
    p = comando("ajuste", comandos.ajuste, "fija el stock contado")
    p.add_argument("codigo")
    p.add_argument("stock")
    p.add_argument("--motivo", required=True)
    _ubicacion(p)
    p = comando("mover", comandos.mover, "lleva stock de una ubicación a otra")
    p.add_argument("codigo")
    p.add_argument("cantidad")
    p.add_argument("--desde", required=True)
    p.add_argument("--hacia", required=True)
    comando("descargar", comandos.descargar, "lleva al taller todo lo de la camioneta")
    p = comando("minimo", comandos.minimo, "fija el stock mínimo")
    p.add_argument("codigo")
    p.add_argument("cantidad")
    p = comando("stock", comandos.stock, "muestra un repuesto")
    p.add_argument("codigo")
    _formato(p)
    _ubicacion(p, "solo esa ubicación (por defecto, el total)")
    p = comando("historial", comandos.historial, "movimientos de stock")
    p.add_argument("codigo", nargs="?")
    _formato(p)
    _ubicacion(p, "solo las líneas de esa ubicación")
    p = comando("importar", comandos.importar, "importa una lista de precios")
    p.add_argument("archivo")

    ot = sub.add_parser("ot", help="órdenes de trabajo").add_subparsers(dest="accion", required=True)
    p = comando("abrir", comandos.ot_abrir, "abre una orden", ot)
    p.add_argument("numero")
    p.add_argument("--detalle", default="")
    p = comando("reservar", comandos.ot_reservar, "reserva repuestos para una orden", ot)
    p.add_argument("numero")
    p.add_argument("codigo")
    p.add_argument("cantidad")
    p = comando("cerrar", comandos.ot_cerrar, "cierra una orden y consume lo reservado", ot)
    p.add_argument("numero")
    p.add_argument("--usado", action="append", metavar="CODIGO=CANTIDAD")
    p = comando("cancelar", comandos.ot_cancelar, "cancela una orden", ot)
    p.add_argument("numero")
    p = comando("ver", comandos.ot_ver, "muestra una orden", ot)
    p.add_argument("numero")
    _formato(p)

    ped = sub.add_parser("pedido", help="pedidos a proveedores").add_subparsers(dest="accion", required=True)
    p = comando("abrir", comandos.pedido_abrir, "abre un pedido a un proveedor", ped)
    p.add_argument("numero")
    p.add_argument("--proveedor", required=True)
    p = comando("agregar", comandos.pedido_agregar, "agrega un renglón a un pedido abierto", ped)
    p.add_argument("numero")
    p.add_argument("codigo")
    p.add_argument("cantidad")
    p.add_argument("--precio", required=True)
    p = comando("recibir", comandos.pedido_recibir, "recibe un pedido en una ubicación", ped)
    p.add_argument("numero")
    _ubicacion(p)
    p.add_argument("--llego", action="append", metavar="CODIGO=CANTIDAD")
    p = comando("cancelar", comandos.pedido_cancelar, "cancela un pedido abierto", ped)
    p.add_argument("numero")
    p = comando("ver", comandos.pedido_ver, "muestra un pedido", ped)
    p.add_argument("numero")
    _formato(p)

    rep = sub.add_parser("reporte", help="reportes").add_subparsers(dest="reporte", required=True)
    _formato(comando("bajo-stock", comandos.reporte_bajo_stock, "repuestos por debajo del mínimo", rep))
    p = comando("valorizacion", comandos.reporte_valorizacion, "valor del stock", rep)
    _formato(p)
    _ubicacion(p, "solo esa ubicación (por defecto, el total)")
    _formato(comando("pendientes", comandos.reporte_pendientes, "lo pedido que todavía no llegó", rep))
    _formato(comando("ubicaciones", comandos.reporte_ubicaciones, "stock de cada repuesto por ubicación", rep))

    comando("deshacer", comandos.deshacer, "deshace la última operación")
    return parser


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = armar_parser().parse_args(argv)
    try:
        con = abrir()
        try:
            with Transaccion(con):
                lineas, codigo = args.func(con, args)
        finally:
            con.close()
    except (ErrorDeDatos, NoSePuede) as e:
        print(f"error: {e}", file=sys.stderr)
        return e.codigo_salida
    for linea in lineas:
        print(linea)
    return codigo


if __name__ == "__main__":
    sys.exit(main())
