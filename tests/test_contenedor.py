"""Separación de la puntuación en dos contenedores (sin Docker: solo los argumentos)."""

import unittest
from pathlib import Path

from largo_aliento import contenedor as ct


def montajes(args):
    return [args[i + 1] for i, a in enumerate(args) if a == "-v"]


class Contenedores(unittest.TestCase):
    def test_pruebas_propias_no_ven_las_ocultas(self):
        args = ct.argumentos_propias("x", Path("t/propias/repo"), Path("t/propias/salida"))
        destinos = [m.rsplit(":", 2)[-1] if m.endswith(":ro") else m.rsplit(":", 1)[-1] for m in montajes(args)]
        self.assertEqual(sorted(destinos), ["/repo", "/salida"])
        self.assertNotIn("/pruebas", ct.SCRIPT_PROPIAS)
        self.assertIn("--network", args)

    def test_puntuacion_no_corre_las_pruebas_del_agente(self):
        self.assertNotIn("/repo/tests", ct.SCRIPT_PUNTUACION)
        self.assertIn("/pruebas", ct.SCRIPT_PUNTUACION)
        self.assertIn("/visibles", ct.SCRIPT_PUNTUACION)

    def test_cada_contenedor_tiene_su_copia_y_su_salida(self):
        a = ct.argumentos_propias("x", Path("t/propias/repo"), Path("t/propias/salida"))
        b = ct.argumentos_puntuacion("y", Path("t/puntuacion/repo"), Path("t/puntuacion/o"),
                                     Path("t/puntuacion/v"), Path("t/puntuacion/salida"))
        origenes_a = {m.split(":/")[0] for m in montajes(a)}
        origenes_b = {m.split(":/")[0] for m in montajes(b)}
        self.assertFalse(origenes_a & origenes_b)


class TiemposDePuntuacion(unittest.TestCase):
    def test_minimos_con_pocas_pruebas(self):
        t = ct.tiempos_puntuacion(25, 3)
        self.assertEqual((t["ocultas"], t["visibles"], t["propias"]), (300, 150, 300))

    def test_escalan_con_la_cantidad_de_pruebas(self):
        t = ct.tiempos_puntuacion(70, 20)
        self.assertGreaterEqual(t["ocultas"], 700)
        self.assertGreaterEqual(t["visibles"], 200)
        self.assertGreaterEqual(t["propias"], t["ocultas"])

    def test_docker_supera_la_suma_de_los_pasos(self):
        for n in (0, 25, 70, 400):
            t = ct.tiempos_puntuacion(n, n // 5)
            self.assertGreater(t["docker_puntuacion"], t["compila"] + t["ocultas"] + t["visibles"] + 15)
            self.assertGreater(t["docker_propias"], t["propias"] + 5)

    def test_los_scripts_llevan_los_topes(self):
        t = ct.tiempos_puntuacion(70, 20)
        args = ct.argumentos_puntuacion("y", Path("r"), Path("o"), Path("v"), Path("s"), t)
        script = args[-1]
        self.assertIn(f"timeout -k 5 {t['ocultas']} python -m pytest -p no:cacheprovider -q --rootdir=/pruebas", script)
        self.assertIn(f"timeout -k 5 {t['visibles']} python", script)
        self.assertNotIn("__T_", script)
        propias = ct.argumentos_propias("x", Path("r"), Path("s"), t)[-1]
        self.assertIn(f"timeout -k 5 {t['propias']} python", propias)
        self.assertNotIn("__T_", propias)

    def test_sin_tiempos_usa_los_minimos(self):
        self.assertNotIn("__T_", ct.argumentos_puntuacion("y", Path("r"), Path("o"), Path("v"), Path("s"))[-1])
        self.assertNotIn("__T_", ct.argumentos_propias("x", Path("r"), Path("s"))[-1])


if __name__ == "__main__":
    unittest.main()
