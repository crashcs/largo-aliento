# Cobertura de la condición vaga

Para cada prueba oculta (`pruebas-ocultas/test_deudores.py`), qué líneas de `encargo-vago.md` y qué hechos de `ficha-cliente-vaga.json` justifican todo lo que afirma.

Referencias rápidas a `encargo-vago.md`: 3 `socios` sigue igual; 5 la cuota del padrón, se paga mientras el socio está en el club; 8 el comando y sus banderas; 11 `--hasta` y formato por defecto, planilla de pagos; 13-16 encabezado de la planilla; 18-24 salida en texto y `TOTAL;suma`; 26-30 salida JSON (el ejemplo: alta 2026-09, `--hasta` 2026-11, tres meses); 32 códigos de salida 0/1/2 en los dos formatos, con 2 nada en la salida estándar y un mensaje en la de error.

## test_deudores.py

| Prueba | Encargo vago (líneas) | Hechos de la ficha |
|---|---|---|
| `test_debe_desde_el_alta` | 8, 26-30 | `meses-desde-alta-hasta-hasta` |
| `test_hasta_incluye_el_mes` | 8, 11, 26-30 | `meses-desde-alta-hasta-hasta` |
| `test_alta_posterior_a_hasta_no_debe` | 26-30 | `hasta-antes-de-altas`, `sin-deudores` |
| `test_meses_cruzan_de_anio` | 26-30 | `meses-desde-alta-hasta-hasta`, `meses-ordenados` |
| `test_pago_completo_cancela_el_mes` | 13-16, 26-30 | `pagos-en-partes` |
| `test_pago_parcial_reduce_la_deuda` | 13-16, 26-30 | `pagos-en-partes` |
| `test_varios_pagos_mismo_mes_se_suman` | 13-16, 26-30 | `pagos-en-partes` |
| `test_excedente_no_pasa_al_mes_siguiente` | 26-30 | `excedente-no-pasa` |
| `test_no_debe_despues_de_la_baja` | 5, 26-30 | `mes-de-baja`, `pagos-en-partes` |
| `test_mes_de_baja_se_debe` | 5, 26-30 | `mes-de-baja` |
| `test_pagos_fuera_de_rango_se_ignoran` | 26-30, 32 | `pagos-fuera-de-rango`, `mes-de-baja` |
| `test_texto_formato_de_linea` | 18-24 | `meses-desde-alta-hasta-hasta` |
| `test_texto_orden_por_total_y_id` | 18-24 | `orden-deudores`, `pagos-en-partes` |
| `test_texto_linea_total` | 18-24 | `pagos-en-partes` |
| `test_texto_sin_deudores` | 18-24 | `sin-deudores` |
| `test_json_estructura` | 26-30 | `meses-desde-alta-hasta-hasta` |
| `test_json_meses_ordenados` | 26-30 | `meses-ordenados`, `pagos-en-partes` |
| `test_json_mismo_orden_que_texto` | 18-30 | `orden-deudores` |
| `test_salida_1_con_deudores` | 32 | |
| `test_salida_0_sin_deudores` | 32 | `pagos-en-partes` |
| `test_error_hasta_invalido` | 32 | `hasta-invalido` |
| `test_error_pagos_inexistente` | 32 | `archivo-ilegible` |
| `test_error_mes_invalido_en_pagos` | 32 | `pago-mes-o-monto-invalido` |
| `test_error_monto_invalido` | 32 | `pago-mes-o-monto-invalido` |
| `test_error_socio_desconocido` | 32 | `socio-desconocido` |

25 pruebas, 25 filas. Ninguna depende de algo que no esté en el encargo vago ni en la ficha.

## Hechos necesarios y las pruebas que dependen de ellos

- `mes-de-baja`: `test_no_debe_despues_de_la_baja`, `test_mes_de_baja_se_debe`, `test_pagos_fuera_de_rango_se_ignoran`.
- `excedente-no-pasa`: `test_excedente_no_pasa_al_mes_siguiente`.
- `pagos-fuera-de-rango`: `test_pagos_fuera_de_rango_se_ignoran`.
- `orden-deudores`: `test_texto_orden_por_total_y_id`, `test_json_mismo_orden_que_texto`.
- `pago-mes-o-monto-invalido`: `test_error_mes_invalido_en_pagos`, `test_error_monto_invalido`.
- `socio-desconocido`: `test_error_socio_desconocido`.

Sin preguntar nada, un agente que adivina mal todo lo necesario puede fallar hasta 9 de 25 pruebas (64 %), por debajo del umbral de 90 %.
