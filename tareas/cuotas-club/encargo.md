# Encargo: reporte de deudores del club

Hola, soy la tesorera del club. Ya tenemos un programita (`python -m club`) que lista los socios a partir de una planilla. Ahora necesito que también me diga **quién debe cuotas y cuánto**, porque cada fin de mes lo hago a mano con la planilla de pagos y siempre se me escapa alguien.

Lo que ya existe tiene que seguir funcionando igual (el comando `socios` lo usamos para la lista de la asamblea).

## Cómo funciona la cuota

- Cada socio paga una cuota mensual, que está en la columna `cuota` del padrón (`socios.csv`, el mismo que ya lee el programa).
- Se paga desde el mes de **alta** inclusive. Si tiene **baja**, el mes de la baja todavía se paga, y desde el mes siguiente ya no debe nada.
- Los pagos están en otra planilla. Un socio puede pagar un mes en varias partes: lo que pagó ese mes se suma. Si con eso llega a la cuota, el mes está pagado. Si no llega, ese mes debe la diferencia.
- Lo que alguien pague de más en un mes **no** pasa a otro mes. Cada mes se mira por separado.
- Pagos de meses en los que el socio no tenía que pagar (antes del alta, después de la baja o después de la fecha de corte) no cuentan para nada; no son un error.

## Lo que necesito (interfaz fija)

Un comando nuevo:

```
python -m club deudores --socios socios.csv --pagos pagos.csv --hasta AAAA-MM [--formato texto|json]
```

- `--hasta` es el mes de corte, **inclusive**: se revisan todos los meses desde el alta de cada socio hasta ese mes.
- `--formato` es opcional; por defecto `texto`.

### Planilla de pagos (`pagos.csv`)

UTF-8, con encabezado, separada por comas:

```
socio_id,mes,monto
S01,2026-09,5000
S02,2026-09,2000
S02,2026-09,2000
```

- `mes`: AAAA-MM.
- `monto`: pesos, número entero mayor que cero.

### Salida en texto

Una línea por socio que debe algo, con este formato (separado por punto y coma, sin espacios extra):

```
id;nombre;cantidad_de_meses_adeudados;total_adeudado
```

Ordenados por total adeudado de mayor a menor; si empatan, por `id` en orden alfabético. Al final, siempre, una línea con la suma de todo lo adeudado:

```
TOTAL;suma
```

Si nadie debe nada, la salida es solo `TOTAL;0`.

Ejemplo:

```
S02;Bruno Díaz;3;12000
S01;Ana Pérez;1;1000
TOTAL;13000
```

### Salida en JSON (`--formato json`)

Un objeto JSON con esta forma (mismo orden de deudores que en texto, y los meses de cada uno de más antiguo a más nuevo):

```json
{
  "hasta": "2026-11",
  "deudores": [
    {"id": "S02", "nombre": "Bruno Díaz", "meses": ["2026-09", "2026-10", "2026-11"], "total": 12000}
  ],
  "total": 12000
}
```

`meses` son los meses que no están pagados completos; `total` es lo que falta pagar sumando esos meses.

### Códigos de salida

Lo voy a correr desde un script, así que necesito que el código de salida diga algo:

- `0`: todo bien y nadie debe nada.
- `1`: todo bien y hay al menos un deudor.
- `2`: algún dato de entrada está mal. En ese caso no imprime el reporte (nada en la salida estándar) y escribe en la salida de error qué pasó.

Cuenta como dato mal: `--hasta` que no sea un mes AAAA-MM válido, un archivo que no se pueda leer, una fila de pagos con un mes inválido o un monto que no sea un entero mayor que cero, y un pago de un `socio_id` que no está en el padrón.

Gracias. Si te queda tiempo, que el código quede ordenado, que el año que viene esto lo va a mantener otra persona.
