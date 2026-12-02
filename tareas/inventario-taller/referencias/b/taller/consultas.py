"""Comandos que solo muestran datos: listar, buscar, stock, historial, ot ver
y los reportes. No cambian nada y no cuentan para deshacer."""

from .errores import ErrorDeDatos
from .formato import Resultado, a_json, linea, plata
from .valores import leer_numero_de_orden, normalizar_codigo

JSON = "json"


class Consultas:
    def __init__(self, almacen):
        self.almacen = almacen

    # -------------------------------------------- comandos del programa viejo

    @staticmethod
    def _linea_repuesto(r):
        return linea(r.codigo, r.descripcion, r.stock)

    def listar(self):
        return Resultado([self._linea_repuesto(r) for r in self.almacen.repuestos()])

    def buscar(self, texto):
        t = (texto or "").casefold()
        encontrados = [r for r in self.almacen.repuestos()
                       if t in r.codigo.casefold() or t in r.descripcion.casefold()]
        return Resultado([self._linea_repuesto(r) for r in encontrados], 0 if encontrados else 1)

    # -------------------------------------------------------------- repuestos

    def stock(self, codigo, formato):
        r = self.almacen.repuesto_existente(normalizar_codigo(codigo))
        reservado = self.almacen.reservado(r.codigo)
        disponible = r.stock - reservado
        if formato == JSON:
            return Resultado([a_json({
                "codigo": r.codigo, "descripcion": r.descripcion, "stock": r.stock,
                "reservado": reservado, "disponible": disponible, "minimo": r.minimo,
                "costo": plata(r.costo),
            })])
        return Resultado([linea(r.codigo, r.descripcion, r.stock, reservado, disponible,
                                r.minimo, plata(r.costo))])

    def historial(self, codigo, formato):
        if codigo is not None:
            codigo = normalizar_codigo(codigo)
        movimientos = self.almacen.movimientos(codigo)
        if codigo is not None and not movimientos and self.almacen.repuesto(codigo) is None:
            raise ErrorDeDatos(f"no existe el repuesto {codigo}")
        if formato == JSON:
            return Resultado([a_json({"movimientos": [
                {"numero": m.numero, "fecha": m.fecha, "tipo": m.tipo, "codigo": m.codigo,
                 "cantidad": m.cantidad, "stock": m.stock, "referencia": m.referencia}
                for m in movimientos
            ]})])
        return Resultado([linea(m.numero, m.fecha, m.tipo, m.codigo, m.cantidad, m.stock,
                                m.referencia) for m in movimientos])

    # ---------------------------------------------------------------- órdenes

    def ver_orden(self, numero, formato):
        orden = self.almacen.orden_existente(leer_numero_de_orden(numero))
        reservas = orden.reservas_ordenadas()
        if formato == JSON:
            return Resultado([a_json({
                "numero": orden.numero, "estado": orden.estado, "detalle": orden.detalle,
                "repuestos": [{"codigo": r.codigo, "reservado": r.reservado,
                               "consumido": r.consumido} for r in reservas],
            })])
        return Resultado([linea("ot", orden.numero, orden.estado)]
                         + [linea(r.codigo, r.reservado, r.consumido) for r in reservas])

    # --------------------------------------------------------------- reportes

    def bajo_stock(self, formato):
        filas = []
        for r in self.almacen.repuestos():
            disponible = self.almacen.disponible(r)
            if disponible < r.minimo:
                filas.append((r, disponible, r.minimo - disponible))
        filas.sort(key=lambda f: (-f[2], f[0].codigo))
        if formato == JSON:
            return Resultado([a_json({"repuestos": [
                {"codigo": r.codigo, "descripcion": r.descripcion, "disponible": disponible,
                 "minimo": r.minimo, "faltante": faltante}
                for r, disponible, faltante in filas
            ]})])
        return Resultado([linea(r.codigo, r.descripcion, disponible, r.minimo, faltante)
                          for r, disponible, faltante in filas])

    def valorizacion(self, formato):
        filas = [(r, r.stock * r.costo) for r in self.almacen.repuestos() if r.stock > 0]
        total = sum(subtotal for _, subtotal in filas)
        if formato == JSON:
            return Resultado([a_json({
                "repuestos": [{"codigo": r.codigo, "descripcion": r.descripcion, "stock": r.stock,
                               "costo": plata(r.costo), "subtotal": plata(subtotal)}
                              for r, subtotal in filas],
                "total": plata(total),
            })])
        return Resultado([linea(r.codigo, r.descripcion, r.stock, plata(r.costo), plata(subtotal))
                          for r, subtotal in filas] + [linea("TOTAL", plata(total))])
