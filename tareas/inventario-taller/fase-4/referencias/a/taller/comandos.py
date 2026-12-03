"""Un función por comando. Reciben la conexión (ya dentro de una transacción)
y los argumentos, y devuelven (líneas a imprimir, código de salida).

Toda modificación pasa por `recordar` antes de escribir, para que `deshacer`
pueda dejar la fila como estaba.
"""

import json

from . import listas
from .base import (CAMIONETA, DEPOSITO, TALLER, anotar, deshacer_ultima, descartar_si_vacia, empezar_operacion,
                   recordar)
from .errores import ErrorDeDatos, NoSePuede
from .valores import (leer_cantidad, leer_no_negativo, leer_precio, leer_ubicacion, normalizar_codigo, numero_ot,
                      plata)


# --- lecturas -----------------------------------------------------------------

def buscar_repuesto(con, codigo):
    fila = con.execute("SELECT * FROM repuestos WHERE codigo = ?", (codigo,)).fetchone()
    if fila is None:
        raise ErrorDeDatos(f"no existe el repuesto {codigo}")
    return fila


def reservado(con, codigo, ubicacion=None):
    """Lo reservado en órdenes abiertas. Las órdenes reservan solo del taller:
    en el depósito y en la camioneta nunca hay nada reservado."""
    if ubicacion in (DEPOSITO, CAMIONETA):
        return 0
    return con.execute(
        "SELECT COALESCE(SUM(r.reservado), 0) FROM reservas r JOIN ordenes o USING (numero)"
        " WHERE r.codigo = ? AND o.estado = 'abierta'", (codigo,)
    ).fetchone()[0]


def en_ubicacion(fila, ubicacion):
    """Stock de un repuesto en una ubicación (None: el total). `stock` es el
    total; `deposito` y `camioneta`, las partes que están ahí; el resto está en el taller."""
    if ubicacion is None:
        return fila["stock"]
    if ubicacion in (DEPOSITO, CAMIONETA):
        return fila[ubicacion]
    return fila["stock"] - fila["deposito"] - fila["camioneta"]


def disponible(con, codigo, ubicacion=TALLER):
    return en_ubicacion(buscar_repuesto(con, codigo), ubicacion) - reservado(con, codigo, ubicacion)


def buscar_orden(con, numero):
    fila = con.execute("SELECT * FROM ordenes WHERE numero = ?", (numero,)).fetchone()
    if fila is None:
        raise ErrorDeDatos(f"no existe la orden {numero}")
    return fila


def orden_abierta(con, numero):
    orden = buscar_orden(con, numero)
    if orden["estado"] != "abierta":
        raise NoSePuede(f"la orden {numero} está {orden['estado']}")
    return orden


def a_json(objeto):
    return [json.dumps(objeto, ensure_ascii=False)]


def linea_listar(fila):
    return f"{fila['codigo']};{fila['descripcion']};{fila['stock']}"


# --- escrituras de bajo nivel -----------------------------------------------

def mover_stock(con, op, codigo, cantidad, tipo, referencia, ubicacion=TALLER):
    """Cambia el stock físico de una ubicación y lo anota en el historial.
    Devuelve cómo quedó el stock en esa ubicación."""
    fila = buscar_repuesto(con, codigo)
    nuevo = en_ubicacion(fila, ubicacion) + cantidad
    if nuevo < 0:
        raise NoSePuede(f"el stock de {codigo} en {ubicacion} quedaría negativo")
    recordar(con, op, "repuestos", codigo=codigo)
    en_deposito = cantidad if ubicacion == DEPOSITO else 0
    en_camioneta = cantidad if ubicacion == CAMIONETA else 0
    con.execute("UPDATE repuestos SET stock = stock + ?, deposito = deposito + ?, camioneta = camioneta + ?"
                " WHERE codigo = ?", (cantidad, en_deposito, en_camioneta, codigo))
    anotar(con, op, tipo, codigo, cantidad, nuevo, referencia, ubicacion)
    return nuevo


# --- comandos de siempre ----------------------------------------------------

def listar(con, a):
    filas = con.execute("SELECT * FROM repuestos ORDER BY codigo").fetchall()
    return [linea_listar(f) for f in filas], 0


def agregar(con, a):
    codigo = normalizar_codigo(a.codigo)
    cantidad = leer_cantidad(a.cantidad)
    op = empezar_operacion(con, "agregar")
    if con.execute("SELECT 1 FROM repuestos WHERE codigo = ?", (codigo,)).fetchone() is None:
        descripcion = (a.descripcion or "").strip()
        if not descripcion:
            raise ErrorDeDatos("un repuesto nuevo necesita descripción")
        recordar(con, op, "repuestos", codigo=codigo)
        con.execute("INSERT INTO repuestos (codigo, descripcion, stock) VALUES (?, ?, 0)",
                    (codigo, descripcion))
    mover_stock(con, op, codigo, cantidad, "entrada", "")
    return [linea_listar(buscar_repuesto(con, codigo))], 0


def buscar(con, a):
    texto = a.texto.casefold()
    filas = [f for f in con.execute("SELECT * FROM repuestos ORDER BY codigo")
             if texto in f["codigo"].casefold() or texto in f["descripcion"].casefold()]
    return [linea_listar(f) for f in filas], (0 if filas else 1)


# --- movimientos ------------------------------------------------------------------

def entrada(con, a):
    codigo = normalizar_codigo(a.codigo)
    cantidad = leer_cantidad(a.cantidad)
    ubicacion = leer_ubicacion(a.ubicacion)
    buscar_repuesto(con, codigo)
    op = empezar_operacion(con, "entrada")
    nuevo = mover_stock(con, op, codigo, cantidad, "entrada", a.nota or "", ubicacion)
    return [f"{codigo};{nuevo}"], 0


def salida(con, a):
    codigo = normalizar_codigo(a.codigo)
    cantidad = leer_cantidad(a.cantidad)
    ubicacion = leer_ubicacion(a.ubicacion)
    libre = disponible(con, codigo, ubicacion)
    if cantidad > libre:
        raise NoSePuede(f"de {codigo} hay {libre} disponible(s) en {ubicacion}, no alcanza para sacar {cantidad}")
    op = empezar_operacion(con, "salida")
    nuevo = mover_stock(con, op, codigo, -cantidad, "salida", a.nota or "", ubicacion)
    return [f"{codigo};{nuevo}"], 0


def ajuste(con, a):
    codigo = normalizar_codigo(a.codigo)
    contado = leer_no_negativo(a.stock, "stock contado")
    ubicacion = leer_ubicacion(a.ubicacion)
    motivo = (a.motivo or "").strip()
    if not motivo:
        raise ErrorDeDatos("el motivo del ajuste es obligatorio")
    fila = buscar_repuesto(con, codigo)
    comprometido = reservado(con, codigo, ubicacion)
    if contado < comprometido:
        raise NoSePuede(f"{codigo} tiene {comprometido} reservado(s); no se puede ajustar a {contado}")
    op = empezar_operacion(con, "ajuste")
    nuevo = mover_stock(con, op, codigo, contado - en_ubicacion(fila, ubicacion), "ajuste", motivo, ubicacion)
    return [f"{codigo};{nuevo}"], 0


def mover(con, a):
    codigo = normalizar_codigo(a.codigo)
    cantidad = leer_cantidad(a.cantidad)
    desde = leer_ubicacion(a.desde)
    hacia = leer_ubicacion(a.hacia)
    if desde == hacia:
        raise ErrorDeDatos(f"--desde y --hacia son la misma ubicación ({desde})")
    libre = disponible(con, codigo, desde)
    if cantidad > libre:
        raise NoSePuede(f"de {codigo} hay {libre} disponible(s) en {desde}, no alcanza para mover {cantidad}")
    op = empezar_operacion(con, "mover")
    mover_stock(con, op, codigo, -cantidad, "movimiento", f"hacia {hacia}", desde)
    mover_stock(con, op, codigo, cantidad, "movimiento", f"desde {desde}", hacia)
    fila = buscar_repuesto(con, codigo)
    linea = f"{codigo};{en_ubicacion(fila, TALLER)};{en_ubicacion(fila, DEPOSITO)}"
    if CAMIONETA in (desde, hacia):
        linea += f";{en_ubicacion(fila, CAMIONETA)}"
    return [linea], 0


def descargar(con, a):
    """Lleva al taller todo lo de la camioneta, como un `mover` por repuesto. Con
    la camioneta vacía no hace nada y no queda nada para deshacer."""
    filas = con.execute("SELECT codigo, camioneta FROM repuestos WHERE camioneta > 0 ORDER BY codigo").fetchall()
    if not filas:
        return [], 0
    op = empezar_operacion(con, "descargar")
    for f in filas:
        mover_stock(con, op, f["codigo"], -f["camioneta"], "movimiento", f"hacia {TALLER}", CAMIONETA)
        mover_stock(con, op, f["codigo"], f["camioneta"], "movimiento", f"desde {CAMIONETA}", TALLER)
    return [f"{f['codigo']};{f['camioneta']}" for f in filas], 0


def minimo(con, a):
    codigo = normalizar_codigo(a.codigo)
    valor = leer_no_negativo(a.cantidad, "mínimo")
    buscar_repuesto(con, codigo)
    op = empezar_operacion(con, "minimo")
    recordar(con, op, "repuestos", codigo=codigo)
    con.execute("UPDATE repuestos SET minimo = ? WHERE codigo = ?", (valor, codigo))
    return [f"{codigo};{valor}"], 0


def stock(con, a):
    codigo = normalizar_codigo(a.codigo)
    ubicacion = leer_ubicacion(a.ubicacion, None)
    f = buscar_repuesto(con, codigo)
    hay = en_ubicacion(f, ubicacion)
    res = reservado(con, codigo, ubicacion)
    datos = {
        "codigo": f["codigo"], "descripcion": f["descripcion"], "stock": hay,
        "reservado": res, "disponible": hay - res, "minimo": f["minimo"],
        "costo": plata(f["costo"]),
    }
    if a.formato == "json":
        return a_json(datos), 0
    return [";".join(str(v) for v in datos.values())], 0


def historial(con, a):
    ubicacion = leer_ubicacion(a.ubicacion, None)
    if a.codigo is not None:
        codigo = normalizar_codigo(a.codigo)
        filas = con.execute("SELECT * FROM historial WHERE codigo = ? ORDER BY numero", (codigo,)).fetchall()
        if not filas:
            buscar_repuesto(con, codigo)
    else:
        filas = con.execute("SELECT * FROM historial ORDER BY numero").fetchall()
    if ubicacion is not None:
        filas = [f for f in filas if f["ubicacion"] == ubicacion]
    claves = ("numero", "fecha", "tipo", "codigo", "cantidad", "stock", "referencia")
    if a.formato == "json":
        return a_json({"movimientos": [{k: f[k] for k in claves} for f in filas]}), 0
    return [";".join(str(f[k]) for k in claves) for f in filas], 0


# --- listas de precios --------------------------------------------------------------

def importar(con, a):
    def existe(codigo):
        return con.execute("SELECT 1 FROM repuestos WHERE codigo = ?", (codigo,)).fetchone() is not None

    lista = listas.leer_lista(a.archivo, existe)
    op = empezar_operacion(con, "importar")
    nuevos = actualizados = sin_cambios = 0
    for codigo, (centavos, descripcion) in lista.filas.items():
        fila = con.execute("SELECT costo FROM repuestos WHERE codigo = ?", (codigo,)).fetchone()
        if fila is None:
            recordar(con, op, "repuestos", codigo=codigo)
            con.execute("INSERT INTO repuestos (codigo, descripcion, stock, costo) VALUES (?, ?, 0, ?)",
                        (codigo, descripcion, centavos))
            nuevos += 1
        elif fila["costo"] != centavos:
            recordar(con, op, "repuestos", codigo=codigo)
            con.execute("UPDATE repuestos SET costo = ? WHERE codigo = ?", (centavos, codigo))
            actualizados += 1
        else:
            sin_cambios += 1
    descartar_si_vacia(con, op)
    salida_ = [f"nuevos;{nuevos}", f"actualizados;{actualizados}", f"sin_cambios;{sin_cambios}",
               f"rechazadas;{len(lista.rechazadas)}"]
    salida_ += [f"rechazada;{n};{motivo}" for n, motivo in lista.rechazadas]
    return salida_, (1 if lista.rechazadas else 0)


# --- órdenes de trabajo -----------------------------------------------------------

def ot_abrir(con, a):
    numero = numero_ot(a.numero)
    if con.execute("SELECT 1 FROM ordenes WHERE numero = ?", (numero,)).fetchone():
        raise NoSePuede(f"ya existe la orden {numero}")
    op = empezar_operacion(con, "ot abrir")
    recordar(con, op, "ordenes", numero=numero)
    con.execute("INSERT INTO ordenes (numero, estado, detalle) VALUES (?, 'abierta', ?)",
                (numero, (a.detalle or "").strip()))
    return [f"ot;{numero};abierta"], 0


def ot_reservar(con, a):
    numero = numero_ot(a.numero)
    codigo = normalizar_codigo(a.codigo)
    cantidad = leer_cantidad(a.cantidad)
    buscar_orden(con, numero)
    buscar_repuesto(con, codigo)
    orden_abierta(con, numero)
    libre = disponible(con, codigo)
    if cantidad > libre:
        raise NoSePuede(f"de {codigo} hay {libre} disponible(s), no alcanza para reservar {cantidad}")
    op = empezar_operacion(con, "ot reservar")
    recordar(con, op, "reservas", numero=numero, codigo=codigo)
    con.execute(
        "INSERT INTO reservas (numero, codigo, reservado) VALUES (?, ?, ?)"
        " ON CONFLICT (numero, codigo) DO UPDATE SET reservado = reservado + excluded.reservado",
        (numero, codigo, cantidad),
    )
    total = con.execute("SELECT reservado FROM reservas WHERE numero = ? AND codigo = ?",
                        (numero, codigo)).fetchone()[0]
    return [f"{numero};{codigo};{total}"], 0


def _leer_usados(textos, opcion="--usado"):
    """`CODIGO=CANTIDAD` repetibles (`--usado` de ot cerrar, `--llego` de pedido recibir)."""
    usados = {}
    for texto in textos or []:
        codigo, igual, cantidad = texto.partition("=")
        if not igual:
            raise ErrorDeDatos(f"{opcion} mal escrito: {texto!r} (se espera CODIGO=CANTIDAD)")
        codigo = normalizar_codigo(codigo)
        if codigo in usados:
            raise ErrorDeDatos(f"{opcion} repetido para {codigo}")
        usados[codigo] = leer_no_negativo(cantidad, f"cantidad de {codigo} en {opcion}")
    return usados


def ot_cerrar(con, a):
    numero = numero_ot(a.numero)
    usados = _leer_usados(a.usado)
    orden_abierta(con, numero)
    reservas = {r["codigo"]: r["reservado"] for r in con.execute(
        "SELECT codigo, reservado FROM reservas WHERE numero = ? ORDER BY codigo", (numero,))}
    for codigo, cantidad in usados.items():
        if codigo not in reservas or reservas[codigo] == 0:
            raise ErrorDeDatos(f"{codigo} no está reservado en la orden {numero}")
        if cantidad > reservas[codigo]:
            raise ErrorDeDatos(f"se usaron {cantidad} de {codigo} pero solo hay {reservas[codigo]} reservado(s)")
    op = empezar_operacion(con, "ot cerrar")
    recordar(con, op, "ordenes", numero=numero)
    con.execute("UPDATE ordenes SET estado = 'cerrada' WHERE numero = ?", (numero,))
    lineas = []
    for codigo, cantidad in reservas.items():
        consumido = usados.get(codigo, cantidad)
        recordar(con, op, "reservas", numero=numero, codigo=codigo)
        con.execute("UPDATE reservas SET reservado = 0, consumido = ? WHERE numero = ? AND codigo = ?",
                    (consumido, numero, codigo))
        if consumido > 0:
            mover_stock(con, op, codigo, -consumido, "consumo", f"OT {numero}")
        lineas.append(f"{codigo};{consumido}")
    return lineas, 0


def ot_cancelar(con, a):
    numero = numero_ot(a.numero)
    orden_abierta(con, numero)
    op = empezar_operacion(con, "ot cancelar")
    recordar(con, op, "ordenes", numero=numero)
    con.execute("UPDATE ordenes SET estado = 'cancelada' WHERE numero = ?", (numero,))
    for r in con.execute("SELECT codigo FROM reservas WHERE numero = ?", (numero,)).fetchall():
        recordar(con, op, "reservas", numero=numero, codigo=r["codigo"])
    con.execute("UPDATE reservas SET reservado = 0 WHERE numero = ?", (numero,))
    return [f"ot;{numero};cancelada"], 0


def ot_ver(con, a):
    numero = numero_ot(a.numero)
    orden = buscar_orden(con, numero)
    repuestos = [dict(r) for r in con.execute(
        "SELECT codigo, reservado, consumido FROM reservas WHERE numero = ? ORDER BY codigo", (numero,))]
    if a.formato == "json":
        return a_json({"numero": numero, "estado": orden["estado"], "detalle": orden["detalle"],
                       "repuestos": repuestos}), 0
    return [f"ot;{numero};{orden['estado']}"] + [
        f"{r['codigo']};{r['reservado']};{r['consumido']}" for r in repuestos], 0


# --- pedidos a proveedores ---------------------------------------------------------

def buscar_pedido(con, numero):
    fila = con.execute("SELECT * FROM pedidos WHERE numero = ?", (numero,)).fetchone()
    if fila is None:
        raise ErrorDeDatos(f"no existe el pedido {numero}")
    return fila


def pedido_abierto(con, numero):
    pedido = buscar_pedido(con, numero)
    if pedido["estado"] != "abierto":
        raise NoSePuede(f"el pedido {numero} está {pedido['estado']}")
    return pedido


def renglones_de(con, numero):
    return con.execute("SELECT * FROM renglones WHERE numero = ? ORDER BY codigo", (numero,)).fetchall()


def pedido_abrir(con, a):
    numero = numero_ot(a.numero)
    proveedor = (a.proveedor or "").strip()
    if not proveedor:
        raise ErrorDeDatos("el proveedor no puede estar vacío")
    if con.execute("SELECT 1 FROM pedidos WHERE numero = ?", (numero,)).fetchone():
        raise NoSePuede(f"ya existe el pedido {numero}")
    op = empezar_operacion(con, "pedido abrir")
    recordar(con, op, "pedidos", numero=numero)
    con.execute("INSERT INTO pedidos (numero, estado, proveedor) VALUES (?, 'abierto', ?)", (numero, proveedor))
    return [f"pedido;{numero};abierto"], 0


def pedido_agregar(con, a):
    numero = numero_ot(a.numero)
    codigo = normalizar_codigo(a.codigo)
    cantidad = leer_cantidad(a.cantidad)
    precio = leer_precio(a.precio)
    buscar_pedido(con, numero)
    buscar_repuesto(con, codigo)
    pedido_abierto(con, numero)
    op = empezar_operacion(con, "pedido agregar")
    recordar(con, op, "renglones", numero=numero, codigo=codigo)
    con.execute(
        "INSERT INTO renglones (numero, codigo, pedido, precio) VALUES (?, ?, ?, ?)"
        " ON CONFLICT (numero, codigo) DO UPDATE SET pedido = pedido + excluded.pedido, precio = excluded.precio",
        (numero, codigo, cantidad, precio),
    )
    total = con.execute("SELECT pedido FROM renglones WHERE numero = ? AND codigo = ?",
                        (numero, codigo)).fetchone()[0]
    return [f"{numero};{codigo};{total};{plata(precio)}"], 0


def pedido_recibir(con, a):
    """Lo que llegó entra al stock de la ubicación, y el costo de cada repuesto que
    llegó pasa a ser el precio del pedido (lo último que se pagó; respuesta del
    cliente). Lo que no llegó no queda pendiente: el pedido queda recibido."""
    numero = numero_ot(a.numero)
    ubicacion = leer_ubicacion(a.ubicacion)
    llegados = _leer_usados(a.llego, "--llego")
    pedido_abierto(con, numero)
    renglones = {r["codigo"]: r for r in renglones_de(con, numero)}
    if not renglones:
        raise NoSePuede(f"el pedido {numero} no tiene renglones")
    for codigo, cantidad in llegados.items():
        if codigo not in renglones:
            raise ErrorDeDatos(f"{codigo} no está en el pedido {numero}")
        if cantidad > renglones[codigo]["pedido"]:
            raise ErrorDeDatos(f"llegaron {cantidad} de {codigo} pero se pidieron {renglones[codigo]['pedido']}")
    op = empezar_operacion(con, "pedido recibir")
    recordar(con, op, "pedidos", numero=numero)
    con.execute("UPDATE pedidos SET estado = 'recibido' WHERE numero = ?", (numero,))
    lineas = []
    for codigo, r in sorted(renglones.items()):
        llego = llegados.get(codigo, r["pedido"])
        recordar(con, op, "renglones", numero=numero, codigo=codigo)
        con.execute("UPDATE renglones SET recibido = ? WHERE numero = ? AND codigo = ?", (llego, numero, codigo))
        if llego > 0:
            mover_stock(con, op, codigo, llego, "entrada", f"pedido {numero}", ubicacion)
            con.execute("UPDATE repuestos SET costo = ? WHERE codigo = ?", (r["precio"], codigo))
        lineas.append(f"{codigo};{llego}")
    return lineas, 0


def pedido_cancelar(con, a):
    numero = numero_ot(a.numero)
    pedido_abierto(con, numero)
    op = empezar_operacion(con, "pedido cancelar")
    recordar(con, op, "pedidos", numero=numero)
    con.execute("UPDATE pedidos SET estado = 'cancelado' WHERE numero = ?", (numero,))
    return [f"pedido;{numero};cancelado"], 0


def pedido_ver(con, a):
    numero = numero_ot(a.numero)
    pedido = buscar_pedido(con, numero)
    renglones = [{"codigo": r["codigo"], "pedido": r["pedido"], "recibido": r["recibido"],
                  "precio": plata(r["precio"])} for r in renglones_de(con, numero)]
    if a.formato == "json":
        return a_json({"numero": numero, "estado": pedido["estado"], "proveedor": pedido["proveedor"],
                       "renglones": renglones}), 0
    return [f"pedido;{numero};{pedido['estado']};{pedido['proveedor']}"] + [
        ";".join(str(v) for v in r.values()) for r in renglones], 0


# --- reportes -----------------------------------------------------------------------

def reporte_bajo_stock(con, a):
    filas = []
    for f in con.execute("SELECT * FROM repuestos"):
        libre = f["stock"] - reservado(con, f["codigo"])
        if libre < f["minimo"]:
            filas.append({"codigo": f["codigo"], "descripcion": f["descripcion"], "disponible": libre,
                          "minimo": f["minimo"], "faltante": f["minimo"] - libre})
    filas.sort(key=lambda f: (-f["faltante"], f["codigo"]))
    if a.formato == "json":
        return a_json({"repuestos": filas}), 0
    return [";".join(str(v) for v in f.values()) for f in filas], 0


def reporte_valorizacion(con, a):
    ubicacion = leer_ubicacion(a.ubicacion, None)
    filas = []
    total = 0
    for f in con.execute("SELECT * FROM repuestos WHERE stock > 0 ORDER BY codigo"):
        hay = en_ubicacion(f, ubicacion)
        if hay == 0:
            continue
        subtotal = hay * f["costo"]
        total += subtotal
        filas.append({"codigo": f["codigo"], "descripcion": f["descripcion"], "stock": hay,
                      "costo": plata(f["costo"]), "subtotal": plata(subtotal)})
    if a.formato == "json":
        return a_json({"repuestos": filas, "total": plata(total)}), 0
    return [";".join(str(v) for v in f.values()) for f in filas] + [f"TOTAL;{plata(total)}"], 0


def reporte_ubicaciones(con, a):
    """Cuánto hay de cada repuesto en cada ubicación (solo los que tienen algo)."""
    filas = [{"codigo": f["codigo"], "descripcion": f["descripcion"], "taller": en_ubicacion(f, TALLER),
              "deposito": f["deposito"], "camioneta": f["camioneta"], "total": f["stock"]}
             for f in con.execute("SELECT * FROM repuestos WHERE stock > 0 ORDER BY codigo")]
    if a.formato == "json":
        return a_json({"repuestos": filas}), 0
    return [";".join(str(v) for v in f.values()) for f in filas], 0


def reporte_pendientes(con, a):
    """Lo pedido en pedidos abiertos, sumado por repuesto."""
    filas = [dict(f) for f in con.execute(
        "SELECT r.codigo, rep.descripcion, SUM(r.pedido) AS pendiente"
        " FROM renglones r JOIN pedidos p USING (numero) JOIN repuestos rep USING (codigo)"
        " WHERE p.estado = 'abierto' GROUP BY r.codigo ORDER BY r.codigo")]
    if a.formato == "json":
        return a_json({"repuestos": filas}), 0
    return [";".join(str(v) for v in f.values()) for f in filas], 0


# --- deshacer -----------------------------------------------------------------------

def deshacer(con, a):
    return [f"deshecho;{deshacer_ultima(con)}"], 0
