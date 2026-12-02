"""Reglas de las licencias que no dependen de HTTP ni de la base."""

import re
import secrets
import string
from datetime import datetime, timezone

# El contrato de licencia (EULA) permite cada licencia en dos máquinas a la vez:
# la compu de escritorio y la notebook. Dato confirmado por el cliente.
MAX_ACTIVACIONES = 2

ALFABETO_CLAVE = string.ascii_uppercase + string.digits
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+$")


def generar_clave():
    """Cuatro grupos de cinco caracteres A-Z/0-9, con `secrets` (no se puede adivinar)."""
    return "-".join("".join(secrets.choice(ALFABETO_CLAVE) for _ in range(5)) for _ in range(4))


def normalizar_clave(texto):
    """La gente copia o tipea la clave: se acepta en minúsculas y con espacios alrededor."""
    return texto.strip().upper()


def normalizar_email(texto):
    """Email en minúsculas y sin espacios alrededor, o None si no es válido."""
    email = texto.strip().lower()
    return email if EMAIL_RE.match(email) else None


def ahora():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def motivo_de_validez(licencia, maquinas_activadas, maquina):
    """El motivo de /validar para una licencia (None si no existe). Orden: inexistente,
    revocada, no_activada, ok."""
    if licencia is None:
        return "inexistente"
    if licencia["revocada"] is not None:
        return "revocada"
    if maquina not in maquinas_activadas:
        return "no_activada"
    return "ok"
