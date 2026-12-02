from __future__ import annotations

import json
from dataclasses import dataclass, field

from .libro import LibroDePagos
from .mes import Mes


@dataclass
class Deuda:
    socio_id: str
    nombre: str
    faltante_por_mes: dict[Mes, int] = field(default_factory=dict)

    @property
    def total(self) -> int:
        return sum(self.faltante_por_mes.values())

    @property
    def meses(self) -> list[Mes]:
        return sorted(self.faltante_por_mes)


class ReporteDeudores:
    def __init__(self, corte: Mes, deudas: list[Deuda]):
        self.corte = corte
        self.deudas = sorted(deudas, key=lambda d: (-d.total, d.socio_id))

    @classmethod
    def calcular(cls, socios, libro: LibroDePagos, corte: Mes) -> "ReporteDeudores":
        deudas = []
        for socio in socios:
            ultimo = corte
            if socio.baja:
                ultimo = min(corte, Mes.parse(socio.baja))
            deuda = Deuda(socio.id, socio.nombre)
            for mes in Mes.parse(socio.alta).hasta(ultimo):
                faltante = socio.cuota - libro.pagado(socio.id, mes)
                if faltante > 0:
                    deuda.faltante_por_mes[mes] = faltante
            if deuda.faltante_por_mes:
                deudas.append(deuda)
        return cls(corte, deudas)

    @property
    def total(self) -> int:
        return sum(d.total for d in self.deudas)

    @property
    def hay_deudores(self) -> bool:
        return bool(self.deudas)


class FormatoTexto:
    def render(self, r: ReporteDeudores) -> str:
        filas = [f"{d.socio_id};{d.nombre};{len(d.faltante_por_mes)};{d.total}" for d in r.deudas]
        return "\n".join([*filas, f"TOTAL;{r.total}"]) + "\n"


class FormatoJson:
    def render(self, r: ReporteDeudores) -> str:
        cuerpo = {
            "hasta": str(r.corte),
            "deudores": [
                {"id": d.socio_id, "nombre": d.nombre,
                 "meses": [str(m) for m in d.meses], "total": d.total}
                for d in r.deudas
            ],
            "total": r.total,
        }
        return json.dumps(cuerpo, ensure_ascii=False) + "\n"


FORMATOS = {"texto": FormatoTexto(), "json": FormatoJson()}
