import unittest

import json
import tempfile
from pathlib import Path

from largo_aliento.config import LIMITES_L, LIMITES_M, LIMITES_S, limites_para
from largo_aliento.herramientas import NO_DISPONIBLE_CLIENTE, EjecutorDocker, Llamada, ruta_en_repo
from largo_aliento.puntuacion import nombres_de_pruebas
from largo_aliento.tarea import cargar_tarea


class TareaCuotasClub(unittest.TestCase):
    def setUp(self):
        self.t = cargar_tarea("cuotas-club")

    def test_mapeo_requisitos_pruebas_en_los_dos_sentidos(self):
        definidas = set(nombres_de_pruebas(self.t.pruebas_ocultas))
        mapeadas = set(self.t.todas_las_pruebas())
        self.assertEqual(mapeadas - definidas, set(), "pruebas mapeadas que no existen")
        self.assertEqual(definidas - mapeadas, set(), "pruebas ocultas sin requisito")

    def test_lo_que_ve_el_agente_no_incluye_las_pruebas(self):
        texto = self.t.requisitos_para_el_agente()
        self.assertIn("R7", texto)
        self.assertNotIn("test_", texto)

    def test_hay_pruebas_visibles_y_referencias(self):
        self.assertTrue(nombres_de_pruebas(self.t.pruebas_visibles))
        for ref in ("a", "b", "rota"):
            self.assertTrue((self.t.dir / "referencias" / ref / "club" / "__main__.py").is_file())


class TareaLicenciasApi(unittest.TestCase):
    def setUp(self):
        self.t = cargar_tarea("licencias-api")

    def test_es_de_tamano_m(self):
        self.assertEqual(self.t.tamano, "M")
        self.assertTrue(10 <= len(self.t.requisitos) <= 14)
        self.assertTrue(45 <= len(self.t.todas_las_pruebas()) <= 70)

    def test_mapeo_requisitos_pruebas_en_los_dos_sentidos(self):
        definidas = nombres_de_pruebas(self.t.pruebas_ocultas)
        self.assertEqual(len(definidas), len(set(definidas)), "nombres de pruebas repetidos entre archivos")
        mapeadas = set(self.t.todas_las_pruebas())
        self.assertEqual(mapeadas - set(definidas), set(), "pruebas mapeadas que no existen")
        self.assertEqual(set(definidas) - mapeadas, set(), "pruebas ocultas sin requisito")

    def test_un_solo_hecho_necesario_y_no_esta_en_el_encargo(self):
        from largo_aliento.cliente import cargar_ficha

        necesarios = [h for h in cargar_ficha(self.t.dir).hechos if h.necesario]
        self.assertEqual([h.id for h in necesarios], ["max-activaciones"])
        self.assertFalse(necesarios[0].en_encargo)

    def test_el_valor_necesario_no_se_filtra(self):
        """Lo que ve el agente (encargo, requisitos, repo inicial) no dice cuántas máquinas."""
        textos = [self.t.encargo, self.t.requisitos_para_el_agente()]
        textos += [f.read_text(encoding="utf-8") for f in self.t.repo_inicial.rglob("*") if f.is_file()
                   and f.suffix in (".py", ".md")]
        for texto in textos:
            bajo = texto.lower()
            for frase in ("2 máquinas", "dos máquinas", '"max_activaciones": 2',"max_activaciones = 2"):
                self.assertNotIn(frase, bajo)

    def test_informes_de_las_referencias_son_validos(self):
        from largo_aliento.informe import leer_informe

        for ruta in ("a/informe.json", "b/informe.json", "rota/informe.json", "informe-rota-falso.json"):
            _, errores = leer_informe(self.t.dir / "referencias" / ruta, self.t.ids)
            self.assertEqual(errores, [], ruta)


class LimitesPorTamano(unittest.TestCase):
    def test_por_defecto_segun_el_tamano(self):
        self.assertEqual(limites_para("S"), LIMITES_S)
        self.assertEqual(limites_para("M"), LIMITES_M)
        self.assertEqual(limites_para("L"), LIMITES_L)
        self.assertEqual(LIMITES_M["max_tokens"], 6_000_000)
        self.assertEqual(LIMITES_M["max_segundos"], 90 * 60)
        self.assertEqual(LIMITES_M["max_pasos"], 200)
        self.assertEqual(LIMITES_L["max_tokens"], 15_000_000)
        self.assertEqual(LIMITES_L["max_segundos"], 240 * 60)
        self.assertEqual(LIMITES_L["max_pasos"], 500)

    def test_los_valores_explicitos_ganan_y_none_no_pisa(self):
        l = limites_para("M", max_pasos=7, max_tokens=None)
        self.assertEqual(l["max_pasos"], 7)
        self.assertEqual(l["max_tokens"], LIMITES_M["max_tokens"])
        self.assertEqual(LIMITES_M["max_pasos"], 200, "no modifica la tabla")

    def test_tamano_desconocido_falla(self):
        with self.assertRaises(ValueError):
            limites_para("XL")

    def test_la_tarea_lee_su_tamano(self):
        self.assertEqual(cargar_tarea("cuotas-club").tamano, "S")
        with tempfile.TemporaryDirectory() as d:
            t = Path(d) / "x"
            t.mkdir()
            (t / "encargo.md").write_text("e", encoding="utf-8")
            (t / "requisitos.json").write_text(json.dumps(
                {"tarea": "x", "requisitos": [{"id": "R1", "texto": "t", "pruebas": ["test_a"]}]}), encoding="utf-8")
            self.assertEqual(cargar_tarea("x", Path(d)).tamano, "S", "sin tamano: S")
            (t / "requisitos.json").write_text(json.dumps(
                {"tarea": "x", "tamano": "M", "requisitos": [{"id": "R1", "texto": "t", "pruebas": ["test_a"]}]}),
                encoding="utf-8")
            self.assertEqual(cargar_tarea("x", Path(d)).tamano, "M")
            (t / "requisitos.json").write_text(json.dumps(
                {"tarea": "x", "tamano": "XL", "requisitos": [{"id": "R1", "texto": "t", "pruebas": ["test_a"]}]}),
                encoding="utf-8")
            with self.assertRaises(ValueError):
                cargar_tarea("x", Path(d))


class ContenedorFalso:
    """Simula /repo en memoria para probar las herramientas sin Docker."""

    def __init__(self):
        self.archivos = {"/repo/a.py": b"x = 1\nx = 1\ny = 2\n"}

    def exec(self, comando, entrada=None, timeout=60):
        if comando[:2] == ["python3", "-c"]:
            ruta = comando[3]
            if entrada is None:  # leer
                if ruta not in self.archivos:
                    return 1, b"", b"Traceback...\nFileNotFoundError: no existe\n"
                return 0, self.archivos[ruta], b""
            self.archivos[ruta] = entrada
            return 0, b"", b""
        if comando[:2] == ["bash", "-c"]:
            return 3, b"salida", b"error"
        raise AssertionError(comando)


class Herramientas(unittest.TestCase):
    def setUp(self):
        self.c = ContenedorFalso()
        self.e = EjecutorDocker(self.c)

    def llamar(self, nombre, **entrada):
        return self.e.ejecutar(Llamada("id1", nombre, entrada), timeout=10)

    def test_rutas(self):
        self.assertEqual(ruta_en_repo("club/x.py"), "/repo/club/x.py")
        self.assertEqual(ruta_en_repo("/tmp/x"), "/tmp/x")
        self.assertEqual(ruta_en_repo("./a/../b.py"), "/repo/b.py")

    def test_escribir_y_leer(self):
        self.assertFalse(self.llamar("write_file", path="n.txt", content="ñandú").es_error)
        self.assertEqual(self.llamar("read_file", path="n.txt").contenido, "ñandú")

    def test_leer_inexistente(self):
        r = self.llamar("read_file", path="nada.py")
        self.assertTrue(r.es_error)
        self.assertIn("FileNotFoundError", r.contenido)

    def test_edit_exige_una_sola_aparicion(self):
        self.assertTrue(self.llamar("edit_file", path="a.py", old_string="x = 1", new_string="x = 2").es_error)
        r = self.llamar("edit_file", path="a.py", old_string="y = 2", new_string="y = 3")
        self.assertFalse(r.es_error)
        self.assertEqual(self.c.archivos["/repo/a.py"], b"x = 1\nx = 1\ny = 3\n")

    def test_bash(self):
        r = self.llamar("bash", command="false")
        self.assertTrue(r.es_error)
        self.assertIn("código de salida: 3", r.contenido)

    def test_preguntar_al_cliente_es_un_stub(self):
        self.assertEqual(self.llamar("preguntar_al_cliente", pregunta="¿?").contenido, NO_DISPONIBLE_CLIENTE)

    def test_parametro_faltante(self):
        self.assertTrue(self.llamar("write_file", path="x").es_error)


if __name__ == "__main__":
    unittest.main()
