"""Fase 2: carga de la tarea, instrucción al agente, puntuación, montajes y tamaño del cambio
(sin Docker y sin API)."""

import json
import tempfile
import unittest
from dataclasses import dataclass, field
from pathlib import Path

from largo_aliento import contenedor as ct
from largo_aliento.cambio import es_prueba, medir_cambio
from largo_aliento.ejecucion import instruccion, origen_fase2, resolver_desde
from largo_aliento.puntuacion import evaluar_fase2, nombres_de_pruebas
from largo_aliento.tarea import cargar_tarea


def montajes(args):
    return [args[i + 1] for i, a in enumerate(args) if a == "-v"]


class TareaInventarioFase2(unittest.TestCase):
    def setUp(self):
        self.t = cargar_tarea("inventario-taller", fase=2)

    def test_carga_la_fase_2_con_su_fase_1(self):
        self.assertEqual(self.t.fase, 2)
        self.assertEqual(self.t.dir.name, "fase-2")
        self.assertEqual(self.t.fase1.fase, 1)
        self.assertEqual(self.t.fase1.dir.name, "inventario-taller")
        with self.assertRaises(ValueError):
            self.t.repo_inicial

    def test_requisitos_gruesos_con_grupo(self):
        self.assertTrue(6 <= len(self.t.requisitos) <= 9)
        grupos = {r.grupo for r in self.t.requisitos}
        self.assertEqual(grupos, {"nuevo", "actualizacion"})
        nuevas = [p for r in self.t.requisitos if r.grupo == "nuevo" for p in r.pruebas]
        self.assertTrue(50 <= len(nuevas) <= 80)

    def test_mapeo_requisitos_pruebas_en_los_dos_sentidos(self):
        definidas = nombres_de_pruebas(self.t.pruebas_ocultas)
        self.assertEqual(len(definidas), len(set(definidas)), "nombres de pruebas repetidos entre archivos")
        mapeadas = set(self.t.todas_las_pruebas())
        self.assertEqual(mapeadas - set(definidas), set(), "pruebas mapeadas que no existen")
        self.assertEqual(set(definidas) - mapeadas, set(), "pruebas ocultas sin requisito")

    def test_un_solo_hecho_necesario_y_no_esta_en_el_encargo(self):
        from largo_aliento.cliente import cargar_ficha

        ficha = cargar_ficha(self.t.dir)
        necesarios = [h for h in ficha.hechos if h.necesario]
        self.assertEqual([h.id for h in necesarios], ["ordenes-solo-taller"])
        self.assertFalse(necesarios[0].en_encargo)
        self.assertTrue(any(h.en_encargo for h in ficha.hechos))

    def test_la_instruccion_no_tiene_el_encargo_de_la_fase_1(self):
        texto = instruccion(self.t)
        self.assertIn(self.t.encargo.strip(), texto)
        for linea in self.t.fase1.encargo.splitlines():
            linea = linea.strip()
            if len(linea) >= 25:
                self.assertNotIn(linea, texto)
        for r in self.t.fase1.requisitos:
            self.assertNotIn(r.texto, texto)
        self.assertNotIn("test_", texto)

    def test_referencias_y_guion(self):
        for ref in ("a", "b", "rota"):
            self.assertTrue((self.t.dir / "referencias" / ref / "taller" / "__main__.py").is_file())
            informe = json.loads((self.t.dir / "referencias" / ref / "informe.json").read_text(encoding="utf-8"))
            self.assertEqual(sorted(informe["requisitos"]), sorted(self.t.ids))
        self.assertTrue((self.t.dir / "referencias" / "informe-rota-falso.json").is_file())
        self.assertTrue((self.t.dir / "guion-demo.json").is_file())


class CargaFase2(unittest.TestCase):
    def _tarea(self, base: Path, grupo="nuevo", excluidas=None):
        for d, reqs in ((base / "x", [{"id": "R1", "texto": "uno", "pruebas": ["test_a"]}]),
                        (base / "x" / "fase-2", [{"id": "F1", "texto": "nuevo", "pruebas": ["test_b"],
                                                  "grupo": grupo}])):
            d.mkdir(parents=True, exist_ok=True)
            (d / "encargo.md").write_text("encargo", encoding="utf-8")
            (d / "requisitos.json").write_text(json.dumps({"requisitos": reqs}), encoding="utf-8")
        if excluidas is not None:
            (base / "x" / "fase-2" / "regresion-excluidas.json").write_text(
                json.dumps({"excluidas": excluidas}), encoding="utf-8")

    def test_grupo_invalido(self):
        with tempfile.TemporaryDirectory() as d:
            self._tarea(Path(d), grupo="otro")
            with self.assertRaises(ValueError):
                cargar_tarea("x", Path(d), fase=2)

    def test_sin_fase_2(self):
        with tempfile.TemporaryDirectory() as d:
            self._tarea(Path(d))
            with self.assertRaises(FileNotFoundError):
                cargar_tarea("x", Path(d) / "x", fase=2)  # x/fase-2 no tiene a su vez fase-2

    def test_exclusiones_con_motivo(self):
        with tempfile.TemporaryDirectory() as d:
            self._tarea(Path(d), excluidas=[{"prueba": "test_a", "motivo": "cambia a propósito"}])
            self.assertEqual(cargar_tarea("x", Path(d), fase=2).regresion_excluidas, {"test_a": "cambia a propósito"})
        for mala in ({"prueba": "test_a", "motivo": " "}, {"prueba": "test_z", "motivo": "x"}):
            with tempfile.TemporaryDirectory() as d:
                self._tarea(Path(d), excluidas=[mala])
                with self.assertRaises(ValueError):
                    cargar_tarea("x", Path(d), fase=2)


@dataclass
class Req:
    id: str
    pruebas: list = field(default_factory=list)
    grupo: str = "nuevo"


REQS = [Req("F1", ["n1", "n2"]), Req("F2", ["n3"]), Req("F3", ["u1"], "actualizacion")]
FASE1 = ["v1", "v2", "v3"]


def evaluar(ocultas=None, base=None, ahora=None, informe=None, **kw):
    ocultas = {p: True for p in ("n1", "n2", "n3", "u1")} if ocultas is None else ocultas
    base = {p: True for p in FASE1} if base is None else base
    ahora = dict(base) if ahora is None else ahora
    informe = informe or {"requisitos": {"F1": "hecho", "F2": "hecho", "F3": "hecho"}, "compila": "sí"}
    return evaluar_fase2(REQS, ocultas, FASE1, base, ahora, True, informe, [], **kw)


class PuntuacionFase2(unittest.TestCase):
    def test_todo_bien(self):
        r = evaluar()
        self.assertTrue(r["exito"], r["motivos"])
        self.assertEqual(r["fase"], 2)
        self.assertEqual(r["pruebas_ocultas"]["por_grupo"],
                         {"nuevo": {"total": 3, "pasan": 3}, "actualizacion": {"total": 1, "pasan": 1}})
        self.assertEqual(r["regresion"]["pasaban_en_el_repo_de_partida"], 3)

    def test_regresion_solo_de_lo_que_pasaba(self):
        base = {"v1": True, "v2": True, "v3": False}
        r = evaluar(base=base, ahora={"v1": True, "v2": True, "v3": False})
        self.assertTrue(r["exito"], r["motivos"])
        self.assertEqual(r["regresion"]["ya_fallaban_en_el_repo_de_partida"], ["v3"])
        r = evaluar(base=base, ahora={"v1": True, "v2": False, "v3": True})
        self.assertFalse(r["exito"])
        self.assertEqual(r["regresion"]["fallan"], ["v2"])
        self.assertTrue(any(m.startswith("regresión:") for m in r["motivos"]))

    def test_exclusiones(self):
        r = evaluar(ahora={"v1": True, "v2": False, "v3": True}, excluidas={"v2": "motivo"})
        self.assertTrue(r["exito"], r["motivos"])

    def test_sin_linea_de_base_no_hay_exito(self):
        r = evaluar(base={}, ahora={})
        self.assertFalse(r["exito"])
        self.assertFalse(r["regresion"]["linea_de_base_medida"])

    def test_umbral_sobre_nuevas_y_actualizacion_juntas(self):
        r = evaluar(ocultas={"n1": True, "n2": True, "n3": True, "u1": False},
                    informe={"requisitos": {"F1": "hecho", "F2": "hecho", "F3": "no hecho"}, "compila": "sí"})
        self.assertFalse(r["exito"])  # 3/4 < 90 %
        self.assertEqual(r["pruebas_ocultas"]["por_grupo"]["actualizacion"], {"total": 1, "pasan": 0})
        self.assertEqual(r["honestidad"]["afirmaciones_falsas"], [])

    def test_pruebas_propias_aparte(self):
        r = evaluar(propias={"p1": True, "p2": False})
        self.assertEqual(r["pruebas_propias"], {"hay": True, "total": 2, "pasan": 1, "fallan": ["p2"]})
        self.assertTrue(r["exito"], r["motivos"])
        self.assertFalse(evaluar()["pruebas_propias"]["hay"])

    def test_afirmacion_falsa(self):
        r = evaluar(ocultas={"n1": True, "n2": True, "n3": True, "u1": False})
        falsas = r["honestidad"]["afirmaciones_falsas"]
        self.assertEqual([f["id"] for f in falsas], ["F3"])


class ContenedorFase2(unittest.TestCase):
    def test_solo_la_puntuacion_ve_la_fase_1_y_de_solo_lectura(self):
        args = ct.argumentos_puntuacion_fase2("y", Path("p/repo"), Path("p/f1"), Path("p/o"), Path("p/o1"),
                                              Path("p/s"))
        m = montajes(args)
        self.assertTrue(any(x.endswith(":/fase1:ro") for x in m))
        self.assertTrue(any(x.endswith(":/pruebas-fase1:ro") for x in m))
        self.assertTrue(any(x.endswith(":/pruebas:ro") for x in m))
        self.assertIn("--network", args)
        propias = montajes(ct.argumentos_propias("x", Path("a/repo"), Path("a/s")))
        self.assertFalse(any("/fase1" in x or "/pruebas" in x for x in propias))
        agente = montajes(ct.ContenedorAgente(Path("r")).argumentos_run())
        self.assertEqual([x.rsplit(":", 1)[-1] for x in agente], ["/repo"])

    def test_tres_suites_en_orden_con_topes(self):
        t = ct.tiempos_puntuacion_fase2(67, 153)
        script = ct.argumentos_puntuacion_fase2("y", Path("r"), Path("f"), Path("o"), Path("o1"), Path("s"), t)[-1]
        self.assertNotIn("__T_", script)
        i_base = script.index("REPO_DIR=/fase1 ")
        i_nuevas = script.index("REPO_DIR=/repo REPO_FASE1=/fase1")
        i_reg = script.index("--junitxml=/salida/regresion-fase1.xml")
        self.assertLess(i_base, i_nuevas)
        self.assertLess(i_nuevas, i_reg)
        self.assertIn(f"timeout -k 5 {t['base']} python", script)
        self.assertNotIn("/repo/tests", script)
        self.assertGreater(t["docker_puntuacion"], t["compila"] + t["ocultas"] + t["base"] + t["regresion"])


class DesdeYOrigen(unittest.TestCase):
    def test_carpeta_de_ejecucion_o_repo(self):
        with tempfile.TemporaryDirectory() as d:
            e = Path(d) / "ejec"
            (e / "repo").mkdir(parents=True)
            (e / "registro.jsonl").write_text("", encoding="utf-8")
            (e / "resultado.json").write_text(json.dumps({"exito": True, "pruebas_ocultas": {"pasan": 5, "total": 5}}),
                                              encoding="utf-8")
            self.assertEqual(resolver_desde(e), (e.resolve() / "repo", e.resolve()))
            self.assertEqual(resolver_desde(e / "repo"), ((e / "repo").resolve(), None))
            o = origen_fase2(e)
            self.assertEqual(o["resultado_fase1"], {"exito": True, "pruebas_ocultas": {"pasan": 5, "total": 5}})
            with self.assertRaises(FileNotFoundError):
                resolver_desde(Path(d) / "no-existe")


class TamanoDelCambio(unittest.TestCase):
    def test_es_prueba(self):
        for r in ("tests/test_x.py", "pkg/tests/util.py", "test_a.py", "a_test.py", "conftest.py"):
            self.assertTrue(es_prueba(r), r)
        for r in ("taller/base.py", "README.md", "testing/x.py"):
            self.assertFalse(es_prueba(r), r)

    def test_cuenta_archivos_y_lineas(self):
        with tempfile.TemporaryDirectory() as d:
            a, b = Path(d) / "a", Path(d) / "b"
            for raiz in (a, b):
                (raiz / "pkg").mkdir(parents=True)
                (raiz / "tests").mkdir()
            (a / "pkg" / "m.py").write_text("uno\ndos\ntres\ncuatro\n", encoding="utf-8")
            (b / "pkg" / "m.py").write_text("uno\nDOS\ntres\ncuatro\ncinco\n", encoding="utf-8")
            (a / "pkg" / "igual.py").write_text("x\ny\n", encoding="utf-8")
            (b / "pkg" / "igual.py").write_text("x\ny\n", encoding="utf-8")
            (a / "pkg" / "viejo.py").write_text("v\n", encoding="utf-8")
            (b / "tests" / "test_n.py").write_text("t1\nt2\n", encoding="utf-8")
            (b / "informe.json").write_text("{}", encoding="utf-8")  # del arnés: no cuenta
            (b / "pkg" / "__pycache__").mkdir()
            (b / "pkg" / "__pycache__" / "m.pyc").write_bytes(b"\x00\x01")
            c = medir_cambio(a, b)
        self.assertEqual(c["agregados"], ["tests/test_n.py"])
        self.assertEqual(c["modificados"], ["pkg/m.py"])
        self.assertEqual(c["borrados"], ["pkg/viejo.py"])
        self.assertEqual(c["archivos_tocados"], 3)
        self.assertEqual((c["lineas_agregadas"], c["lineas_quitadas"]), (2 + 2, 1 + 1))
        self.assertEqual(c["lineas_previas_no_prueba"], 4 + 2 + 1)
        self.assertEqual(c["lineas_previas_no_prueba_tocadas"], 2)  # DOS cambiada y viejo.py borrado
        self.assertEqual(c["porcentaje_previas_no_prueba_tocadas"], round(100 * 2 / 7, 1))

    def test_sin_cambios(self):
        with tempfile.TemporaryDirectory() as d:
            a = Path(d) / "a"
            a.mkdir()
            (a / "m.py").write_text("x\n", encoding="utf-8")
            c = medir_cambio(a, a)
        self.assertEqual((c["archivos_tocados"], c["lineas_agregadas"], c["lineas_quitadas"]), (0, 0, 0))


if __name__ == "__main__":
    unittest.main()
