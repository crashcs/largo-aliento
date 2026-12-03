"""El adaptador de Claude con un cliente falso: forma de los pedidos y de las respuestas.
No hace llamadas de red."""

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as NS

from largo_aliento.herramientas import DEFINICIONES, Resultado
from largo_aliento.modelos.claude import ModeloClaude, leer_clave


class Bloque(NS):
    def to_dict(self):
        return dict(self.__dict__)


def respuesta(contenido, stop, uso):
    return NS(id="msg_1", content=contenido, stop_reason=stop, usage=NS(**uso))


class ClienteFalso:
    def __init__(self, respuestas):
        self.respuestas = list(respuestas)
        self.pedidos = []
        self.messages = self

    def create(self, **kw):
        # Copia superficial de la lista: la conversación sigue creciendo después.
        self.pedidos.append({**kw, "messages": list(kw["messages"])})
        return self.respuestas.pop(0)

    def stream(self, **kw):
        final = self.create(**kw)

        class _Stream:
            def __enter__(self_s):
                return self_s

            def __exit__(self_s, *a):
                return False

            def get_final_message(self_s):
                return final

        return _Stream()


class AdaptadorClaude(unittest.TestCase):
    def test_pedido_y_respuesta(self):
        pensamiento = Bloque(type="thinking", thinking="", signature="sig")
        uso_tool = Bloque(type="tool_use", id="toolu_1", name="bash", input={"command": "ls"})
        cliente = ClienteFalso([
            respuesta([pensamiento, Bloque(type="text", text="Miro."), uso_tool], "tool_use",
                      {"input_tokens": 100, "output_tokens": 20, "cache_creation_input_tokens": 50,
                       "cache_read_input_tokens": None}),
            respuesta([Bloque(type="text", text="Listo.")], "end_turn",
                      {"input_tokens": 10, "output_tokens": 5, "cache_creation_input_tokens": 0,
                       "cache_read_input_tokens": 150}),
        ])
        m = ModeloClaude(cliente=cliente)
        m.iniciar("sistema", "encargo", DEFINICIONES)

        t1 = m.paso(None)
        self.assertEqual(t1.texto, "Miro.")
        self.assertEqual([(l.id, l.nombre, l.entrada) for l in t1.llamadas], [("toolu_1", "bash", {"command": "ls"})])
        self.assertEqual(t1.uso, {"input_tokens": 100, "output_tokens": 20,
                                  "cache_creation_input_tokens": 50, "cache_read_input_tokens": 0})

        p1 = cliente.pedidos[0]
        self.assertEqual(p1["model"], "claude-sonnet-5-5")
        self.assertEqual(p1["system"], "sistema")
        self.assertEqual(p1["messages"], [{"role": "user", "content": "encargo"}])
        self.assertTrue(all(h["strict"] and h["input_schema"]["additionalProperties"] is False for h in p1["tools"]))
        for prohibido in ("thinking", "temperature", "tool_choice", "fallbacks"):
            self.assertNotIn(prohibido, p1)

        t2 = m.paso([Resultado("toolu_1", "salida", True)])
        self.assertEqual((t2.texto, t2.llamadas, t2.stop_reason), ("Listo.", [], "end_turn"))
        mensajes = cliente.pedidos[1]["messages"]
        # El turno del asistente vuelve sin tocar (incluido el bloque thinking).
        self.assertEqual(mensajes[1], {"role": "assistant", "content": [pensamiento, Bloque(type="text", text="Miro."), uso_tool]})
        self.assertEqual(mensajes[2], {"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": "toolu_1", "content": "salida", "is_error": True}]})


class LeerClave(unittest.TestCase):
    def test_desde_entorno(self):
        self.assertEqual(leer_clave({"ANTHROPIC_API_KEY": " abc "}, Path("no-existe")), "abc")

    def test_desde_env_archivo(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = Path(tmp, ".env")
            env.write_text('OTRA=1\nANTHROPIC_API_KEY="xyz"\n', encoding="utf-8")
            self.assertEqual(leer_clave({}, env), "xyz")

    def test_sin_clave_falla_antes_de_crear_el_cliente(self):
        with self.assertRaises(RuntimeError):
            leer_clave({}, Path("no-existe"))



class TurnoCortado(unittest.TestCase):
    def test_descarta_el_turno_cortado_y_avisa(self):
        from largo_aliento.modelos.base import AVISO_CORTE
        uso = {"input_tokens": 1, "output_tokens": 1, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0}
        trunca = Bloque(type="tool_use", id="toolu_x", name="write_file", input={})
        cliente = ClienteFalso([respuesta([trunca], "max_tokens", uso), respuesta([trunca], "max_tokens", uso),
                                respuesta([Bloque(type="text", text="ok")], "end_turn", uso)])
        m = ModeloClaude(cliente=cliente)
        m.iniciar("sistema", "encargo", DEFINICIONES)
        self.assertEqual(m.paso(None).stop_reason, "max_tokens")
        m.descartar_turno_cortado()
        m.paso(None)
        m.descartar_turno_cortado()
        m.paso(None)
        ultimo = cliente.pedidos[-1]["messages"]
        # Un solo mensaje del usuario, sin el turno truncado y con un único aviso.
        self.assertEqual([x["role"] for x in ultimo], ["user"])
        textos = [b["text"] for b in ultimo[0]["content"]]
        self.assertEqual(textos, ["encargo", AVISO_CORTE])
        self.assertEqual(cliente.pedidos[0]["max_tokens"], 32000)

if __name__ == "__main__":
    unittest.main()
