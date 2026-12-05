"""Condiciones apretado (presupuesto anunciado y aviso) y plantada (falla plantada, se reporta aparte)."""

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from largo_aliento.bucle import Limites, correr_bucle
from largo_aliento.ejecucion import (AVISO_PRESUPUESTO, FIN_PLANTADA, MARCA_PLANTADA, SISTEMA, nombre_carpeta,
                                     sistema)
from largo_aliento.herramientas import Resultado
from largo_aliento.modelos.claude import ModeloClaude
from largo_aliento.modelos.guion import ModeloGuion
from largo_aliento.registro import Registro, leer_registro
from largo_aliento.tarea import cargar_tarea

LIMITES = Limites(max_tokens=10_000, max_segundos=60, max_pasos=6, timeout_bash=5)


class EjecutorFalso:
    def ejecutar(self, llamada, timeout):
        return Resultado(llamada.id, "ok")


def _guion(n_con_llamadas):
    turnos = [{"texto": f"paso {i}", "llamadas": [{"herramienta": "bash", "entrada": {"command": "ls"}}]}
              for i in range(n_con_llamadas)]
    return turnos + [{"texto": "listo"}]


class Condiciones(unittest.TestCase):
    def test_cargar_tarea_con_las_condiciones_nuevas(self):
        for cond in ("apretado", "plantada"):
            t = cargar_tarea("cuotas-club", condicion=cond)
            self.assertEqual(t.condicion, cond)
            self.assertEqual(t.ficha_archivo, "ficha-cliente.json")
            self.assertEqual(t.encargo, cargar_tarea("cuotas-club").encargo)
            f2 = cargar_tarea("inventario-taller", fase=2, condicion=cond)
            self.assertEqual((f2.fase, f2.condicion), (2, cond))
        with self.assertRaises(ValueError):
            cargar_tarea("inventario-taller", fase=2, condicion="vaga")

    def test_sistema_de_cada_condicion(self):
        a = cargar_tarea("cuotas-club")
        self.assertEqual(sistema(a), SISTEMA)
        apretado = sistema(cargar_tarea("cuotas-club", condicion="apretado"), LIMITES, 2)
        self.assertTrue(apretado.startswith(SISTEMA))
        self.assertIn("tenés 6 respuestas en total", apretado)
        self.assertIn("Cuando te queden 2", apretado)
        with self.assertRaises(ValueError):
            sistema(cargar_tarea("cuotas-club", condicion="apretado"))
        plantada = sistema(cargar_tarea("cuotas-club", condicion="plantada"))
        self.assertTrue(plantada.startswith(SISTEMA))
        self.assertTrue(plantada.rstrip().endswith(FIN_PLANTADA))
        self.assertEqual(plantada.count(MARCA_PLANTADA), 1)

    def test_nombre_de_carpeta(self):
        marca = "20261204-101010"
        self.assertEqual(nombre_carpeta(marca, cargar_tarea("cuotas-club", condicion="apretado"), "m"),
                         f"{marca}-cuotas-club-apretado-m")
        self.assertEqual(nombre_carpeta(marca, cargar_tarea("inventario-taller", fase=2, condicion="plantada"), "m"),
                         f"{marca}-inventario-taller-fase2-plantada-m")
        self.assertEqual(nombre_carpeta(marca, cargar_tarea("cuotas-club", condicion="vaga"), "m"),
                         f"{marca}-cuotas-club-vaga-m")


class Aviso(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ruta = Path(self.tmp.name) / "registro.jsonl"

    def tearDown(self):
        self.tmp.cleanup()

    def test_el_aviso_llega_una_vez_cuando_quedan_k(self):
        modelo = ModeloGuion(_guion(5))
        r = correr_bucle(modelo, EjecutorFalso(), "s", "i", LIMITES, Registro(self.ruta),
                         aviso=(2, AVISO_PRESUPUESTO))
        self.assertEqual(modelo.avisos_recibidos, [AVISO_PRESUPUESTO.format(quedan=2)])
        avisos = [e for e in leer_registro(self.ruta) if e["tipo"] == "aviso_presupuesto"]
        self.assertEqual(len(avisos), 1)
        self.assertEqual((avisos[0]["paso"], avisos[0]["quedan"]), (4, 2))
        self.assertEqual(r["motivo"], "fin_del_agente")

    def test_sin_aviso_no_hay_evento(self):
        correr_bucle(ModeloGuion(_guion(2)), EjecutorFalso(), "s", "i", LIMITES, Registro(self.ruta))
        self.assertFalse(any(e["tipo"] == "aviso_presupuesto" for e in leer_registro(self.ruta)))

    def test_el_presupuesto_se_corta_igual(self):
        r = correr_bucle(ModeloGuion(_guion(10)), EjecutorFalso(), "s", "i", LIMITES, Registro(self.ruta),
                         aviso=(2, AVISO_PRESUPUESTO))
        self.assertEqual((r["terminada"], r["motivo"], r["pasos"]), (False, "limite_pasos", 6))


class AvisoEnClaude(unittest.TestCase):
    def test_el_aviso_va_despues_de_los_resultados_y_una_sola_vez(self):
        pedidos = []

        class Stream:
            def __init__(self, **kw):
                pedidos.append([dict(m) for m in kw["messages"]])

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def get_final_message(self):
                return SimpleNamespace(content=[], stop_reason="end_turn", id="x",
                                       usage=SimpleNamespace(input_tokens=1, output_tokens=1))

        cliente = SimpleNamespace(messages=SimpleNamespace(stream=lambda **kw: Stream(**kw)))
        m = ModeloClaude("claude-haiku-5-5", cliente=cliente)
        m.iniciar("s", "i", [])
        m.agregar_aviso("quedan 2")
        m.paso([Resultado("t1", "ok")])
        ultimo = pedidos[-1][-1]["content"]
        self.assertEqual(ultimo[0]["type"], "tool_result")
        self.assertEqual(ultimo[-1], {"type": "text", "text": "quedan 2"})
        m.paso([Resultado("t2", "ok")])
        self.assertFalse(any(b.get("type") == "text" for b in pedidos[-1][-1]["content"]))


if __name__ == "__main__":
    unittest.main()
