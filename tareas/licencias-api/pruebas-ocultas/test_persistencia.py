"""R12: todo queda en el archivo de --db y sobrevive a un reinicio."""

from conftest import es_error


# "si reiniciamos el servicio con la misma base, no se pierde nada (licencias, ...)"
def test_persisten_las_licencias_al_reiniciar(srv):
    lic = srv.licencia(email="ana@ejemplo.com", producto="pentagrama")
    srv.reiniciar()
    assert srv.consultar(lic["clave"]) == lic


# "... activaciones ..."
def test_persisten_las_activaciones_al_reiniciar(srv):
    lic = srv.licencia()
    srv.activar(lic["clave"], "PC-ANA")
    antes = srv.consultar(lic["clave"])
    srv.reiniciar()
    assert srv.consultar(lic["clave"]) == antes
    r = srv.app("/validar", {"clave": lic["clave"], "maquina": "PC-ANA"})
    assert r.estado == 200 and r.datos == {"valida": True, "motivo": "ok"}, r


# "Todo se guarda en el archivo de --db": otra base no ve las licencias y la original sí.
def test_las_licencias_van_en_el_archivo_de_db(srv, tmp_path):
    lic = srv.licencia()
    original = srv.ruta_db
    srv.reiniciar(tmp_path / "otra.db")
    srv.productos()
    assert es_error(srv.admin("GET", f"/licencias/{lic['clave']}"), 404)
    srv.reiniciar(original)
    assert srv.consultar(lic["clave"]) == lic
