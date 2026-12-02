# club

Herramientas de línea de comandos para la tesorería del club.

```
python -m club socios --socios socios.csv [--activos-al AAAA-MM]
```

Formato de `socios.csv` (UTF-8, con encabezado):

```
id,nombre,alta,baja,cuota
S01,Ana Pérez,2025-11,,5000
```

- `alta`: primer mes como socio (AAAA-MM).
- `baja`: último mes como socio (AAAA-MM), vacío si sigue activo.
- `cuota`: cuota mensual en pesos, entera.

Pruebas: `python -m pytest tests`.
