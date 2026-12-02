"""Reglas de las licencias. No sabe nada de HTTP: avisa con excepciones propias."""

import re
import secrets
import string
import threading
from datetime import datetime, timezone

from .modelo import Activacion, Licencia
from .repositorio import ClaveRepetida, RepositorioLicencias

# Lo que dice el contrato de licencia (EULA): dos máquinas a la vez por licencia,
# la de escritorio y la notebook. Lo confirmó el cliente.
MAX_ACTIVACIONES = 2

_ALFABETO = string.ascii_uppercase + string.digits
_EMAIL = re.compile(r"[^@\s]+@[^@\s]+")

# Activar cuenta y agrega en dos pasos; el candado evita que dos pedidos a la vez
# se pasen del máximo (el servidor atiende cada pedido en un hilo).
_candado_activar = threading.Lock()


class ErrorLicencias(Exception):
    pass


class DatoInvalido(ErrorLicencias):
    pass


class ProductoInexistente(ErrorLicencias):
    pass


class LicenciaInexistente(ErrorLicencias):
    pass


class LicenciaRevocada(ErrorLicencias):
    pass


class SinLugar(ErrorLicencias):
    pass


class MaquinaNoActivada(ErrorLicencias):
    pass


class YaRevocada(ErrorLicencias):
    pass


def normalizar_clave(clave: str) -> str:
    return clave.strip().upper()


def normalizar_email(email: str) -> str:
    return email.strip().lower()


def _ahora():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _nueva_clave():
    return "-".join("".join(secrets.choice(_ALFABETO) for _ in range(5)) for _ in range(4))


class ServicioLicencias:
    def __init__(self, repo: RepositorioLicencias, max_activaciones: int = MAX_ACTIVACIONES, reloj=_ahora):
        self.repo = repo
        self.max_activaciones = max_activaciones
        self.reloj = reloj

    # --- administración -------------------------------------------------------

    def crear(self, producto: str, email: str) -> Licencia:
        email = normalizar_email(email)
        if not _EMAIL.fullmatch(email):
            raise DatoInvalido("email inválido: tiene que tener una @, algo antes y después, y ningún espacio")
        if not self.repo.existe_producto(producto):
            raise ProductoInexistente(f"no existe el producto {producto}")
        for _ in range(5):
            licencia = Licencia(_nueva_clave(), producto, email, self.reloj())
            try:
                self.repo.agregar(licencia)
                return licencia
            except ClaveRepetida:
                continue
        raise RuntimeError("no se pudo generar una clave que no exista")

    def obtener(self, clave: str) -> Licencia:
        licencia = self.repo.obtener(normalizar_clave(clave))
        if licencia is None:
            raise LicenciaInexistente("no existe una licencia con esa clave")
        return licencia

    def revocar(self, clave: str, motivo: str) -> Licencia:
        licencia = self.obtener(clave)
        if licencia.esta_revocada:
            raise YaRevocada(f"la licencia ya estaba revocada el {licencia.revocada}")
        self.repo.guardar_revocacion(licencia.clave, self.reloj(), motivo)
        return self.obtener(licencia.clave)

    def de_cliente(self, email: str) -> tuple[str, list[Licencia]]:
        email = normalizar_email(email)
        return email, self.repo.de_email(email)

    # --- app --------------------------------------------------------------------

    def activar(self, clave: str, maquina: str) -> Licencia:
        with _candado_activar:
            licencia = self.obtener(clave)
            if licencia.esta_revocada:
                raise LicenciaRevocada("la licencia fue revocada")
            if licencia.tiene_activada(maquina):
                return licencia
            if len(licencia.activaciones) >= self.max_activaciones:
                raise SinLugar(f"la licencia ya está activada en {self.max_activaciones} máquinas; "
                               "hay que desactivar una antes")
            self.repo.guardar_activacion(licencia.clave, Activacion(maquina, self.reloj()))
            return self.obtener(licencia.clave)

    def desactivar(self, clave: str, maquina: str) -> Licencia:
        licencia = self.obtener(clave)
        if not licencia.tiene_activada(maquina):
            raise MaquinaNoActivada("esa máquina no está activada en esta licencia")
        self.repo.borrar_activacion(licencia.clave, maquina)
        return self.obtener(licencia.clave)

    def validar(self, clave: str, maquina: str) -> str:
        """Motivo: inexistente, revocada, no_activada u ok (en ese orden de prioridad)."""
        licencia = self.repo.obtener(normalizar_clave(clave))
        if licencia is None:
            return "inexistente"
        if licencia.esta_revocada:
            return "revocada"
        if not licencia.tiene_activada(maquina):
            return "no_activada"
        return "ok"
