"""Registro JSONL de una ejecución: una línea por evento, en orden."""

import json
from datetime import datetime, timezone
from pathlib import Path


class Registro:
    def __init__(self, ruta: Path):
        self.ruta = Path(ruta)
        self.ruta.parent.mkdir(parents=True, exist_ok=True)
        self.n = 0

    def evento(self, tipo: str, **datos) -> dict:
        self.n += 1
        linea = {"n": self.n, "hora": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
                 "tipo": tipo, **datos}
        with self.ruta.open("a", encoding="utf-8") as f:
            f.write(json.dumps(linea, ensure_ascii=False, default=str) + "\n")
        return linea


def leer_registro(ruta: Path) -> list[dict]:
    return [json.loads(l) for l in Path(ruta).read_text(encoding="utf-8").splitlines() if l.strip()]
