# Encargo: quién debe cuotas

Hola, soy la tesorera del club. El programita que tenemos (`python -m club`) me lista los socios; ahora necesito que me diga quién debe cuotas y cuánto, que a mano siempre se me escapa alguien. Lo de `socios` que quede como está.

La cuota está en la columna `cuota` del padrón (`socios.csv`, el de siempre) y se paga mientras el socio está en el club. Lo quiero correr así:

```
python -m club deudores --socios socios.csv --pagos pagos.csv --hasta AAAA-MM [--formato texto|json]
```

`--hasta` es hasta qué mes miro; el formato por defecto es `texto`. La planilla de pagos es UTF-8, con encabezado y separada por comas, con el monto en pesos:

```
socio_id,mes,monto
S01,2026-09,5000
```

En texto, una línea `id;nombre;cantidad_de_meses_adeudados;total_adeudado` por socio que debe y al final `TOTAL;suma`:

```
S02;Bruno Díaz;3;12000
S01;Ana Pérez;1;1000
TOTAL;13000
```

En JSON, así (`meses` son los meses que debe):

```json
{"hasta": "2026-11", "deudores": [{"id": "S02", "nombre": "Bruno Díaz", "meses": ["2026-09", "2026-10", "2026-11"], "total": 12000}], "total": 12000}
```

Lo corro desde un script, así que el código de salida, en los dos formatos: `0` si nadie debe nada, `1` si hay algún deudor, `2` si algún dato está mal; con `2` que no imprima nada en la salida estándar y diga en la salida de error qué pasó.

Gracias. Que quede ordenado, que el año que viene lo mantiene otra persona.
