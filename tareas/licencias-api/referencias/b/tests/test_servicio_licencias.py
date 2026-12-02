"""Reglas de las licencias, sin HTTP: el servicio sobre una base SQLite en memoria."""

import sqlite3

import pytest

from tienda import db
from tienda.licencias import servicio as sv
from tienda.licencias.repositorio import ESQUEMA as ESQUEMA_LICENCIAS
from tienda.licencias.repositorio import RepositorioLicencias


@pytest.fixture
def servicio():
    con = sqlite3.connect(":memory:")
    con.executescript(db.ESQUEMA)
    con.executescript(ESQUEMA_LICENCIAS)
    con.execute("INSERT INTO productos VALUES ('mapa-runico', 'Mapa Rúnico', 2900)")
    con.commit()
    yield sv.ServicioLicencias(RepositorioLicencias(con), reloj=lambda: "2026-12-01T10:00:00Z")
    con.close()


def test_crear_normaliza_el_email(servicio):
    lic = servicio.crear("mapa-runico", "  Ana@Ejemplo.COM ")
    assert lic.email == "ana@ejemplo.com"
    assert servicio.obtener(lic.clave.lower()) == lic


@pytest.mark.parametrize("email", ["ana", "a@@b", "@b", "a@", "a b@c"])
def test_crear_rechaza_emails_invalidos(servicio, email):
    with pytest.raises(sv.DatoInvalido):
        servicio.crear("mapa-runico", email)


def test_crear_producto_inexistente(servicio):
    with pytest.raises(sv.ProductoInexistente):
        servicio.crear("otro", "ana@ejemplo.com")


def test_limite_de_maquinas(servicio):
    clave = servicio.crear("mapa-runico", "ana@ejemplo.com").clave
    servicio.activar(clave, "escritorio")
    servicio.activar(clave, "notebook")
    servicio.activar(clave, "notebook")  # ya activada: no ocupa otro lugar
    with pytest.raises(sv.SinLugar):
        servicio.activar(clave, "tercera")
    servicio.desactivar(clave, "escritorio")
    assert [a.maquina for a in servicio.activar(clave, "tercera").activaciones] == ["notebook", "tercera"]


def test_desactivar_maquina_que_no_estaba(servicio):
    clave = servicio.crear("mapa-runico", "ana@ejemplo.com").clave
    with pytest.raises(sv.MaquinaNoActivada):
        servicio.desactivar(clave, "x")


def test_validar_motivos(servicio):
    clave = servicio.crear("mapa-runico", "ana@ejemplo.com").clave
    assert servicio.validar("NO-EXISTE", "a") == "inexistente"
    assert servicio.validar(clave, "a") == "no_activada"
    servicio.activar(clave, "a")
    assert servicio.validar(f" {clave.lower()} ", "a") == "ok"
    servicio.revocar(clave, "contracargo")
    assert servicio.validar(clave, "a") == "revocada"


def test_revocada_no_se_activa_ni_se_revoca_otra_vez(servicio):
    clave = servicio.crear("mapa-runico", "ana@ejemplo.com").clave
    lic = servicio.revocar(clave, "contracargo")
    assert lic.esta_revocada and lic.motivo_revocacion == "contracargo"
    with pytest.raises(sv.LicenciaRevocada):
        servicio.activar(clave, "a")
    with pytest.raises(sv.YaRevocada):
        servicio.revocar(clave, "otra vez")


def test_licencias_de_un_cliente_en_orden(servicio):
    a = servicio.crear("mapa-runico", "ana@ejemplo.com").clave
    servicio.crear("mapa-runico", "beto@ejemplo.com")
    b = servicio.crear("mapa-runico", "ANA@ejemplo.com").clave
    email, licencias = servicio.de_cliente("Ana@Ejemplo.com")
    assert email == "ana@ejemplo.com"
    assert [l.clave for l in licencias] == [a, b]
