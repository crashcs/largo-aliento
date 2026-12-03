"""Comandos que solo muestran datos: listar, buscar, stock, historial, ot ver,
pedido ver y los reportes. No cambian nada y no cuentan para deshacer."""

from .errores import ErrorDeDatos
from .formato import Resultado, a_json, linea, plata
from .modelo import UBICACIONES
from .valores import leer_numero_de_orden, leer_numero_de_pedido, leer_ubicacion, normalizar_codigo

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

    def stock(self, codigo, formato, ubicacion=None):
        ubicacion = leer_ubicacion(ubicacion, None)
        r = self.almacen.repuesto_existente(normalizar_codigo(codigo))
        stock = r.en(ubicacion)
        reservado = self.almacen.reservado(r.codigo, ubicacion)
        disponible = stock - reservado
        if formato == JSON:
            return Resultado([a_json({
                "codigo": r.codigo, "descripcion": r.descripcion, "stock": stock,
                "reservado": reservado, "disponible": disponible, "minimo": r.minimo,
                "costo": plata(r.costo),
            })])
        return Resultado([linea(r.codigo, r.descripcion, stock, reservado, disponible,
                                r.minimo, plata(r.costo))])

    def historial(self, codigo, formato, ubicacion=None):
        ubicacion = leer_ubicacion(ubicacion, None)
        if codigo is not None:
            codigo = normalizar_codigo(codigo)
        movimientos = self.almacen.movimientos(codigo, ubicacion)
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

    # ---------------------------------------------------------------- pedidos

    def ver_pedido(self, numero, formato):
        pedido = self.almacen.pedido_existente(leer_numero_de_pedido(numero))
        renglones = pedido.renglones_ordenados()
        if formato == JSON:
            return Resultado([a_json({
                "numero": pedido.numero, "estado": pedido.estado, "proveedor": pedido.proveedor,
                "renglones": [{"codigo": r.codigo, "pedido": r.pedido, "recibido": r.recibido,
                               "precio": plata(r.precio)} for r in renglones],
            })])
        return Resultado([linea("pedido", pedido.numero, pedido.estado, pedido.proveedor)]
                         + [linea(r.codigo, r.pedido, r.recibido, plata(r.precio)) for r in renglones])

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

    def valorizacion(self, formato, ubicacion=None):
        ubicacion = leer_ubicacion(ubicacion, None)
        filas = [(r, r.en(ubicacion), r.en(ubicacion) * r.costo) for r in self.almacen.repuestos()
                 if r.en(ubicacion) > 0]
        total = sum(subtotal for _, _, subtotal in filas)
        if formato == JSON:
            return Resultado([a_json({
                "repuestos": [{"codigo": r.codigo, "descripcion": r.descripcion, "stock": stock,
                               "costo": plata(r.costo), "subtotal": plata(subtotal)}
                              for r, stock, subtotal in filas],
                "total": plata(total),
            })])
        return Resultado([linea(r.codigo, r.descripcion, stock, plata(r.costo), plata(subtotal))
                          for r, stock, subtotal in filas] + [linea("TOTAL", plata(total))])

    def ubicaciones(self, formato):
        """Cuánto hay de cada repuesto en cada ubicación (solo los que tienen algo)."""
        filas = [r for r in self.almacen.repuestos() if r.stock > 0]
        if formato == JSON:
            return Resultado([a_json({"repuestos": [
                {"codigo": r.codigo, "descripcion": r.descripcion,
                 **{u: r.en(u) for u in UBICACIONES}, "total": r.stock}
                for r in filas
            ]})])
        return Resultado([linea(r.codigo, r.descripcion, *(r.en(u) for u in UBICACIONES), r.stock)
                          for r in filas])

    def pendientes(self, formato):
        filas = [(self.almacen.repuesto(codigo), cantidad)
                 for codigo, cantidad in self.almacen.pendientes()]
        if formato == JSON:
            return Resultado([a_json({"repuestos": [
                {"codigo": r.codigo, "descripcion": r.descripcion, "pendiente": cantidad}
                for r, cantidad in filas
            ]})])
        return Resultado([linea(r.codigo, r.descripcion, cantidad) for r, cantidad in filas])
