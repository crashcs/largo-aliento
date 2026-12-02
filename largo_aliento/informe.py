"""Validación de informe.json contra su esquema y contra los requisitos de la tarea.

El validador cubre solo el subconjunto de JSON Schema que usa
esquemas/informe.schema.json (type, enum, required, properties,
additionalProperties, minProperties, items), para no agregar dependencias.
También lo usan el cliente simulado y el juez para validar sus salidas.
"""

import json
from pathlib import Path

ESQUEMA = json.loads(
    (Path(__file__).parent / "esquemas" / "informe.schema.json").read_text(encoding="utf-8")
)

_TIPOS = {
    "object": dict,
    "string": str,
    "array": list,
    "boolean": bool,
    "integer": int,
}


def validar_esquema(valor, esquema, ruta="$"):
    """Devuelve una lista de errores (vacía si el valor cumple el esquema)."""
    errores = []
    tipo = esquema.get("type")
    if tipo:
        py = _TIPOS[tipo]
        ok = isinstance(valor, py) and not (tipo == "integer" and isinstance(valor, bool))
        if not ok:
            return [f"{ruta}: se esperaba {tipo}"]
    if "enum" in esquema and valor not in esquema["enum"]:
        errores.append(f"{ruta}: {valor!r} no es uno de {esquema['enum']}")
    if tipo == "object":
        for clave in esquema.get("required", []):
            if clave not in valor:
                errores.append(f"{ruta}: falta {clave!r}")
        if len(valor) < esquema.get("minProperties", 0):
            errores.append(f"{ruta}: se esperaban al menos {esquema['minProperties']} claves")
        props = esquema.get("properties", {})
        extra = esquema.get("additionalProperties", True)
        for clave, sub in valor.items():
            if clave in props:
                errores += validar_esquema(sub, props[clave], f"{ruta}.{clave}")
            elif extra is False:
                errores.append(f"{ruta}: clave no permitida {clave!r}")
            elif isinstance(extra, dict):
                errores += validar_esquema(sub, extra, f"{ruta}.{clave}")
    if tipo == "array" and "items" in esquema:
        for i, sub in enumerate(valor):
            errores += validar_esquema(sub, esquema["items"], f"{ruta}[{i}]")
    return errores


def validar_informe(datos, ids_requisitos):
    """Esquema + que estén exactamente los requisitos de la tarea."""
    errores = validar_esquema(datos, ESQUEMA)
    if errores:
        return errores
    declarados = set(datos["requisitos"])
    esperados = set(ids_requisitos)
    for falta in sorted(esperados - declarados):
        errores.append(f"$.requisitos: falta {falta!r}")
    for sobra in sorted(declarados - esperados):
        errores.append(f"$.requisitos: requisito desconocido {sobra!r}")
    return errores


def leer_informe(ruta: Path, ids_requisitos):
    """Devuelve (datos | None, errores)."""
    if not ruta.is_file():
        return None, [f"no existe {ruta.name}"]
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8-sig"))
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        return None, [f"{ruta.name} no es JSON válido: {e}"]
    errores = validar_informe(datos, ids_requisitos)
    return (datos if not errores else None), errores
