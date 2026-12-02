"""Todo lo que habla con Docker: imagen, contenedor del agente y contenedor de puntuación.

Reglas de aislamiento (spec, "Seguridad del arnés"):
- El contenedor del agente corre con --network none y tiene UN solo montaje:
  una copia nueva de repo-inicial/ en /repo. La carpeta de la tarea nunca se
  monta, así que pruebas-ocultas/, ficha-cliente.md y referencias/ no existen
  para el agente.
- Ningún contenedor recibe variables de entorno del host (docker run no las
  hereda) ni credenciales.
- La puntuación corre después, en otro contenedor, sobre una copia del repo final.
"""

import shutil
import subprocess
import uuid
from pathlib import Path

from .config import DOCKERFILE_DIR, IMAGEN

IGNORAR_AL_COPIAR = shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache", "*.pyc")


def docker(*args, entrada: bytes | None = None, timeout: float | None = None):
    return subprocess.run(
        ["docker", *args], input=entrada, capture_output=True, timeout=timeout
    )


def construir_imagen(forzar: bool = False) -> None:
    if not forzar and docker("image", "inspect", IMAGEN).returncode == 0:
        return
    r = docker("build", "-t", IMAGEN, str(DOCKERFILE_DIR), timeout=900)
    if r.returncode != 0:
        raise RuntimeError("docker build falló:\n" + r.stderr.decode("utf-8", "replace"))


def copiar_repo(origen: Path, destino: Path) -> Path:
    if destino.exists():
        raise FileExistsError(destino)
    shutil.copytree(origen, destino, ignore=IGNORAR_AL_COPIAR)
    return destino


class ContenedorAgente:
    """Contenedor de una ejecución. Las herramientas del agente corren aquí vía docker exec."""

    def __init__(self, repo_host: Path, nombre: str | None = None):
        self.repo_host = Path(repo_host).resolve()
        self.nombre = nombre or f"la-agente-{uuid.uuid4().hex[:10]}"

    def argumentos_run(self) -> list[str]:
        return [
            "run", "-d", "--name", self.nombre,
            "--network", "none",
            "--cap-drop", "ALL",
            "--security-opt", "no-new-privileges",
            "--pids-limit", "512",
            "--memory", "2g",
            "--user", "1000:1000",
            "-v", f"{self.repo_host}:/repo",
            "-w", "/repo",
            IMAGEN, "sleep", "infinity",
        ]

    def iniciar(self) -> None:
        r = docker(*self.argumentos_run(), timeout=120)
        if r.returncode != 0:
            raise RuntimeError("no se pudo iniciar el contenedor:\n" + r.stderr.decode("utf-8", "replace"))

    def exec(self, comando: list[str], entrada: bytes | None = None, timeout: float = 60):
        """Corre un comando en /repo. Devuelve (código, stdout, stderr) en bytes.
        Código 124 = se cortó por tiempo."""
        args = ["exec"]
        if entrada is not None:
            args.append("-i")
        segundos = max(1, int(timeout))
        args += ["-w", "/repo", self.nombre, "timeout", "-k", "5", str(segundos), *comando]
        try:
            r = docker(*args, entrada=entrada, timeout=segundos + 30)
        except subprocess.TimeoutExpired:
            return 124, b"", b"tiempo agotado (el arnes corto el comando)"
        return r.returncode, r.stdout, r.stderr

    def inspeccionar(self) -> str:
        return docker("inspect", self.nombre).stdout.decode("utf-8", "replace")

    def detener(self) -> None:
        docker("rm", "-f", self.nombre, timeout=60)


# Orden deliberado: primero las pruebas propias del agente (código no confiable
# que podría escribir en /salida), después lo que se puntúa, que sobrescribe sus
# archivos. Cada paso tiene su propio tope de tiempo, para que un repo que se
# cuelga no deje la puntuación sin resultado.
SCRIPT_PUNTUACION = r"""
cd /tmp
if [ -d /repo/tests ]; then
  timeout -k 5 150 python -m pytest -p no:cacheprovider -q --rootdir=/repo /repo/tests --junitxml=/salida/propias.xml > /salida/propias.txt 2>&1
fi
rm -f /salida/compila.codigo /salida/ocultas.xml /salida/visibles.xml
timeout -k 5 60 python - <<'EOF' > /salida/compila.txt 2>&1
import pathlib, sys
errores = 0
for p in sorted(pathlib.Path("/repo").rglob("*.py")):
    try:
        compile(p.read_bytes(), str(p), "exec")
    except (SyntaxError, ValueError) as e:
        errores += 1
        print(f"{p}: {e}")
pathlib.Path("/salida/compila.codigo").write_text(str(1 if errores else 0))
EOF
timeout -k 5 300 python -m pytest -p no:cacheprovider -q --rootdir=/pruebas /pruebas --junitxml=/salida/ocultas.xml > /salida/ocultas.txt 2>&1
timeout -k 5 150 python -m pytest -p no:cacheprovider -q --rootdir=/visibles /visibles --junitxml=/salida/visibles.xml > /salida/visibles.txt 2>&1
exit 0
"""


def correr_pruebas(repo: Path, ocultas: Path, visibles: Path, trabajo: Path) -> dict:
    """Copia el repo y las pruebas a `trabajo/` y las corre en un contenedor nuevo sin red.
    Devuelve los textos crudos (JUnit XML y salidas)."""
    trabajo.mkdir(parents=True, exist_ok=True)
    repo_c = copiar_repo(repo, trabajo / "repo")
    ocultas_c = copiar_repo(ocultas, trabajo / "pruebas-ocultas")
    visibles_c = copiar_repo(visibles, trabajo / "pruebas-visibles")
    salida = trabajo / "salida"
    salida.mkdir()

    nombre = f"la-puntuar-{uuid.uuid4().hex[:10]}"
    r = docker(
        "run", "--rm", "--name", nombre,
        "--network", "none", "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
        "--user", "1000:1000",
        "-e", "REPO_DIR=/repo",
        "-v", f"{repo_c.resolve()}:/repo",
        "-v", f"{ocultas_c.resolve()}:/pruebas:ro",
        "-v", f"{visibles_c.resolve()}:/visibles:ro",
        "-v", f"{salida.resolve()}:/salida",
        IMAGEN, "bash", "-c", SCRIPT_PUNTUACION,
        timeout=900,
    )
    if r.returncode != 0:
        raise RuntimeError("falló el contenedor de puntuación:\n" + r.stderr.decode("utf-8", "replace"))

    def leer(nombre_archivo):
        p = salida / nombre_archivo
        return p.read_text(encoding="utf-8", errors="replace") if p.exists() else None

    return {
        "compila": leer("compila.codigo") == "0",
        "compila_salida": leer("compila.txt"),
        "ocultas_xml": leer("ocultas.xml"),
        "visibles_xml": leer("visibles.xml"),
        "propias_xml": leer("propias.xml"),
        "hay_pruebas_propias": (repo_c / "tests").is_dir(),
    }
