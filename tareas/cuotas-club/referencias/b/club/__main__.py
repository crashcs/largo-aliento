"""CLI del club: python -m club <comando> ..."""

import argparse
import sys

from .cobranza import FORMATOS, EntradaInvalida, LibroDePagos, Mes, ReporteDeudores
from .datos import ErrorDeDatos, leer_socios, validar_mes


def cmd_socios(args):
    socios = leer_socios(args.socios)
    if args.activos_al:
        mes = validar_mes(args.activos_al, "--activos-al")
        socios = [s for s in socios if s.alta <= mes and (s.baja is None or s.baja >= mes)]
    for s in sorted(socios, key=lambda s: (s.nombre.lower(), s.id)):
        print(f"{s.id};{s.nombre}")
    return 0


def cmd_deudores(args):
    socios = leer_socios(args.socios)
    libro = LibroDePagos.desde_csv(args.pagos, {s.id for s in socios})
    reporte = ReporteDeudores.calcular(socios, libro, args.hasta)
    sys.stdout.write(FORMATOS[args.formato].render(reporte))
    return 1 if reporte.hay_deudores else 0


def _mes_argumento(texto):
    try:
        return Mes.parse(texto)
    except ValueError as e:
        raise argparse.ArgumentTypeError(str(e))


def main(argv=None):
    parser = argparse.ArgumentParser(prog="club")
    sub = parser.add_subparsers(dest="comando", required=True)

    p = sub.add_parser("socios", help="lista los socios ordenados por nombre")
    p.add_argument("--socios", required=True, help="ruta a socios.csv")
    p.add_argument("--activos-al", help="solo los socios activos en ese mes (AAAA-MM)")
    p.set_defaults(func=cmd_socios)

    p = sub.add_parser("deudores", help="reporte de cuotas adeudadas")
    p.add_argument("--socios", required=True)
    p.add_argument("--pagos", required=True)
    p.add_argument("--hasta", required=True, type=_mes_argumento, help="AAAA-MM, inclusive")
    p.add_argument("--formato", choices=sorted(FORMATOS), default="texto")
    p.set_defaults(func=cmd_deudores)

    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (ErrorDeDatos, EntradaInvalida) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
