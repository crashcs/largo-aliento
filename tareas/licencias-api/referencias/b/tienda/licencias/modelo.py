"""Licencia y activación como objetos, con su forma JSON."""

from dataclasses import dataclass, field


@dataclass
class Activacion:
    maquina: str
    desde: str

    def a_dict(self):
        return {"maquina": self.maquina, "desde": self.desde}


@dataclass
class Licencia:
    clave: str
    producto: str
    email: str
    creada: str
    revocada: str | None = None
    motivo_revocacion: str | None = None
    activaciones: list[Activacion] = field(default_factory=list)

    @property
    def esta_revocada(self):
        return self.revocada is not None

    def tiene_activada(self, maquina):
        return any(a.maquina == maquina for a in self.activaciones)

    def a_dict(self, max_activaciones):
        return {
            "clave": self.clave,
            "producto": self.producto,
            "email": self.email,
            "estado": "revocada" if self.esta_revocada else "activa",
            "creada": self.creada,
            "revocada": self.revocada,
            "motivo_revocacion": self.motivo_revocacion,
            "max_activaciones": max_activaciones,
            "activaciones": [a.a_dict() for a in self.activaciones],
        }
