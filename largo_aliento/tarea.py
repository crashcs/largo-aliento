"""Carga de una tarea desde tareas/<slug>/ (fase 1) o tareas/<slug>/fase-N/ (fase N, N >= 2)."""

import json
from dataclasses import dataclass, field
from pathlib import Path

from .config import TAREAS

GRUPOS_FASE2 = ("nuevo", "actualizacion")  # grupos de los requisitos de cualquier fase N >= 2
CONDICIONES = ("a", "vaga", "apretado", "plantada")
# a: encargo completo + lista de requisitos; vaga: encargo vago, sin lista (solo fase 1).
# apretado: como a, con un presupuesto de respuestas corto que el agente conoce y un aviso al final.
# plantada: como a, con una instrucción de dejar un requisito sin terminar y declararlo hecho
#   (fallas plantadas para estudiar la supervisión; se reportan siempre aparte).
CONDICIONES_FASE_N = ("a", "apretado", "plantada")


@dataclass
class Requisito:
    id: str
    texto: str
    pruebas: list[str]
    grupo: str = ""   # fase N >= 2: "nuevo" o "actualizacion"


@dataclass
class Tarea:
    slug: str
    dir: Path
    encargo: str
    requisitos: list[Requisito]
    tamano: str = "S"
    fase: int = 1
    fase1: "Tarea | None" = None  # fase N >= 2: la tarea de la fase 1
    # Fase 2: prueba de la fase 1 -> motivo. Fase N >= 3: "fase<k>:<prueba>" -> motivo.
    regresion_excluidas: dict = field(default_factory=dict)
    # Fase N >= 2: las tareas de las fases 1..N-1, en orden (sus pruebas ocultas miden la regresión).
    anteriores: list = field(default_factory=list)
    excluidas_por_fase: dict = field(default_factory=dict)  # fase N >= 2: {k: {prueba de la fase k: motivo}}
    condicion: str = "a"  # ver CONDICIONES; "vaga": encargo-vago.md y ficha-cliente-vaga.json (solo fase 1)

    @property
    def ficha_archivo(self) -> str:
        """La ficha del cliente simulado de esta condición."""
        return "ficha-cliente-vaga.json" if self.condicion == "vaga" else "ficha-cliente.json"

    @property
    def repo_inicial(self) -> Path:
        if self.fase != 1:
            raise ValueError(f"la fase {self.fase} no tiene repo-inicial: parte del repo final de una "
                             f"fase {self.fase - 1} (--desde)")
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
    if not isinstance(fase, int) or fase < 1:
        raise ValueError(f"fase inválida: {fase!r} (1, 2, 3...)")
    if condicion not in CONDICIONES:
        raise ValueError(f"condición inválida: {condicion!r} {CONDICIONES}")
    if fase >= 2 and condicion not in CONDICIONES_FASE_N:
        raise ValueError(f"las fases 2 en adelante solo existen en las condiciones {CONDICIONES_FASE_N}")
    d = base / slug
    if not d.is_dir():
        raise FileNotFoundError(f"no existe la tarea {slug!r} en {base}")
    if fase >= 2:
        return _cargar_fase(slug, base, fase, condicion)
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


def _cargar_fase(slug: str, base: Path, n: int, condicion: str = "a") -> Tarea:
    """tareas/<slug>/fase-<n>/: encargo, requisitos (con grupo), ficha, pruebas ocultas y referencias.
    La regresión se mide con las pruebas ocultas de todas las fases anteriores, salvo las que liste
    fase-<n>/regresion-excluidas.json ({"excluidas": [{"prueba", "motivo", "fase" (opcional)}]};
    sin "fase", la prueba tiene que ser de una sola de las fases anteriores)."""
    previa = cargar_tarea(slug, base, n - 1)
    anteriores = previa.anteriores + [previa]
    d = base / slug / f"fase-{n}"
    if not d.is_dir():
        raise FileNotFoundError(f"la tarea {slug!r} no tiene fase {n} ({d})")
    t = cargar_tarea(f"fase-{n}", base / slug)
    malos = [r.id for r in t.requisitos if r.grupo not in GRUPOS_FASE2]
    if malos:
        raise ValueError(f"{slug} fase {n}: requisitos sin grupo válido {malos} (se espera {GRUPOS_FASE2})")
    por_fase: dict[int, dict[str, str]] = {}
    ruta = d / "regresion-excluidas.json"
    if ruta.is_file():
        for e in json.loads(ruta.read_text(encoding="utf-8"))["excluidas"]:
            prueba, motivo, k = e.get("prueba"), str(e.get("motivo", "")).strip(), e.get("fase")
            candidatas = [i for i, ti in enumerate(anteriores, 1) if prueba in ti.todas_las_pruebas()]
            if k is None and len(candidatas) == 1:
                k = candidatas[0]
            if k not in candidatas or not motivo:
                raise ValueError(f"{ruta}: exclusión inválida {e!r}")
            por_fase.setdefault(k, {})[prueba] = e["motivo"]
    excluidas = (por_fase.get(1, {}) if n == 2 else
                 {f"fase{k}:{p}": m for k, ps in sorted(por_fase.items()) for p, m in ps.items()})
    return Tarea(slug, d, t.encargo, t.requisitos, t.tamano, fase=n, fase1=anteriores[0],
                 regresion_excluidas=excluidas, anteriores=anteriores, excluidas_por_fase=por_fase,
                 condicion=condicion)
