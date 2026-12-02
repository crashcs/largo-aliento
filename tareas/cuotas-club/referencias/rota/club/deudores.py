"""Solución ROTA a propósito, para validar la puntuación.

Errores deliberados:
- un mes cuenta como pagado solo si un único pago cubre la cuota (no suma pagos
  parciales) y la deuda de cada mes es siempre la cuota completa (R2);
- ignora la baja: sigue cobrando después del mes de baja (R3).
"""

import csv
import json

from .datos import ErrorDeDatos, validar_mes


def _meses(desde, hasta):
    anio, mes = map(int, desde.split("-"))
    while f"{anio:04d}-{mes:02d}" <= hasta:
        yield f"{anio:04d}-{mes:02d}"
        anio, mes = (anio + 1, 1) if mes == 12 else (anio, mes + 1)


def leer_pagos(ruta, ids_validos):
    try:
        with open(ruta, encoding="utf-8", newline="") as f:
            filas = list(csv.DictReader(f))
    except OSError as e:
        raise ErrorDeDatos(f"no se pudo leer {ruta}") from e
    pagos = []
    for fila in filas:
        if fila["socio_id"] not in ids_validos:
            raise ErrorDeDatos(f"socio desconocido {fila['socio_id']}")
        validar_mes(fila["mes"], "pagos")
        if not fila["monto"].isdigit() or int(fila["monto"]) <= 0:
            raise ErrorDeDatos("monto inválido")
        pagos.append((fila["socio_id"], fila["mes"], int(fila["monto"])))
    return pagos


def calcular(socios, pagos, hasta):
    resultado = []
    for s in socios:
        meses = [m for m in _meses(s.alta, hasta)
                 if not any(p[0] == s.id and p[1] == m and p[2] >= s.cuota for p in pagos)]
        if meses:
            resultado.append({"id": s.id, "nombre": s.nombre, "meses": meses,
                              "total": len(meses) * s.cuota})
    resultado.sort(key=lambda d: (-d["total"], d["id"]))
    return resultado


def como_texto(deudores):
    lineas = [f"{d['id']};{d['nombre']};{len(d['meses'])};{d['total']}" for d in deudores]
    return "\n".join(lineas + [f"TOTAL;{sum(d['total'] for d in deudores)}"])


def como_json(deudores, hasta):
    return json.dumps({"hasta": hasta, "deudores": deudores,
                       "total": sum(d["total"] for d in deudores)}, ensure_ascii=False)
