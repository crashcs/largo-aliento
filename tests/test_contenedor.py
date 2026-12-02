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


if __name__ == "__main__":
    unittest.main()
