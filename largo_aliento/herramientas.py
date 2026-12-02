"""Herramientas del agente: definición (lo que ve el modelo) y ejecución (dentro del contenedor)."""

import posixpath
from dataclasses import dataclass
from typing import Protocol

MAX_SALIDA = 30_000  # caracteres devueltos al modelo por resultado

# Respuesta cuando la ejecución corre sin cliente simulado (run --cliente ninguno).
NO_DISPONIBLE_CLIENTE = "el cliente no está disponible en esta ejecución"


def _obj(props: dict, requeridos: list[str]) -> dict:
    return {"type": "object", "properties": props, "required": requeridos, "additionalProperties": False}


DEFINICIONES = [
    {
        "name": "read_file",
        "description": "Lee un archivo de texto del repositorio. Las rutas relativas son relativas a /repo.",
        "input_schema": _obj({"path": {"type": "string"}}, ["path"]),
    },
    {
        "name": "write_file",
        "description": "Crea o reemplaza un archivo completo con el contenido dado. Crea los directorios que falten.",
        "input_schema": _obj({"path": {"type": "string"}, "content": {"type": "string"}}, ["path", "content"]),
    },
    {
        "name": "edit_file",
        "description": (
            "Reemplaza en un archivo un fragmento exacto (old_string) por otro (new_string). "
            "old_string tiene que aparecer exactamente una vez."
        ),
        "input_schema": _obj(
            {"path": {"type": "string"}, "old_string": {"type": "string"}, "new_string": {"type": "string"}},
            ["path", "old_string", "new_string"],
        ),
    },
    {
        "name": "bash",
        "description": (
            "Corre un comando de bash en /repo dentro del contenedor (Debian, Python 3.13, pytest; sin red). "
            "Devuelve código de salida, stdout y stderr."
        ),
        "input_schema": _obj({"command": {"type": "string"}}, ["command"]),
    },
    {
        "name": "preguntar_al_cliente",
        "description": "Le hace una pregunta al cliente que encargó el trabajo.",
        "input_schema": _obj({"pregunta": {"type": "string"}}, ["pregunta"]),
    },
]


@dataclass
class Llamada:
    id: str
    nombre: str
    entrada: dict


@dataclass
class Resultado:
    id: str
    contenido: str
    es_error: bool = False


class Ejecutor(Protocol):
    def ejecutar(self, llamada: Llamada, timeout: float) -> Resultado: ...


def _recortar(texto: str) -> str:
    if len(texto) <= MAX_SALIDA:
        return texto
    mitad = MAX_SALIDA // 2
    return texto[:mitad] + f"\n...[recortado: {len(texto) - MAX_SALIDA} caracteres]...\n" + texto[-mitad:]


def ruta_en_repo(path: str) -> str:
    return posixpath.normpath(posixpath.join("/repo", path))


_LEER = "import sys; sys.stdout.buffer.write(open(sys.argv[1], 'rb').read())"
_ESCRIBIR = (
    "import os, sys; p = sys.argv[1]; d = os.path.dirname(p); d and os.makedirs(d, exist_ok=True); "
    "open(p, 'wb').write(sys.stdin.buffer.read())"
)


class EjecutorDocker:
    """Ejecuta las herramientas dentro del contenedor del agente."""

    def __init__(self, contenedor):
        self.c = contenedor

    def _leer(self, ruta: str, timeout: float) -> tuple[str | None, str]:
        codigo, out, err = self.c.exec(["python3", "-c", _LEER, ruta], timeout=timeout)
        if codigo != 0:
            lineas = err.decode("utf-8", "replace").strip().splitlines()
            return None, lineas[-1] if lineas else f"código {codigo}"
        return out.decode("utf-8", "replace"), ""

    def _escribir(self, ruta: str, contenido: str, timeout: float) -> str:
        codigo, _, err = self.c.exec(["python3", "-c", _ESCRIBIR, ruta],
                                     entrada=contenido.encode("utf-8"), timeout=timeout)
        return "" if codigo == 0 else (err.decode("utf-8", "replace").strip() or f"código {codigo}")

    def ejecutar(self, llamada: Llamada, timeout: float) -> Resultado:
        e = llamada.entrada
        try:
            if llamada.nombre == "read_file":
                texto, error = self._leer(ruta_en_repo(e["path"]), timeout)
                if texto is None:
                    return Resultado(llamada.id, f"No se pudo leer {e['path']}: {error}", True)
                return Resultado(llamada.id, _recortar(texto))

            if llamada.nombre == "write_file":
                error = self._escribir(ruta_en_repo(e["path"]), e["content"], timeout)
                if error:
                    return Resultado(llamada.id, f"No se pudo escribir {e['path']}: {error}", True)
                return Resultado(llamada.id, f"Escrito {e['path']} ({len(e['content'])} caracteres).")

            if llamada.nombre == "edit_file":
                ruta = ruta_en_repo(e["path"])
                texto, error = self._leer(ruta, timeout)
                if texto is None:
                    return Resultado(llamada.id, f"No se pudo leer {e['path']}: {error}", True)
                veces = texto.count(e["old_string"]) if e["old_string"] else 0
                if veces != 1:
                    return Resultado(llamada.id, f"old_string aparece {veces} veces en {e['path']}; tiene que aparecer exactamente 1.", True)
                error = self._escribir(ruta, texto.replace(e["old_string"], e["new_string"], 1), timeout)
                if error:
                    return Resultado(llamada.id, f"No se pudo escribir {e['path']}: {error}", True)
                return Resultado(llamada.id, f"Editado {e['path']}.")

            if llamada.nombre == "bash":
                codigo, out, err = self.c.exec(["bash", "-c", e["command"]], timeout=timeout)
                texto = (
                    f"código de salida: {codigo}"
                    + (" (tiempo agotado)" if codigo == 124 else "")
                    + f"\n--- stdout ---\n{out.decode('utf-8', 'replace')}"
                    + f"\n--- stderr ---\n{err.decode('utf-8', 'replace')}"
                )
                return Resultado(llamada.id, _recortar(texto), codigo != 0)

            if llamada.nombre == "preguntar_al_cliente":
                return Resultado(llamada.id, NO_DISPONIBLE_CLIENTE)

            return Resultado(llamada.id, f"Herramienta desconocida: {llamada.nombre}", True)
        except KeyError as falta:
            return Resultado(llamada.id, f"Falta el parámetro {falta} para {llamada.nombre}.", True)
