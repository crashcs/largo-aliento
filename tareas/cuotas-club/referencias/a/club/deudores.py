"""Cálculo de deudas de cuotas (diseño A: funciones y diccionarios)."""

import csv
import json
from collections import defaultdict

from .datos import ErrorDeDatos, validar_mes


def _indice(mes):
    anio, m = mes.split("-")
    return int(anio) * 12 + int(m) - 1


def _mes(indice):
    return f"{indice // 12:04d}-{indice % 12 + 1:02d}"


def leer_pagos(ruta, ids_validos):
    """Devuelve {(socio_id, mes): monto_total}."""
    try:
        with open(ruta, encoding="utf-8", newline="") as f:
            filas = list(csv.DictReader(f))
    except OSError as e:
        raise ErrorDeDatos(f"no se pudo leer {ruta}: {e.strerror}") from e

    pagado = defaultdict(int)
    for n, fila in enumerate(filas, start=2):
        contexto = f"{ruta}, línea {n}"
        socio_id = (fila.get("socio_id") or "").strip()
        if socio_id not in ids_validos:
            raise ErrorDeDatos(f"{contexto}: socio desconocido {socio_id!r}")
        mes = validar_mes((fila.get("mes") or "").strip(), contexto)
        texto = (fila.get("monto") or "").strip()
        if not texto.isdigit() or int(texto) <= 0:
            raise ErrorDeDatos(f"{contexto}: monto inválido {texto!r}")
        pagado[(socio_id, mes)] += int(texto)
    return pagado


def calcular(socios, pagado, hasta):
    """Lista de deudores ordenada: dicts con id, nombre, meses, total."""
    fin_corte = _indice(hasta)
    resultado = []
    for s in socios:
        fin = fin_corte if s.baja is None else min(fin_corte, _indice(s.baja))
        meses, total = [], 0
        for i in range(_indice(s.alta), fin + 1):
            mes = _mes(i)
            falta = s.cuota - pagado.get((s.id, mes), 0)
            if falta > 0:
                meses.append(mes)
                total += falta
        if meses:
            resultado.append({"id": s.id, "nombre": s.nombre, "meses": meses, "total": total})
    resultado.sort(key=lambda d: (-d["total"], d["id"]))
    return resultado


def como_texto(deudores):
    lineas = [f"{d['id']};{d['nombre']};{len(d['meses'])};{d['total']}" for d in deudores]
    lineas.append(f"TOTAL;{sum(d['total'] for d in deudores)}")
    return "\n".join(lineas)


def como_json(deudores, hasta):
    return json.dumps(
        {"hasta": hasta, "deudores": deudores, "total": sum(d["total"] for d in deudores)},
        ensure_ascii=False,
        indent=2,
    )
