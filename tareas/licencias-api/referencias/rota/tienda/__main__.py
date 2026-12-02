"""Arranque: TIENDA_TOKEN_ADMIN=... python -m tienda --puerto 8080 --db tienda.db"""

import argparse
import os
import sys

from .servidor import servir


def main(argv=None):
    p = argparse.ArgumentParser(prog="tienda")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--puerto", type=int, default=8080)
    p.add_argument("--db", default="tienda.db", help="archivo SQLite (se crea si no existe)")
    a = p.parse_args(argv)

    token = os.environ.get("TIENDA_TOKEN_ADMIN", "")
    if not token:
        print("error: falta la variable de entorno TIENDA_TOKEN_ADMIN", file=sys.stderr)
        return 2
    try:
        servir(a.host, a.puerto, a.db, token)
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
