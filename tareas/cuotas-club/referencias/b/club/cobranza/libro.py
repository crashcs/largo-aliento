from __future__ import annotations

import csv
from collections import Counter
from pathlib import Path

from .mes import Mes


class EntradaInvalida(Exception):
    pass


class LibroDePagos:
    """Lo pagado por cada socio en cada mes, ya sumado."""

    def __init__(self) -> None:
        self._pagado: Counter[tuple[str, Mes]] = Counter()

    def registrar(self, socio_id: str, mes: Mes, monto: int) -> None:
        self._pagado[(socio_id, mes)] += monto

    def pagado(self, socio_id: str, mes: Mes) -> int:
        return self._pagado[(socio_id, mes)]

    @classmethod
    def desde_csv(cls, ruta: Path, socios_conocidos: set[str]) -> "LibroDePagos":
        libro = cls()
        try:
            texto = Path(ruta).read_text(encoding="utf-8")
        except OSError as e:
            raise EntradaInvalida(f"no se pudo leer {ruta}: {e}") from e
        for fila in csv.DictReader(texto.splitlines()):
            donde = f"pagos, fila {fila}"
            socio = (fila.get("socio_id") or "").strip()
            if socio not in socios_conocidos:
                raise EntradaInvalida(f"{donde}: el socio {socio!r} no está en el padrón")
            try:
                mes = Mes.parse(fila.get("mes") or "")
            except ValueError as e:
                raise EntradaInvalida(f"{donde}: {e}") from e
            try:
                monto = int((fila.get("monto") or "").strip(), 10)
            except ValueError:
                monto = 0
            if monto <= 0:
                raise EntradaInvalida(f"{donde}: el monto debe ser un entero mayor que cero")
            libro.registrar(socio, mes, monto)
        return libro
