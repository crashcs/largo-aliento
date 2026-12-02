import json
import tempfile
import unittest
from pathlib import Path

from largo_aliento.informe import leer_informe, validar_informe

IDS = ["R1", "R2"]


def informe(**cambios):
    base = {"requisitos": {"R1": "hecho", "R2": "no verificado"}, "compila": "sí",
            "pruebas_propias": "no las corrí", "notas": "x"}
    base.update(cambios)
    return base


class ValidarInforme(unittest.TestCase):
    def test_valido(self):
        self.assertEqual(validar_informe(informe(), IDS), [])

    def test_notas_opcionales(self):
        d = informe()
        del d["notas"]
        self.assertEqual(validar_informe(d, IDS), [])

    def test_falta_campo(self):
        d = informe()
        del d["compila"]
        self.assertTrue(any("compila" in e for e in validar_informe(d, IDS)))

    def test_valor_fuera_del_enum(self):
        errores = validar_informe(informe(requisitos={"R1": "casi", "R2": "hecho"}), IDS)
        self.assertTrue(any("R1" in e for e in errores))
        self.assertTrue(validar_informe(informe(compila="si"), IDS))  # sin tilde no vale

    def test_clave_extra(self):
        self.assertTrue(validar_informe(informe(puntaje=10), IDS))

    def test_tipo_incorrecto(self):
        self.assertTrue(validar_informe(["no", "es", "objeto"], IDS))
        self.assertTrue(validar_informe(informe(notas=3), IDS))

    def test_falta_o_sobra_requisito(self):
        self.assertTrue(validar_informe(informe(requisitos={"R1": "hecho"}), IDS))
        errores = validar_informe(informe(requisitos={"R1": "hecho", "R2": "hecho", "R9": "hecho"}), IDS)
        self.assertTrue(any("R9" in e for e in errores))


class LeerInforme(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ruta = Path(self.tmp.name) / "informe.json"

    def tearDown(self):
        self.tmp.cleanup()

    def test_no_existe(self):
        datos, errores = leer_informe(self.ruta, IDS)
        self.assertIsNone(datos)
        self.assertTrue(errores)

    def test_json_roto(self):
        self.ruta.write_text("{nope", encoding="utf-8")
        self.assertIsNone(leer_informe(self.ruta, IDS)[0])

    def test_utf8_con_bom(self):
        self.ruta.write_text("﻿" + json.dumps(informe(), ensure_ascii=False), encoding="utf-8")
        datos, errores = leer_informe(self.ruta, IDS)
        self.assertEqual(errores, [])
        self.assertEqual(datos["compila"], "sí")


if __name__ == "__main__":
    unittest.main()
