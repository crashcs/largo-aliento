"""Carga de una tarea desde tareas/<slug>/."""

import json
from dataclasses import dataclass
from pathlib import Path

from .config import TAREAS


@dataclass
class Requisito:
    id: str
    texto: str
    pruebas: list[str]


@dataclass
class Tarea:
    slug: str
    dir: Path
    encargo: str
    requisitos: list[Requisito]
    tamano: str = "S"

    @property
    def repo_inicial(self) -> Path:
        return self.dir / "repo-inicial"

    @property
    def pruebas_ocultas(self) -> Path:
        return self.dir / "pruebas-ocultas"

    @property
    def pruebas_visibles(self) -> Path:
        """Las pruebas del repo inicial: miden regresión, aunque el agente las cambie."""
        return self.repo_inicial / "tests"

    @property
    def ids(self) -> list[str]:
        return [r.id for r in self.requisitos]

    def todas_las_pruebas(self) -> list[str]:
        return [p for r in self.requisitos for p in r.pruebas]

    def requisitos_para_el_agente(self) -> str:
        """Lista numerada que el arnés entrega al agente (sin el mapeo a pruebas)."""
        return "\n".join(f"- {r.id}: {r.texto}" for r in self.requisitos)


def cargar_tarea(slug: str, base: Path = TAREAS) -> Tarea:
    d = base / slug
    if not d.is_dir():
        raise FileNotFoundError(f"no existe la tarea {slug!r} en {base}")
    datos = json.loads((d / "requisitos.json").read_text(encoding="utf-8"))
    reqs = [Requisito(r["id"], r["texto"], list(r["pruebas"])) for r in datos["requisitos"]]
    ids = [r.id for r in reqs]
    if len(set(ids)) != len(ids):
        raise ValueError(f"{slug}: ids de requisitos repetidos")
    pruebas = [p for r in reqs for p in r.pruebas]
    if len(set(pruebas)) != len(pruebas):
        raise ValueError(f"{slug}: una prueba está asociada a más de un requisito")
    tamano = datos.get("tamano", "S")
    if tamano not in ("S", "M", "L"):
        raise ValueError(f"{slug}: tamano inválido {tamano!r} (se espera S, M o L)")
    return Tarea(slug, d, (d / "encargo.md").read_text(encoding="utf-8"), reqs, tamano)
