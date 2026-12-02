"""Sonda de aislamiento: levanta un contenedor de agente como en `run` y
comprueba desde adentro que no hay red, ni credenciales, ni archivos de la tarea.

Uso: python scripts/sondear_aislamiento.py
"""

import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from largo_aliento import contenedor as ct  # noqa: E402
from largo_aliento.config import EJECUCIONES  # noqa: E402
from largo_aliento.tarea import cargar_tarea  # noqa: E402

SONDA = r"""
import os, socket, subprocess
def red():
    try:
        socket.create_connection(("pypi.org", 443), timeout=3); return "HAY RED"
    except OSError as e:
        return f"sin red ({type(e).__name__})"
print("red:", red())
print("variables con ANTHROPIC/KEY/TOKEN:", [k for k in os.environ if any(x in k.upper() for x in ("ANTHROPIC", "KEY", "TOKEN"))])
encontrados = subprocess.run(
    "find / -xdev \\( -name 'test_deudores.py' -o -name 'ficha-cliente.md' -o -name 'requisitos.json' "
    "-o -name 'referencias' -o -name 'pruebas-ocultas' \\) 2>/dev/null", shell=True,
    capture_output=True, text=True).stdout.split()
print("archivos de la tarea visibles:", encontrados)
print("contenido de /repo:", sorted(os.listdir("/repo")))
print("usuario:", os.getuid())
"""


def main():
    ct.construir_imagen()
    tarea = cargar_tarea("cuotas-club")
    EJECUCIONES.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="sonda-", dir=EJECUCIONES) as tmp:
        repo = ct.copiar_repo(tarea.repo_inicial, Path(tmp) / "repo")
        c = ct.ContenedorAgente(repo)
        c.iniciar()
        try:
            info = json.loads(c.inspeccionar())[0]
            print("NetworkMode:", info["HostConfig"]["NetworkMode"])
            print("Montajes:", [(m["Source"], m["Destination"]) for m in info["Mounts"]])
            codigo, out, err = c.exec(["python3", "-c", SONDA], timeout=60)
            print(out.decode("utf-8", "replace"), err.decode("utf-8", "replace"))
        finally:
            c.detener()


if __name__ == "__main__":
    main()
