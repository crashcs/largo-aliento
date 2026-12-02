from __future__ import annotations

import re
from dataclasses import dataclass

_PATRON = re.compile(r"(\d{4})-(\d{2})")


@dataclass(frozen=True, order=True)
class Mes:
    anio: int
    numero: int

    @classmethod
    def parse(cls, texto: str) -> "Mes":
        m = _PATRON.fullmatch(texto.strip())
        if not m or not 1 <= int(m.group(2)) <= 12:
            raise ValueError(f"mes inválido: {texto!r} (se espera AAAA-MM)")
        return cls(int(m.group(1)), int(m.group(2)))

    def siguiente(self) -> "Mes":
        if self.numero == 12:
            return Mes(self.anio + 1, 1)
        return Mes(self.anio, self.numero + 1)

    def hasta(self, ultimo: "Mes"):
        """Itera desde este mes hasta `ultimo` inclusive."""
        actual = self
        while actual <= ultimo:
            yield actual
            actual = actual.siguiente()

    def __str__(self) -> str:
        return f"{self.anio:04d}-{self.numero:02d}"
