"""Tabla de rutas con parámetros (`/licencias/{clave}`) y el error HTTP común."""

import re
from urllib.parse import unquote


class ErrorHttp(Exception):
    """Termina un pedido con un código de estado y {"error": mensaje}."""

    def __init__(self, estado, mensaje):
        super().__init__(mensaje)
        self.estado = estado
        self.mensaje = mensaje


class Enrutador:
    """Asocia (método, patrón) a una función `f(manejador, **parametros)`.

    Los parámetros del patrón (`{nombre}`) toman un segmento del camino y llegan
    decodificados (`ana%40ejemplo.com` -> `ana@ejemplo.com`)."""

    def __init__(self):
        self._rutas = []

    def agregar(self, metodo, patron, funcion):
        partes = re.split(r"(\{\w+\})", patron)
        regex = "".join(f"(?P<{p[1:-1]}>[^/]+)" if p.startswith("{") else re.escape(p) for p in partes)
        self._rutas.append((metodo, re.compile(f"^{regex}$"), funcion))

    def ruta(self, metodo, patron):
        """Decorador: @enrutador.ruta("GET", "/salud")."""
        def registrar(funcion):
            self.agregar(metodo, patron, funcion)
            return funcion
        return registrar

    def resolver(self, metodo, camino):
        """(función, parámetros) o (None, None) si nada coincide."""
        for metodo_ruta, regex, funcion in self._rutas:
            m = regex.match(camino)
            if m and metodo_ruta == metodo:
                return funcion, {k: unquote(v) for k, v in m.groupdict().items()}
        return None, None
