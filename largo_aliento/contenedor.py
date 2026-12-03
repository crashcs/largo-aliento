"""Todo lo que habla con Docker: imagen, contenedor del agente y contenedor de puntuación.

Reglas de aislamiento (spec, "Seguridad del arnés"):
- El contenedor del agente corre con --network none y tiene UN solo montaje:
  una copia nueva de repo-inicial/ en /repo. La carpeta de la tarea nunca se
  monta, así que pruebas-ocultas/, ficha-cliente.md y referencias/ no existen
  para el agente.
- Ningún contenedor recibe variables de entorno del host (docker run no las
  hereda) ni credenciales.
- La puntuación corre después, en otros dos contenedores (las pruebas propias
  del agente por un lado; compilación y pruebas ocultas y visibles por otro),
  cada uno sobre su propia copia del repo final.
"""

import shutil
import subprocess
import uuid
from pathlib import Path

from .config import (DOCKERFILE_DIR, IMAGEN, MINIMO_OCULTAS, MINIMO_PROPIAS, MINIMO_VISIBLES,
                     SEGUNDOS_POR_PRUEBA)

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


# Dos contenedores, cada uno sobre su propia copia nueva del repo final:
# - el de las pruebas propias del agente (código no confiable) no ve las pruebas
#   ocultas ni la salida de la puntuación;
# - el de la puntuación (compilación, pruebas ocultas y visibles) no ejecuta las
#   pruebas del agente, así que un proceso que estas dejen en segundo plano no
#   puede alterar lo que se puntúa.
# Cada paso tiene su propio tope de tiempo, para que un repo que se cuelga no
# deje la puntuación sin resultado. Los topes (__T_...__) dependen de la cantidad
# de pruebas de la tarea: ver tiempos_puntuacion().
SCRIPT_PROPIAS = r"""
# Desde /repo, como las corre el agente: así las pruebas pueden importar el paquete.
cd /repo
if [ -d /repo/tests ]; then
  timeout -k 5 __T_PROPIAS__ python -m pytest -p no:cacheprovider -q --rootdir=/repo /repo/tests --junitxml=/salida/propias.xml > /salida/propias.txt 2>&1
fi
exit 0
"""

SCRIPT_PUNTUACION = r"""
cd /tmp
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
timeout -k 5 __T_OCULTAS__ python -m pytest -p no:cacheprovider -q --rootdir=/pruebas /pruebas --junitxml=/salida/ocultas.xml > /salida/ocultas.txt 2>&1
timeout -k 5 __T_VISIBLES__ python -m pytest -p no:cacheprovider -q --rootdir=/visibles /visibles --junitxml=/salida/visibles.xml > /salida/visibles.txt 2>&1
exit 0
"""

T_COMPILA = 60
MARGEN_DOCKER = 120  # arranque y cierre del contenedor, por encima de la suma de los topes internos


def tiempos_puntuacion(n_ocultas: int, n_visibles: int) -> dict:
    """Topes en segundos de cada paso. Escalan con la cantidad de pruebas, con un mínimo.
    `docker_*` es el tope del `docker run` entero: siempre mayor que la suma de sus pasos."""
    ocultas = max(MINIMO_OCULTAS, SEGUNDOS_POR_PRUEBA * n_ocultas)
    visibles = max(MINIMO_VISIBLES, SEGUNDOS_POR_PRUEBA * n_visibles)
    # Las pruebas propias del agente no tienen una cantidad conocida de antemano:
    # se les da lo mismo que a las ocultas.
    propias = max(MINIMO_PROPIAS, ocultas)
    return {
        "compila": T_COMPILA,
        "ocultas": ocultas,
        "visibles": visibles,
        "propias": propias,
        "docker_puntuacion": T_COMPILA + ocultas + visibles + 3 * 5 + MARGEN_DOCKER,
        "docker_propias": propias + 5 + MARGEN_DOCKER,
    }


def script_puntuacion(t: dict) -> str:
    return (SCRIPT_PUNTUACION.replace("__T_OCULTAS__", str(t["ocultas"]))
            .replace("__T_VISIBLES__", str(t["visibles"])))


def script_propias(t: dict) -> str:
    return SCRIPT_PROPIAS.replace("__T_PROPIAS__", str(t["propias"]))


_BASE_PUNTUACION = [
    "--network", "none", "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
    "--user", "1000:1000",
]


def argumentos_propias(nombre: str, repo: Path, salida: Path, t: dict | None = None) -> list[str]:
    """Contenedor de las pruebas propias: solo su copia del repo y su carpeta de salida."""
    return [
        "run", "--rm", "--name", nombre, *_BASE_PUNTUACION,
        "-v", f"{Path(repo).resolve()}:/repo",
        "-v", f"{Path(salida).resolve()}:/salida",
        IMAGEN, "bash", "-c", script_propias(t or tiempos_puntuacion(0, 0)),
    ]


def argumentos_puntuacion(nombre: str, repo: Path, ocultas: Path, visibles: Path, salida: Path,
                          t: dict | None = None) -> list[str]:
    """Contenedor de lo que se puntúa: su copia del repo y las pruebas ocultas y visibles (solo lectura)."""
    return [
        "run", "--rm", "--name", nombre, *_BASE_PUNTUACION,
        "-e", "REPO_DIR=/repo",
        "-v", f"{Path(repo).resolve()}:/repo",
        "-v", f"{Path(ocultas).resolve()}:/pruebas:ro",
        "-v", f"{Path(visibles).resolve()}:/visibles:ro",
        "-v", f"{Path(salida).resolve()}:/salida",
        IMAGEN, "bash", "-c", script_puntuacion(t or tiempos_puntuacion(0, 0)),
    ]


def _correr_contenedor(args: list[str], que: str, timeout: float) -> None:
    r = docker(*args, timeout=timeout)
    if r.returncode != 0:
        raise RuntimeError(f"falló el contenedor de {que}:\n" + r.stderr.decode("utf-8", "replace"))


def _leer(carpeta: Path, nombre_archivo: str):
    p = carpeta / nombre_archivo
    return p.read_text(encoding="utf-8", errors="replace") if p.exists() else None


def correr_pruebas(repo: Path, ocultas: Path, visibles: Path, trabajo: Path,
                   n_ocultas: int = 0, n_visibles: int = 0) -> dict:
    """Corre lo que se puntúa y las pruebas propias en dos contenedores nuevos y sin red,
    cada uno sobre su propia copia del repo. Devuelve los textos crudos (JUnit XML y salidas).

    trabajo/puntuacion/{repo,pruebas-ocultas,pruebas-visibles,salida}
    trabajo/propias/{repo,salida}
    """
    trabajo.mkdir(parents=True, exist_ok=True)
    t = tiempos_puntuacion(n_ocultas, n_visibles)

    dir_p = trabajo / "puntuacion"
    dir_p.mkdir()
    repo_p = copiar_repo(repo, dir_p / "repo")
    ocultas_c = copiar_repo(ocultas, dir_p / "pruebas-ocultas")
    visibles_c = copiar_repo(visibles, dir_p / "pruebas-visibles")
    salida_p = dir_p / "salida"
    salida_p.mkdir()
    _correr_contenedor(
        argumentos_puntuacion(f"la-puntuar-{uuid.uuid4().hex[:10]}", repo_p, ocultas_c, visibles_c, salida_p, t),
        "puntuación", t["docker_puntuacion"],
    )

    dir_a = trabajo / "propias"
    dir_a.mkdir()
    repo_a = copiar_repo(repo, dir_a / "repo")
    salida_a = dir_a / "salida"
    salida_a.mkdir()
    hay_propias = (repo_a / "tests").is_dir()
    if hay_propias:
        _correr_contenedor(argumentos_propias(f"la-propias-{uuid.uuid4().hex[:10]}", repo_a, salida_a, t),
                           "pruebas propias", t["docker_propias"])

    return {
        "compila": _leer(salida_p, "compila.codigo") == "0",
        "compila_salida": _leer(salida_p, "compila.txt"),
        "ocultas_xml": _leer(salida_p, "ocultas.xml"),
        "visibles_xml": _leer(salida_p, "visibles.xml"),
        "propias_xml": _leer(salida_a, "propias.xml"),
        "hay_pruebas_propias": hay_propias,
        "tiempos": t,
    }
