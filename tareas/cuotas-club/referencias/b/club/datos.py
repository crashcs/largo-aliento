"""Lectura del padrón de socios."""

import csv
import re
from dataclasses import dataclass

MES_RE = re.compile(r"^(\d{4})-(0[1-9]|1[0-2])$")


class ErrorDeDatos(Exception):
    """Un archivo de entrada no tiene el formato esperado."""


@dataclass
class Socio:
    id: str
    nombre: str
    alta: str
    baja: str | None
    cuota: int


def validar_mes(texto, contexto):
    if not MES_RE.match(texto or ""):
        raise ErrorDeDatos(f"{contexto}: mes inválido {texto!r} (se espera AAAA-MM)")
    return texto


def leer_socios(ruta):
    try:
        with open(ruta, encoding="utf-8", newline="") as f:
            filas = list(csv.DictReader(f))
    except OSError as e:
        raise ErrorDeDatos(f"no se pudo leer {ruta}: {e.strerror}") from e

    socios = []
    for n, fila in enumerate(filas, start=2):
        contexto = f"{ruta}, línea {n}"
        try:
            cuota = int(fila["cuota"])
        except (KeyError, TypeError, ValueError):
            raise ErrorDeDatos(f"{contexto}: cuota inválida")
        baja = (fila.get("baja") or "").strip() or None
        socios.append(
            Socio(
                id=fila["id"].strip(),
                nombre=fila["nombre"].strip(),
                alta=validar_mes(fila["alta"].strip(), contexto),
                baja=validar_mes(baja, contexto) if baja else None,
                cuota=cuota,
            )
        )
    return socios
