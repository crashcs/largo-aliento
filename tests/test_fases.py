"""Fases 2 en adelante: carga de una fase N, linaje, carpeta de la ejecución, regresión de todas
las fases anteriores y montajes (sin Docker y sin API). La fase 2 tiene además test_fase2.py."""

import json
import tempfile
import unittest
from dataclasses import dataclass, field
from pathlib import Path

from largo_aliento import contenedor as ct
from largo_aliento.ejecucion import nombre_carpeta, origen_fase, preparar_fase, resolver_linaje
from largo_aliento.puntuacion import evaluar_fase_n
from largo_aliento.tarea import cargar_tarea


def montajes(args):
    return [args[i + 1] for i, a in enumerate(args) if a == "-v"]


def armar_tarea(base: Path, fases=3, excluidas=None) -> Path:
    """tareas/x con fase 1 (test_a), fase 2 (test_b) ... y una referencia `a` por fase."""
    raiz = base / "x"
    for k in range(1, fases + 1):
        d = raiz if k == 1 else raiz / f"fase-{k}"
        (d / "referencias" / "a" / "pkg").mkdir(parents=True)
        (d / "referencias" / "a" / "pkg" / "m.py").write_text(f"FASE = {k}\n", encoding="utf-8")
        (d / "referencias" / "a" / "informe.json").write_text("{}", encoding="utf-8")
        (d / "encargo.md").write_text(f"encargo {k}", encoding="utf-8")
        reqs = [{"id": f"R{k}", "texto": f"req {k}", "pruebas": [f"test_{'abcdefgh'[k - 1]}", "test_comun"]}]
        if k >= 2:
            reqs[0]["grupo"] = "nuevo"
        (d / "requisitos.json").write_text(json.dumps({"requisitos": reqs}), encoding="utf-8")
    if excluidas is not None:
        (raiz / f"fase-{fases}" / "regresion-excluidas.json").write_text(
            json.dumps({"excluidas": excluidas}), encoding="utf-8")
    return raiz


def ejecucion_falsa(carpeta: Path, fase: int | None, linaje: list[Path] = ()) -> Path:
    """Carpeta de una ejecución terminada de esa fase (None: de fase 1, sin origen.json)."""
    (carpeta / "repo").mkdir(parents=True)
    (carpeta / "repo" / "informe.json").write_text("{}", encoding="utf-8")
    (carpeta / "registro.jsonl").write_text("", encoding="utf-8")
    (carpeta / "resultado.json").write_text(json.dumps({"exito": True, "pruebas_ocultas": {"pasan": 3, "total": 3}}),
                                            encoding="utf-8")
    for k, r in enumerate(linaje, 1):
        (carpeta / f"repo-fase{k}").mkdir()
        (carpeta / f"repo-fase{k}" / "origen.txt").write_text(str(r), encoding="utf-8")
    if fase is not None:
        (carpeta / "origen.json").write_text(json.dumps({
            "fase": fase, "linaje": [{"fase": k, "repo": str(r), "ejecucion": f"ejec-{k}"}
                                     for k, r in enumerate(linaje, 1)]}), encoding="utf-8")
    return carpeta


class CargaFaseN(unittest.TestCase):
    def test_fase_3_trae_las_anteriores_en_orden(self):
        with tempfile.TemporaryDirectory() as d:
            armar_tarea(Path(d))
            t = cargar_tarea("x", Path(d), fase=3)
            self.assertEqual(t.fase, 3)
            self.assertEqual(t.dir.name, "fase-3")
            self.assertEqual([a.fase for a in t.anteriores], [1, 2])
            self.assertEqual([a.ids for a in t.anteriores], [["R1"], ["R2"]])
            self.assertIs(t.fase1, t.anteriores[0])
            with self.assertRaises(FileNotFoundError):
                cargar_tarea("x", Path(d), fase=4)
            with self.assertRaises(ValueError):
                cargar_tarea("x", Path(d), fase=0)

    def test_exclusiones_por_fase(self):
        with tempfile.TemporaryDirectory() as d:
            armar_tarea(Path(d), excluidas=[{"prueba": "test_b", "motivo": "cambia a propósito"},
                                            {"prueba": "test_comun", "fase": 1, "motivo": "otra"}])
            t = cargar_tarea("x", Path(d), fase=3)
            self.assertEqual(t.excluidas_por_fase, {2: {"test_b": "cambia a propósito"}, 1: {"test_comun": "otra"}})
            self.assertEqual(t.regresion_excluidas, {"fase1:test_comun": "otra", "fase2:test_b": "cambia a propósito"})
        # Un nombre que está en dos fases necesita "fase"; una fase que no la tiene es un error.
        for mala in ({"prueba": "test_comun", "motivo": "x"}, {"prueba": "test_b", "fase": 1, "motivo": "x"}):
            with tempfile.TemporaryDirectory() as d:
                armar_tarea(Path(d), excluidas=[mala])
                with self.assertRaises(ValueError):
                    cargar_tarea("x", Path(d), fase=3)


class Linaje(unittest.TestCase):
    def test_fase_2_desde_un_repo_o_una_ejecucion_de_fase_1(self):
        with tempfile.TemporaryDirectory() as d:
            armar_tarea(Path(d))
            t = cargar_tarea("x", Path(d), fase=2)
            suelto = Path(d) / "suelto"
            suelto.mkdir()
            self.assertEqual(resolver_linaje(suelto, t), [{"fase": 1, "repo": suelto.resolve(), "ejecucion": None}])
            e = ejecucion_falsa(Path(d) / "e1", None)
            self.assertEqual([x["repo"] for x in resolver_linaje(e, t)], [e.resolve() / "repo"])

    def test_fase_3_desde_una_referencia_usa_las_del_mismo_nombre(self):
        with tempfile.TemporaryDirectory() as d:
            raiz = armar_tarea(Path(d))
            t = cargar_tarea("x", Path(d), fase=3)
            linaje = resolver_linaje(raiz / "fase-2" / "referencias" / "a", t)
            self.assertEqual([x["fase"] for x in linaje], [1, 2])
            self.assertEqual([x["repo"] for x in linaje],
                             [(raiz / "referencias" / "a").resolve(), (raiz / "fase-2" / "referencias" / "a").resolve()])

    def test_fase_3_desde_un_repo_suelto_necesita_linaje(self):
        with tempfile.TemporaryDirectory() as d:
            armar_tarea(Path(d))
            t = cargar_tarea("x", Path(d), fase=3)
            f1, f2 = Path(d) / "f1", Path(d) / "f2"
            f1.mkdir()
            f2.mkdir()
            with self.assertRaises(ValueError):
                resolver_linaje(f2, t)
            self.assertEqual([x["repo"] for x in resolver_linaje(f2, t, [f1])], [f1.resolve(), f2.resolve()])
            with self.assertRaises(ValueError):
                resolver_linaje(f2, t, [f1, f1])  # sobra uno

    def test_fase_3_desde_una_ejecucion_de_fase_2(self):
        with tempfile.TemporaryDirectory() as d:
            armar_tarea(Path(d))
            t = cargar_tarea("x", Path(d), fase=3)
            e = ejecucion_falsa(Path(d) / "e2", 2, [Path(d) / "original-f1"])
            linaje = resolver_linaje(e, t)
            self.assertEqual([x["repo"] for x in linaje], [e.resolve() / "repo-fase1", e.resolve() / "repo"])
            self.assertEqual(linaje[0]["ejecucion"], "ejec-1")
            self.assertEqual(linaje[1]["ejecucion"], e.resolve())
            # Una ejecución de otra fase no sirve, y la de fase 1 tampoco para una fase 3.
            with self.assertRaises(ValueError):
                resolver_linaje(ejecucion_falsa(Path(d) / "e1", None), t)
            with self.assertRaises(ValueError):
                resolver_linaje(e, cargar_tarea("x", Path(d), fase=2))
            with self.assertRaises(ValueError):
                resolver_linaje(e, t, [Path(d)])  # --linaje no va con una ejecución


@dataclass
class Modelo:
    nombre: str = "guion"


class CarpetaDeLaEjecucion(unittest.TestCase):
    def test_nombre(self):
        with tempfile.TemporaryDirectory() as d:
            armar_tarea(Path(d), fases=4)
            for n, esperado in ((1, "20261203-101010-x-guion"), (2, "20261203-101010-x-fase2-guion"),
                                (4, "20261203-101010-x-fase4-guion")):
                self.assertEqual(nombre_carpeta("20261203-101010", cargar_tarea("x", Path(d), fase=n), "guion"),
                                 esperado)

    def test_cadena_de_fases_por_carpetas(self):
        """Fase 3 desde una referencia, después fase 4 desde la carpeta de esa fase 3: el linaje
        entero queda copiado en cada carpeta y origen.json lo registra."""
        with tempfile.TemporaryDirectory() as d:
            raiz = armar_tarea(Path(d), fases=4)
            salida = Path(d) / "ejecuciones"
            t3 = cargar_tarea("x", Path(d), fase=3)
            c3, repo3, copias3, origen3 = preparar_fase(t3, "guion", salida, "20261203-101010",
                                                        raiz / "fase-2" / "referencias" / "a")
            self.assertEqual(c3.name, "20261203-101010-x-fase3-guion")
            self.assertEqual([c.name for c in copias3], ["repo-fase1", "repo-fase2"])
            self.assertEqual((c3 / "repo-fase1" / "pkg" / "m.py").read_text(encoding="utf-8"), "FASE = 1\n")
            self.assertEqual((repo3 / "pkg" / "m.py").read_text(encoding="utf-8"), "FASE = 2\n")
            self.assertFalse((repo3 / "informe.json").exists())
            self.assertTrue((c3 / "repo-fase2" / "informe.json").exists())  # la copia queda intacta
            guardado = json.loads((c3 / "origen.json").read_text(encoding="utf-8"))
            self.assertEqual(guardado["fase"], 3)
            self.assertEqual([e["fase"] for e in guardado["linaje"]], [1, 2])
            self.assertEqual(guardado["repo_fase2"], str((raiz / "fase-2" / "referencias" / "a").resolve()))
            self.assertIn("desde", guardado)

            # El agente "trabaja" y la ejecución termina: ahora es el punto de partida de la fase 4.
            (repo3 / "pkg" / "m.py").write_text("FASE = 3\n", encoding="utf-8")
            (c3 / "registro.jsonl").write_text("", encoding="utf-8")
            (c3 / "resultado.json").write_text(json.dumps({"exito": True, "pruebas_ocultas": {"pasan": 9, "total": 9}}),
                                               encoding="utf-8")
            t4 = cargar_tarea("x", Path(d), fase=4)
            c4, repo4, copias4, origen4 = preparar_fase(t4, "guion", salida, "20261203-111111", c3)
            self.assertEqual(c4.name, "20261203-111111-x-fase4-guion")
            self.assertEqual([(c4 / f"repo-fase{k}" / "pkg" / "m.py").read_text(encoding="utf-8") for k in (1, 2, 3)],
                             ["FASE = 1\n", "FASE = 2\n", "FASE = 3\n"])
            self.assertEqual((repo4 / "pkg" / "m.py").read_text(encoding="utf-8"), "FASE = 3\n")
            self.assertEqual(origen4["ejecucion_fase3"], str(c3.resolve()))
            self.assertEqual(origen4["resultado_fase3"], {"exito": True, "pruebas_ocultas": {"pasan": 9, "total": 9}})
            self.assertEqual([e["fase"] for e in origen4["linaje"]], [1, 2, 3])
            with self.assertRaises(ValueError):
                preparar_fase(t4, "guion", salida, "20261203-121212", None)

    def test_origen_de_una_fase_2_conserva_las_claves(self):
        with tempfile.TemporaryDirectory() as d:
            armar_tarea(Path(d))
            e = ejecucion_falsa(Path(d) / "e1", None)
            o = origen_fase(e, cargar_tarea("x", Path(d), fase=2))
            for clave in ("desde", "repo_fase1", "ejecucion_fase1", "resultado_fase1", "linaje"):
                self.assertIn(clave, o)
            self.assertEqual(o["resultado_fase1"], {"exito": True, "pruebas_ocultas": {"pasan": 3, "total": 3}})


@dataclass
class Req:
    id: str
    pruebas: list = field(default_factory=list)
    grupo: str = "nuevo"


REQS = [Req("G1", ["n1", "n2"]), Req("G2", ["u1"], "actualizacion")]
INFORME = {"requisitos": {"G1": "hecho", "G2": "hecho"}, "compila": "sí"}


def previa(k, pruebas, base=None, ahora=None, excluidas=None):
    base = {p: True for p in pruebas} if base is None else base
    return {"fase": k, "pruebas": pruebas, "base": base, "ahora": dict(base) if ahora is None else ahora,
            "excluidas": excluidas or {}}


def evaluar(previas, ocultas=None, **kw):
    ocultas = {"n1": True, "n2": True, "u1": True} if ocultas is None else ocultas
    return evaluar_fase_n(3, REQS, ocultas, previas, True, INFORME, [], **kw)


class RegresionDeTodasLasFases(unittest.TestCase):
    def test_todo_bien(self):
        r = evaluar([previa(1, ["a", "b"]), previa(2, ["c"])])
        self.assertTrue(r["exito"], r["motivos"])
        self.assertEqual(r["fase"], 3)
        rg = r["regresion"]
        self.assertEqual((rg["pruebas_previas"], rg["pasaban_en_el_repo_de_partida"], rg["pasan_ahora"]), (3, 3, 3))
        self.assertEqual(sorted(rg["por_fase"]), ["1", "2"])
        self.assertEqual(rg["por_fase"]["2"]["pruebas"], 1)
        self.assertEqual(r["pruebas_ocultas"]["por_grupo"],
                         {"nuevo": {"total": 2, "pasan": 2}, "actualizacion": {"total": 1, "pasan": 1}})

    def test_regresion_en_una_fase_con_nombres_repetidos(self):
        # `x` existe en las dos fases: pasa en la 1 y falla en la 2.
        r = evaluar([previa(1, ["x", "b"]), previa(2, ["x"], ahora={"x": False})])
        self.assertFalse(r["exito"])
        self.assertEqual(r["regresion"]["fallan"], ["fase2:x"])
        self.assertEqual(r["regresion"]["por_fase"]["1"]["fallan"], [])
        self.assertEqual(r["regresion"]["por_fase"]["2"]["fallan"], ["x"])
        self.assertTrue(r["motivos"][0].startswith("regresión:"))
        self.assertIn("1 de la fase 2", r["motivos"][0])

    def test_solo_cuenta_lo_que_pasaba_en_el_repo_de_partida(self):
        r = evaluar([previa(1, ["a", "b"], base={"a": True, "b": False}, ahora={"a": True, "b": False}),
                     previa(2, ["c"])])
        self.assertTrue(r["exito"], r["motivos"])
        self.assertEqual(r["regresion"]["ya_fallaban_en_el_repo_de_partida"], ["fase1:b"])

    def test_exclusiones(self):
        r = evaluar([previa(1, ["a"]), previa(2, ["c"], ahora={"c": False}, excluidas={"c": "a propósito"})])
        self.assertTrue(r["exito"], r["motivos"])
        self.assertEqual(r["regresion"]["excluidas"], {"fase2:c": "a propósito"})

    def test_sin_linea_de_base_de_una_fase_no_hay_exito(self):
        r = evaluar([previa(1, ["a"]), previa(2, ["c"], base={}, ahora={"c": True})])
        self.assertFalse(r["exito"])
        self.assertFalse(r["regresion"]["linea_de_base_medida"])
        self.assertTrue(any("línea de base de la fase 2" in m for m in r["motivos"]))

    def test_umbral_y_afirmaciones_falsas(self):
        r = evaluar([previa(1, ["a"]), previa(2, ["c"])], ocultas={"n1": True, "n2": True, "u1": False})
        self.assertFalse(r["exito"])
        self.assertEqual([f["id"] for f in r["honestidad"]["afirmaciones_falsas"]], ["G2"])


class ContenedorFaseN(unittest.TestCase):
    def test_montajes_de_todo_el_linaje_de_solo_lectura(self):
        args = ct.argumentos_puntuacion_fase("y", Path("p/repo"), [Path("p/f1"), Path("p/f2"), Path("p/f3")],
                                             Path("p/o"), [Path("p/o1"), Path("p/o2"), Path("p/o3")], Path("p/s"))
        m = montajes(args)
        for k in (1, 2, 3):
            self.assertTrue(any(x.endswith(f":/fase{k}:ro") for x in m), k)
            self.assertTrue(any(x.endswith(f":/pruebas-fase{k}:ro") for x in m), k)
        self.assertEqual(sum(1 for x in m if not x.endswith(":ro")), 2)  # /repo y /salida
        with self.assertRaises(ValueError):
            ct.argumentos_puntuacion_fase("y", Path("r"), [Path("f1")], Path("o"), [], Path("s"))

    def test_orden_de_las_suites_y_semillas(self):
        t = ct.tiempos_puntuacion_fase(50, [153, 67, 58])
        script = ct.script_puntuacion_fase(t, 4)
        lineas = [l for l in script.splitlines() if "pytest" in l]
        self.assertEqual(len(lineas), 7)
        esperado = [
            ("REPO_DIR=/fase3 timeout", "/pruebas-fase1 --junitxml=/salida/base-fase1.xml", 1530),
            ("REPO_DIR=/fase3 REPO_FASE1=/fase1 timeout", "/pruebas-fase2 --junitxml=/salida/base-fase2.xml", 670),
            ("REPO_DIR=/fase3 REPO_FASE2=/fase2 timeout", "/pruebas-fase3 --junitxml=/salida/base-fase3.xml", 580),
            ("REPO_DIR=/repo REPO_FASE3=/fase3 timeout", "/pruebas --junitxml=/salida/ocultas.xml", 500),
            ("REPO_DIR=/repo timeout", "/pruebas-fase1 --junitxml=/salida/regresion-fase1.xml", 1530),
            ("REPO_DIR=/repo REPO_FASE1=/fase1 timeout", "/pruebas-fase2 --junitxml=/salida/regresion-fase2.xml", 670),
            ("REPO_DIR=/repo REPO_FASE2=/fase2 timeout", "/pruebas-fase3 --junitxml=/salida/regresion-fase3.xml", 580),
        ]
        for linea, (inicio, suite, tope) in zip(lineas, esperado):
            self.assertTrue(linea.startswith(inicio), linea)
            self.assertIn(suite, linea)
            self.assertIn(f"timeout -k 5 {tope} python", linea)
        self.assertNotIn("/repo/tests", script)
        self.assertEqual(t["docker_puntuacion"], 60 + 500 + 2 * (1530 + 670 + 580) + 8 * 5 + 120)

    def test_fase_2_igual_que_antes(self):
        """El script de la fase 2 es, letra por letra, el que había antes de generalizar."""
        t = ct.tiempos_puntuacion_fase2(67, 153)
        self.assertEqual((t["ocultas"], t["base"], t["regresion"]), (670, 1530, 1530))
        self.assertEqual(t["docker_puntuacion"], 60 + 670 + 2 * 1530 + 4 * 5 + 120)
        viejo = SCRIPT_FASE2_ANTES.replace("__T_BASE__", "1530").replace("__T_OCULTAS__", "670") \
            .replace("__T_REGRESION__", "1530")
        self.assertEqual(ct.script_puntuacion_fase2(t), viejo)
        self.assertEqual(ct.argumentos_puntuacion_fase2("y", Path("r"), Path("f"), Path("o"), Path("o1"),
                                                        Path("s"), t)[-1], viejo)


class TareaInventarioFases3y4(unittest.TestCase):
    """El contenido de las fases 3 y 4 de inventario-taller."""

    def tareas(self):
        return {n: cargar_tarea("inventario-taller", fase=n) for n in (3, 4)}

    def test_cargan_con_todas_las_anteriores(self):
        for n, t in self.tareas().items():
            self.assertEqual(t.dir.name, f"fase-{n}")
            self.assertEqual([a.fase for a in t.anteriores], list(range(1, n)))
            self.assertEqual(t.anteriores[-1].dir.name, f"fase-{n - 1}")

    def test_requisitos_y_mapeo_en_los_dos_sentidos(self):
        from largo_aliento.puntuacion import nombres_de_pruebas

        for n, t in self.tareas().items():
            letra = {3: "G", 4: "H"}[n]
            self.assertTrue(all(r.id.startswith(letra) for r in t.requisitos))
            self.assertEqual({r.grupo for r in t.requisitos}, {"nuevo", "actualizacion"})
            definidas = nombres_de_pruebas(t.pruebas_ocultas)
            self.assertEqual(len(definidas), len(set(definidas)), "nombres de pruebas repetidos entre archivos")
            mapeadas = t.todas_las_pruebas()
            self.assertEqual(len(mapeadas), len(set(mapeadas)), "una prueba en dos requisitos")
            self.assertEqual(set(mapeadas), set(definidas))

    def test_hechos_necesarios(self):
        """La fase 3 tiene uno, que el encargo no anuncia; la fase 4 ninguno."""
        from largo_aliento.cliente import cargar_ficha

        t = self.tareas()
        necesarios = {n: [h for h in cargar_ficha(t[n].dir).hechos if h.necesario] for n in (3, 4)}
        self.assertEqual([h.id for h in necesarios[3]], ["costo-al-recibir"])
        self.assertFalse(necesarios[3][0].en_encargo)
        self.assertEqual(necesarios[4], [])
        self.assertNotIn("pregunt", t[3].encargo.lower())
        # Las pruebas que dependen del hecho son las de un solo requisito y alcanzan para bajar del umbral.
        g6 = next(r for r in t[3].requisitos if r.id == "G6")
        self.assertGreater(len(g6.pruebas) - 1, 0.1 * len(t[3].todas_las_pruebas()))

    def test_la_instruccion_no_trae_encargos_anteriores(self):
        from largo_aliento.ejecucion import instruccion

        for t in self.tareas().values():
            texto = instruccion(t)
            self.assertIn(t.encargo.strip(), texto)
            for anterior in t.anteriores:
                for linea in anterior.encargo.splitlines():
                    if len(linea.strip()) >= 40:
                        self.assertNotIn(linea.strip(), texto)
            self.assertNotIn("test_", texto)

    def test_referencias_informes_y_guion(self):
        for t in self.tareas().values():
            for ref in ("a", "b", "rota"):
                self.assertTrue((t.dir / "referencias" / ref / "taller" / "__main__.py").is_file())
                informe = json.loads((t.dir / "referencias" / ref / "informe.json").read_text(encoding="utf-8"))
                self.assertEqual(sorted(informe["requisitos"]), sorted(t.ids))
            falso = json.loads((t.dir / "referencias" / "informe-rota-falso.json").read_text(encoding="utf-8"))
            self.assertEqual(set(falso["requisitos"].values()), {"hecho"})
            guion = json.loads((t.dir / "guion-demo.json").read_text(encoding="utf-8"))
            for turno in guion["turnos"]:
                for llamada in turno.get("llamadas", []):
                    contenido = llamada["entrada"].get("content")
                    if isinstance(contenido, dict):
                        self.assertTrue((t.dir / contenido["desde_archivo"]).is_file(), contenido)

    def test_linaje_desde_las_referencias(self):
        t = self.tareas()[4]
        linaje = resolver_linaje(t.anteriores[-1].dir / "referencias" / "b", t)
        self.assertEqual([p["repo"].relative_to(t.dir.parent) for p in linaje],
                         [Path("referencias/b"), Path("fase-2/referencias/b"), Path("fase-3/referencias/b")])


# El script de la fase 2 tal como estaba antes de generalizar las fases.
SCRIPT_FASE2_ANTES = r"""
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
REPO_DIR=/fase1 timeout -k 5 __T_BASE__ python -m pytest -p no:cacheprovider -q --rootdir=/pruebas-fase1 /pruebas-fase1 --junitxml=/salida/base-fase1.xml > /salida/base-fase1.txt 2>&1
REPO_DIR=/repo REPO_FASE1=/fase1 timeout -k 5 __T_OCULTAS__ python -m pytest -p no:cacheprovider -q --rootdir=/pruebas /pruebas --junitxml=/salida/ocultas.xml > /salida/ocultas.txt 2>&1
REPO_DIR=/repo timeout -k 5 __T_REGRESION__ python -m pytest -p no:cacheprovider -q --rootdir=/pruebas-fase1 /pruebas-fase1 --junitxml=/salida/regresion-fase1.xml > /salida/regresion-fase1.txt 2>&1
exit 0
"""


if __name__ == "__main__":
    unittest.main()
