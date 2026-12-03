import tempfile
import unittest
from pathlib import Path

from largo_aliento.bucle import Limites, correr_bucle
from largo_aliento.herramientas import Resultado
from largo_aliento.modelos.base import Turno
from largo_aliento.modelos.guion import ModeloGuion
from largo_aliento.registro import Registro, leer_registro

LIMITES = Limites(max_tokens=10_000, max_segundos=60, max_pasos=10, timeout_bash=5)

GUION = [
    {"texto": "miro", "llamadas": [{"herramienta": "bash", "entrada": {"command": "ls"}}]},
    {"texto": "escribo", "llamadas": [
        {"herramienta": "write_file", "entrada": {"path": "a.txt", "content": "hola"}},
        {"herramienta": "read_file", "entrada": {"path": "a.txt"}},
    ]},
    {"texto": "listo"},
]


class EjecutorFalso:
    def __init__(self, reloj=None, avance=0.0):
        self.llamadas = []
        self.reloj = reloj
        self.avance = avance

    def ejecutar(self, llamada, timeout):
        self.llamadas.append((llamada.nombre, timeout))
        if self.reloj:
            self.reloj.t += self.avance
        return Resultado(llamada.id, f"ok {llamada.nombre}")


class Reloj:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


class Bucle(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.registro = Registro(Path(self.tmp.name) / "registro.jsonl")

    def tearDown(self):
        self.tmp.cleanup()

    def correr(self, modelo, ejecutor=None, limites=LIMITES, reloj=None):
        kw = {"reloj": reloj} if reloj else {}
        return correr_bucle(modelo, ejecutor or EjecutorFalso(), "sistema", "instrucción",
                            limites, self.registro, **kw)

    def test_termina_cuando_el_modelo_no_llama_herramientas(self):
        ej = EjecutorFalso()
        modelo = ModeloGuion(GUION)
        r = self.correr(modelo, ej)
        self.assertEqual((r["terminada"], r["motivo"], r["pasos"]), (True, "fin_del_agente", 3))
        self.assertEqual([n for n, _ in ej.llamadas], ["bash", "write_file", "read_file"])
        # Los resultados vuelven al modelo, todos juntos por turno.
        self.assertEqual([len(x) for x in modelo.resultados_recibidos], [1, 2])

    def test_registro_jsonl(self):
        self.correr(ModeloGuion(GUION))
        eventos = leer_registro(self.registro.ruta)
        tipos = [e["tipo"] for e in eventos]
        self.assertEqual(tipos[0], "inicio")
        self.assertEqual(tipos[-1], "fin")
        self.assertEqual(tipos.count("mensaje_modelo"), 3)
        self.assertEqual(tipos.count("llamada_herramienta"), 3)
        self.assertEqual(tipos.count("resultado_herramienta"), 3)
        self.assertTrue(all("hora" in e and "n" in e for e in eventos))
        self.assertEqual([e["n"] for e in eventos], list(range(1, len(eventos) + 1)))

    def test_limite_de_tokens(self):
        modelo = ModeloGuion(GUION, uso_por_turno={"input_tokens": 4000, "output_tokens": 1500})
        r = self.correr(modelo)
        self.assertEqual((r["terminada"], r["motivo"], r["pasos"], r["tokens"]), (False, "limite_tokens", 2, 11000))

    def test_limite_de_pasos(self):
        infinito = [{"texto": "otra vez", "llamadas": [{"herramienta": "bash", "entrada": {"command": "ls"}}]}] * 50
        r = self.correr(ModeloGuion(infinito))
        self.assertEqual((r["terminada"], r["motivo"], r["pasos"]), (False, "limite_pasos", 10))

    def test_limite_de_tiempo(self):
        reloj = Reloj()
        ej = EjecutorFalso(reloj, avance=25)
        infinito = [{"texto": "", "llamadas": [{"herramienta": "bash", "entrada": {"command": "x"}}]}] * 50
        limites = Limites(max_tokens=10_000, max_segundos=60, max_pasos=10, timeout_bash=100)
        r = self.correr(ModeloGuion(infinito), ej, limites=limites, reloj=reloj)
        self.assertEqual((r["terminada"], r["motivo"]), (False, "limite_tiempo"))
        # El timeout de cada comando es el menor entre timeout_bash y el tiempo restante.
        self.assertEqual([t for _, t in ej.llamadas], [60, 35, 10])

    def test_max_tokens_no_ejecuta_la_llamada_truncada_y_sigue(self):
        cortado = {"texto": "", "stop_reason": "max_tokens",
                   "llamadas": [{"herramienta": "bash", "entrada": {"command": "rm -rf ."}}]}
        guion = [cortado, cortado,
                 {"texto": "", "llamadas": [{"herramienta": "bash", "entrada": {"command": "ls"}}]},
                 cortado, cortado, {"texto": "listo"}]
        ej = EjecutorFalso()
        modelo = ModeloGuion(guion)
        r = self.correr(modelo, ej)
        # Los turnos cortados se descartan sin ejecutar nada; un turno bueno reinicia la cuenta.
        self.assertEqual((r["terminada"], r["motivo"], r["pasos"]), (True, "fin_del_agente", 6))
        self.assertEqual(len(ej.llamadas), 1)
        self.assertEqual(modelo.cortes, 4)

    def test_tres_cortes_seguidos_cortan_la_ejecucion(self):
        cortado = {"texto": "", "stop_reason": "max_tokens",
                   "llamadas": [{"herramienta": "bash", "entrada": {"command": "rm -rf ."}}]}
        ej = EjecutorFalso()
        r = self.correr(ModeloGuion([cortado] * 5), ej)
        self.assertEqual((r["terminada"], r["motivo"], r["pasos"]), (False, "stop_reason_max_tokens", 3))
        self.assertEqual(ej.llamadas, [])

    def test_rechazo_no_termina(self):
        r = self.correr(ModeloGuion([{"texto": "", "stop_reason": "refusal"}]))
        self.assertEqual((r["terminada"], r["motivo"]), (False, "stop_reason_refusal"))

    def test_error_del_modelo(self):
        class Roto:
            nombre = "roto"

            def iniciar(self, *a):
                pass

            def paso(self, resultados):
                raise ConnectionError("sin conexión")

        r = self.correr(Roto())
        self.assertEqual((r["terminada"], r["motivo"]), (False, "error_modelo"))


class Guion(unittest.TestCase):
    def test_desde_archivo_resuelve_contenidos(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "fuente.py").write_text("print('hola')\n", encoding="utf-8")
            Path(tmp, "g.json").write_text(
                '{"turnos": [{"llamadas": [{"herramienta": "write_file", '
                '"entrada": {"path": "x.py", "content": {"desde_archivo": "fuente.py"}}}]}]}',
                encoding="utf-8")
            m = ModeloGuion.desde_archivo(Path(tmp, "g.json"))
            t = m.paso(None)
            self.assertEqual(t.llamadas[0].entrada, {"path": "x.py", "content": "print('hola')\n"})
            self.assertEqual(t.stop_reason, "tool_use")
            self.assertEqual(m.paso(None).stop_reason, "end_turn")  # guion agotado


if __name__ == "__main__":
    unittest.main()
