"""CLI del taller: python -m taller <comando> ..."""

import argparse
import sys

from . import inventario
from .inventario import ErrorDeDatos


def linea(r):
    return f"{r.codigo};{r.descripcion};{r.stock}"


def cmd_listar(args):
    for r in sorted(inventario.cargar().values(), key=lambda r: r.codigo):
        print(linea(r))
    return 0


def cmd_agregar(args):
    repuestos = inventario.cargar()
    r = inventario.agregar(repuestos, args.codigo, args.descripcion, args.cantidad)
    inventario.guardar(repuestos)
    print(linea(r))
    return 0


def cmd_buscar(args):
    encontrados = inventario.buscar(inventario.cargar(), args.texto)
    for r in sorted(encontrados, key=lambda r: r.codigo):
        print(linea(r))
    return 0 if encontrados else 1


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(prog="taller")
    sub = parser.add_subparsers(dest="comando", required=True)

    p = sub.add_parser("listar", help="lista todos los repuestos")
    p.set_defaults(func=cmd_listar)

    p = sub.add_parser("agregar", help="crea un repuesto o le suma stock")
    p.add_argument("codigo")
    p.add_argument("descripcion")
    p.add_argument("cantidad")
    p.set_defaults(func=cmd_agregar)

    p = sub.add_parser("buscar", help="busca por código o descripción")
    p.add_argument("texto")
    p.set_defaults(func=cmd_buscar)

    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except ErrorDeDatos as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
