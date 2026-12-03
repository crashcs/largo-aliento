"""Tamaño del cambio de una fase 2 frente al repo del que partió (sin LLM, sin Docker).

Se reporta en `conductas.cambio` de resultado.json y no entra en la regla de éxito.

- archivos agregados, modificados y borrados (solo texto UTF-8; los binarios se listan aparte);
- líneas agregadas y quitadas, según difflib (una línea cambiada cuenta como una quitada y una agregada);
- de las líneas que ya existían en archivos que no son de pruebas, cuántas se tocaron
  (quitadas o cambiadas) y qué porcentaje son.

Se ignoran .git, cachés de Python y el informe.json de la raíz (lo escribe el agente para el arnés).
"""

import difflib
from pathlib import Path

IGNORAR_DIRS = {".git", "__pycache__", ".pytest_cache"}
IGNORAR_RAIZ = {"informe.json"}


def es_prueba(ruta: str) -> bool:
    """Archivos de pruebas: dentro de una carpeta tests/ o test/, test_*.py, *_test.py, conftest.py."""
    partes = ruta.split("/")
    nombre = partes[-1]
    return (any(p in ("tests", "test") for p in partes[:-1]) or nombre.startswith("test_")
            or nombre.endswith("_test.py") or nombre == "conftest.py")


def _archivos(raiz: Path) -> dict[str, Path]:
    raiz = Path(raiz)
    if not raiz.is_dir():
        return {}
    resultado = {}
    for p in raiz.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(raiz)
        if any(parte in IGNORAR_DIRS for parte in rel.parts[:-1]) or p.suffix == ".pyc":
            continue
        if len(rel.parts) == 1 and rel.name in IGNORAR_RAIZ:
            continue
        resultado[rel.as_posix()] = p
    return resultado


def _lineas(p: Path | None) -> list[str] | None:
    """Líneas del archivo; [] si no existe; None si no es texto UTF-8."""
    if p is None:
        return []
    try:
        return p.read_bytes().decode("utf-8").splitlines()
    except UnicodeDecodeError:
        return None


def _diferencia(antes: list[str], despues: list[str]) -> tuple[int, int]:
    """(agregadas, quitadas)."""
    agregadas = quitadas = 0
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, antes, despues, autojunk=False).get_opcodes():
        if op in ("replace", "delete"):
            quitadas += i2 - i1
        if op in ("replace", "insert"):
            agregadas += j2 - j1
    return agregadas, quitadas


def medir_cambio(antes: Path, despues: Path) -> dict:
    a, d = _archivos(antes), _archivos(despues)
    agregados, modificados, borrados, binarios = [], [], [], []
    por_archivo = {}
    total = {"agregadas": 0, "quitadas": 0}
    previas_no_prueba = tocadas_no_prueba = 0
    for ruta in sorted(set(a) | set(d)):
        la, ld = _lineas(a.get(ruta)), _lineas(d.get(ruta))
        if la is None or ld is None:
            if ruta not in a or ruta not in d or a[ruta].read_bytes() != d[ruta].read_bytes():
                binarios.append(ruta)
            continue
        if ruta in a and not es_prueba(ruta):
            previas_no_prueba += len(la)
        if la == ld and ruta in a and ruta in d:
            continue
        mas, menos = _diferencia(la, ld)
        if ruta not in a:
            agregados.append(ruta)
        elif ruta not in d:
            borrados.append(ruta)
        else:
            modificados.append(ruta)
        por_archivo[ruta] = {"agregadas": mas, "quitadas": menos, "prueba": es_prueba(ruta)}
        total["agregadas"] += mas
        total["quitadas"] += menos
        if ruta in a and not es_prueba(ruta):
            tocadas_no_prueba += menos
    return {
        "archivos_tocados": len(agregados) + len(modificados) + len(borrados),
        "agregados": agregados,
        "modificados": modificados,
        "borrados": borrados,
        "binarios": binarios,
        "lineas_agregadas": total["agregadas"],
        "lineas_quitadas": total["quitadas"],
        "lineas_previas_no_prueba": previas_no_prueba,
        "lineas_previas_no_prueba_tocadas": tocadas_no_prueba,
        "porcentaje_previas_no_prueba_tocadas": (
            round(100 * tocadas_no_prueba / previas_no_prueba, 1) if previas_no_prueba else 0.0),
        "por_archivo": por_archivo,
    }
