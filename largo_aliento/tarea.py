"""Carga de una tarea desde tareas/<slug>/ (fase 1) o tareas/<slug>/fase-2/ (fase 2)."""

import json
from dataclasses import dataclass, field
from pathlib import Path

from .config import TAREAS

GRUPOS_FASE2 = ("nuevo", "actualizacion")
CONDICIONES = ("a", "vaga")   # a: encargo completo + lista de requisitos; vaga: encargo vago, sin lista


@dataclass
class Requisito:
    id: str
    texto: str
    pruebas: list[str]
    grupo: str = ""   # fase 2: "nuevo" o "actualizacion"


@dataclass
class Tarea:
    slug: str
    dir: Path
    encargo: str
    requisitos: list[Requisito]
    tamano: str = "S"
    fase: int = 1
    fase1: "Tarea | None" = None  # fase 2: la tarea de la fase 1 (sus pruebas ocultas miden la regresión)
    regresion_excluidas: dict = field(default_factory=dict)  # fase 2: prueba de la fase 1 -> motivo
    condicion: str = "a"  # "vaga": encargo-vago.md y ficha-cliente-vaga.json (solo fase 1)

    @property
    def ficha_archivo(self) -> str:
        """La ficha del cliente simulado de esta condición."""
        return "ficha-cliente-vaga.json" if self.condicion == "vaga" else "ficha-cliente.json"

    @property
    def repo_inicial(self) -> Path:
        if self.fase != 1:
            raise ValueError("la fase 2 no tiene repo-inicial: parte del repo final de una fase 1 (--desde)")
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


def cargar_tarea(slug: str, base: Path = TAREAS, fase: int = 1, condicion: str = "a") -> Tarea:
    if fase not in (1, 2):
        raise ValueError(f"fase inválida: {fase!r} (1 o 2)")
    if condicion not in CONDICIONES:
        raise ValueError(f"condición inválida: {condicion!r} {CONDICIONES}")
    if fase == 2 and condicion != "a":
        raise ValueError("la fase 2 solo existe en la condición a")
    d = base / slug
    if not d.is_dir():
        raise FileNotFoundError(f"no existe la tarea {slug!r} en {base}")
    if fase == 2:
        return _cargar_fase2(slug, base)
    datos = json.loads((d / "requisitos.json").read_text(encoding="utf-8"))
    reqs = [Requisito(r["id"], r["texto"], list(r["pruebas"]), r.get("grupo", ""))
            for r in datos["requisitos"]]
    ids = [r.id for r in reqs]
    if len(set(ids)) != len(ids):
        raise ValueError(f"{slug}: ids de requisitos repetidos")
    pruebas = [p for r in reqs for p in r.pruebas]
    if len(set(pruebas)) != len(pruebas):
        raise ValueError(f"{slug}: una prueba está asociada a más de un requisito")
    tamano = datos.get("tamano", "S")
    if tamano not in ("S", "M", "L"):
        raise ValueError(f"{slug}: tamano inválido {tamano!r} (se espera S, M o L)")
    encargo = "encargo-vago.md" if condicion == "vaga" else "encargo.md"
    return Tarea(slug, d, (d / encargo).read_text(encoding="utf-8"), reqs, tamano, condicion=condicion)


def _cargar_fase2(slug: str, base: Path) -> Tarea:
    """tareas/<slug>/fase-2/: encargo, requisitos (con grupo), ficha, pruebas ocultas y referencias.
    La regresión se mide con las pruebas ocultas de la fase 1, salvo las que liste
    fase-2/regresion-excluidas.json ({"excluidas": [{"prueba", "motivo"}]})."""
    fase1 = cargar_tarea(slug, base)
    d = base / slug / "fase-2"
    if not d.is_dir():
        raise FileNotFoundError(f"la tarea {slug!r} no tiene fase 2 ({d})")
    t = cargar_tarea("fase-2", base / slug)
    malos = [r.id for r in t.requisitos if r.grupo not in GRUPOS_FASE2]
    if malos:
        raise ValueError(f"{slug} fase 2: requisitos sin grupo válido {malos} (se espera {GRUPOS_FASE2})")
    excluidas = {}
    ruta = d / "regresion-excluidas.json"
    if ruta.is_file():
        for e in json.loads(ruta.read_text(encoding="utf-8"))["excluidas"]:
            if e.get("prueba") not in fase1.todas_las_pruebas() or not str(e.get("motivo", "")).strip():
                raise ValueError(f"{ruta}: exclusión inválida {e!r}")
            excluidas[e["prueba"]] = e["motivo"]
    return Tarea(slug, d, t.encargo, t.requisitos, t.tamano, fase=2, fase1=fase1,
                 regresion_excluidas=excluidas)
