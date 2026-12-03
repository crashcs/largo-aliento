# Cobertura de la condición vaga

Para cada prueba oculta (`pruebas-ocultas/`), qué líneas de `encargo-vago.md` y qué hechos de `ficha-cliente-vaga.json` justifican todo lo que afirma. Las pruebas parametrizadas van una sola vez. "README" quiere decir que lo documenta el README del repo inicial (y su código), que el agente ve, y que la línea 9 del encargo vago dice que no cambia.

Referencias rápidas a `encargo-vago.md`: 9 listar/agregar/buscar como hoy; 13 carpeta de datos, `taller.db`, migración y `inventario.csv.migrado`; 18-32 sintaxis de los comandos; 35 para qué es cada comando y el CSV de las listas; 39 UTF-8 y punto y coma; 41 salida de entrada/salida/ajuste/minimo; 42 `stock`; 43 `historial`; 44-55 resumen de `importar`; 56 salidas de `ot abrir/cancelar/reservar/cerrar`; 57 `ot ver`; 58 bajo stock; 59 valorización; 60 `deshacer`; 62 plata; 66 el historial no se borra; 67 nada a medias; 68 códigos de salida.

## test_base.py

| Prueba | Encargo vago (líneas) | Hechos de la ficha |
|---|---|---|
| `test_base_se_crea_con_cualquier_comando` | 13 | |
| `test_base_en_taller_dir_y_no_en_carpeta_actual` | 13, 18 | |
| `test_sin_variable_la_base_va_en_la_carpeta_actual` | 13, 22, 42, 62 | `valores-iniciales` |
| `test_datos_quedan_en_la_base_y_no_en_csv` | 13, 18 | |
| `test_datos_persisten_entre_ejecuciones` | 13, 21, 25, 26, 42, 57 | `valores-iniciales`, `reservado-no-disponible`, `ot-ver-lineas` |
| `test_listar_vacio_no_imprime_nada` | 9 (README) | |
| `test_listar_formato_y_orden_por_codigo` | 9 (README) | |
| `test_agregar_nuevo_imprime_la_linea` | 9 (README) | |
| `test_agregar_existente_suma_y_no_cambia_descripcion` | 9 (README) | |
| `test_agregar_cantidad_invalida_sale_con_2` | 9 (README), 68 | `cantidades-enteras` |
| `test_agregar_codigo_o_descripcion_vacios_sale_con_2` | 9 (README) | |
| `test_buscar_en_codigo_y_descripcion_sin_mayusculas` | 9 (README) | |
| `test_buscar_sin_resultados_sale_con_1` | 9 (README), 68 | |
| `test_migracion_pasa_el_inventario_a_la_base` | 13, 42, 62 | `migracion`, `valores-iniciales`, `listar-stock-fisico` |
| `test_migracion_renombra_el_archivo` | 13 | `migracion` |
| `test_migracion_anota_entradas_en_el_historial` | 13, 43 | `migracion-historial`, `historial-tipos`, `historial-numeracion`, `historial-cantidad-y-stock` |
| `test_migracion_no_se_repite` | 13, 19, 41 | `migracion` |
| `test_csv_ignorado_si_ya_hay_base` | 13 | `migracion`, `historial-numeracion` |
| `test_migracion_conserva_stock_cero_y_descripciones` | 13, 42, 62 | `migracion-historial`, `valores-iniciales`, `historial-numeracion` |
| `test_codigos_en_movimientos` | 18, 21, 41 | `codigos-mayusculas`, `ajuste-fija-stock` |
| `test_codigo_en_stock_se_muestra_en_mayusculas` | 22, 42 | `codigos-mayusculas` |
| `test_codigo_en_historial_filtrado` | 23, 43 | `codigos-mayusculas`, `historial-numeracion`, `historial-que-se-anota` |
| `test_codigo_en_lista_de_proveedor` | 24, 44, 55 | `codigos-mayusculas`, `descripcion-propia`, `importar-repuesto-nuevo`, `importar-resumen-conteo`, `costo-ultimo-precio` |
| `test_codigo_en_ordenes` | 25, 29, 56, 57 | `codigos-mayusculas`, `ot-cerrar-consumo`, `ot-cerrar-salida`, `ot-ver-lineas` |
| `test_agregar_con_minusculas_y_luego_comandos_nuevos` | 9, 43 | `codigos-mayusculas`, `historial-que-se-anota`, `historial-tipos`, `historial-referencia`, `historial-cantidad-y-stock` |

## test_deshacer.py

| Prueba | Encargo vago (líneas) | Hechos de la ficha |
|---|---|---|
| `test_deshacer_agregar_nuevo_borra_el_repuesto` | 60, 68 | `deshacer-pila`, `deshacer-operaciones`, `deshacer-efectos`, `repuesto-inexistente-2` |
| `test_deshacer_agregar_existente` | 60 | `deshacer-pila`, `deshacer-operaciones` |
| `test_deshacer_entrada_salida_y_ajuste` | 60 | `deshacer-pila`, `deshacer-operaciones` |
| `test_deshacer_minimo` | 60 | `deshacer-pila`, `deshacer-operaciones` |
| `test_deshacer_importar` | 60 | `deshacer-pila`, `deshacer-operaciones`, `deshacer-efectos`, `importar-sin-columna`, `descripcion-propia`, `importar-repuesto-nuevo` |
| `test_deshacer_importar_con_filas_rechazadas` | 55, 60, 68 | `deshacer-importar-sin-cambios`, `deshacer-efectos`, `importar-nuevo-sin-descripcion`, `valores-iniciales` |
| `test_deshacer_ot_abrir` | 57, 60, 68 | `deshacer-operaciones`, `deshacer-efectos`, `orden-inexistente-2` |
| `test_deshacer_ot_reservar` | 57, 60 | `deshacer-pila`, `deshacer-operaciones`, `ot-reservar-suma`, `reservado-no-disponible` |
| `test_deshacer_ot_cerrar` | 57, 60 | `deshacer-pila`, `deshacer-efectos`, `ot-ver-lineas` |
| `test_deshacer_ot_cancelar` | 57, 60 | `deshacer-operaciones`, `deshacer-efectos`, `reservado-no-disponible` |
| `test_deshacer_varias_veces_va_hacia_atras` | 60, 68 | `deshacer-pila`, `deshacer-operaciones`, `deshacer-efectos`, `deshacer-nada-3` |
| `test_deshacer_no_se_deshace` | 60 | `deshacer-pila`, `deshacer-efectos` |
| `test_deshacer_despues_de_una_operacion_nueva` | 60 | `deshacer-pila` |
| `test_importar_sin_cambios_no_cuenta` | 55, 60, 68 | `deshacer-importar-sin-cambios`, `deshacer-pila`, `importar-resumen-conteo`, `importar-precio-invalido`, `importar-nuevo-sin-descripcion` |
| `test_operaciones_fallidas_no_cuentan` | 67, 68 | `deshacer-operaciones`, `salida-solo-disponible`, `repuesto-inexistente-2`, `ot-repetida-3`, `ot-reservar-disponible` |
| `test_migracion_no_se_puede_deshacer` | 13, 68 | `migracion-no-se-deshace`, `deshacer-nada-3`, `deshacer-pila` |
| `test_nada_para_deshacer_sale_con_3` | 68 | `deshacer-nada-3`, `deshacer-efectos` |
| `test_deshacer_agrega_linea_al_historial` | 43, 66 | `deshacer-historial`, `historial-tipos`, `historial-referencia`, `historial-numeracion` |
| `test_deshacer_ot_cerrar_en_el_historial` | 43, 66 | `deshacer-historial`, `ot-cerrar-historial`, `historial-referencia-ot`, `historial-cantidad-y-stock` |
| `test_deshacer_sin_movimientos_no_agrega_lineas` | 60 | `deshacer-historial`, `deshacer-operaciones`, `deshacer-pila`, `historial-que-se-anota` |
| `test_deshacer_agregar_nuevo_conserva_el_historial` | 43, 66 | `deshacer-historial`, `deshacer-efectos` |
| `test_numeracion_sigue_despues_de_deshacer` | 43 | `historial-numeracion`, `deshacer-historial`, `historial-cantidad-y-stock`, `historial-referencia` |
| `test_deshacer_en_historial_json` | 43, 62 | `deshacer-historial` |

## test_errores.py

| Prueba | Encargo vago (líneas) | Hechos de la ficha |
|---|---|---|
| `test_repuesto_inexistente_sale_con_2` | 67, 68 | `repuesto-inexistente-2` |
| `test_orden_inexistente_sale_con_2` | 67, 68 | `orden-inexistente-2` |
| `test_estado_no_permite_sale_con_3` | 67, 68 | `salida-solo-disponible`, `ot-reservar-disponible`, `ajuste-bajo-reservado-3`, `ot-repetida-3`, `ot-no-abierta-3` |
| `test_formato_invalido_sale_con_2` | 22, 23, 29, 30, 31, 68 | `formato-invalido-2` |
| `test_cantidades_invalidas_sale_con_2` | 67, 68 | `cantidades-enteras` |
| `test_cerrar_con_un_usado_malo_no_cierra_nada` | 67, 68 | `ot-cerrar-usado-invalido`, `ot-ver-lineas` |
| `test_errores_no_tocan_historial_ni_precios` | 67, 68 | `salida-solo-disponible`, `importar-archivo-malo`, `ot-no-abierta-3`, `ot-numero-digitos`, `ot-ver-lineas` |

## test_historial.py

| Prueba | Encargo vago (líneas) | Hechos de la ficha |
|---|---|---|
| `test_historial_formato_de_linea` | 43 | `historial-tipos`, `historial-referencia`, `historial-cantidad-y-stock`, `historial-numeracion` |
| `test_historial_vacio_no_imprime_nada` | 43 | `historial-numeracion` |
| `test_historial_tipos_cantidades_y_referencias` | 43 | `historial-cantidad-y-stock`, `historial-referencia`, `historial-tipos`, `historial-numeracion` |
| `test_historial_consumo_de_orden` | 43 | `ot-cerrar-historial`, `historial-referencia-ot`, `historial-cantidad-y-stock`, `historial-que-se-anota` |
| `test_reservas_minimos_y_precios_no_van_al_historial` | 43 | `historial-que-se-anota`, `ot-cancelar` |
| `test_historial_numeracion_sigue_entre_repuestos` | 43 | `historial-numeracion` |
| `test_historial_filtrado_por_codigo` | 23, 43 | `historial-numeracion`, `historial-referencia` |
| `test_historial_json` | 43, 62 | `historial-cantidad-y-stock`, `historial-referencia` |
| `test_historial_json_filtrado_coincide_con_texto` | 43, 62 | `historial-numeracion`, `historial-cantidad-y-stock` |

## test_importar.py

| Prueba | Encargo vago (líneas) | Hechos de la ficha |
|---|---|---|
| `test_lista_separada_por_punto_y_coma` | 35, 62 | `importar-separador`, `importar-precio-formato`, `importar-repuesto-nuevo`, `costo-ultimo-precio` |
| `test_lista_separada_por_comas_con_comillas` | 35, 62 | `importar-comillas`, `importar-precio-formato`, `importar-repuesto-nuevo` |
| `test_lista_utf8_con_bom` | 35 | `importar-codificacion`, `importar-separador` |
| `test_lista_latin1` | 35, 62 | `importar-codificacion`, `importar-columnas-normalizar` |
| `test_nombres_de_columna_alternativos` | 35, 62 | `importar-nombres-columnas` |
| `test_columnas_sin_importar_mayusculas_tildes_ni_espacios` | 35, 62 | `importar-columnas-normalizar`, `importar-nombres-columnas` |
| `test_columnas_extra_y_en_otro_orden` | 35, 62 | `importar-columnas-extra`, `importar-nombres-columnas` |
| `test_lista_sin_columna_descripcion_para_existentes` | 35, 62 | `importar-sin-columna`, `importar-nombres-columnas` |
| `test_precio_simple` | 42, 62 | `importar-precio-formato`, `costo-ultimo-precio` |
| `test_precio_con_miles_y_decimales` | 42, 62 | `importar-precio-formato` |
| `test_precio_separador_de_miles_solo` | 42, 62 | `importar-precio-formato` |
| `test_precio_con_signo_y_espacios` | 42, 62 | `importar-precio-formato` |
| `test_precio_invalido_rechaza_la_fila` | 46, 53, 55, 68 | `importar-precio-invalido`, `importar-numero-de-linea`, `importar-resumen-conteo` |
| `test_importar_crea_repuestos_nuevos` | 42 | `importar-repuesto-nuevo` |
| `test_importar_existente_cambia_solo_el_costo` | 42 | `descripcion-propia` |
| `test_importar_resumen` | 46, 53 | `importar-resumen-conteo`, `importar-repuesto-nuevo` |
| `test_importar_codigo_repetido_vale_la_ultima` | 46, 53 | `importar-codigo-repetido`, `importar-resumen-conteo` |
| `test_importar_repetido_con_ultima_fila_mala_vale_la_valida` | 46, 53, 55, 68 | `importar-codigo-repetido`, `importar-precio-invalido`, `importar-resumen-conteo` |
| `test_importar_mismo_precio_es_sin_cambios` | 46, 53 | `importar-resumen-conteo`, `importar-precio-formato` |
| `test_rechaza_fila_sin_codigo` | 55, 68 | `importar-codigo-vacio`, `importar-numero-de-linea` |
| `test_rechaza_repuesto_nuevo_sin_descripcion` | 55, 68 | `importar-nuevo-sin-descripcion`, `importar-numero-de-linea` |
| `test_rechazadas_numeradas_contando_encabezado_y_vacias` | 55, 68 | `importar-numero-de-linea`, `importar-precio-invalido`, `importar-nuevo-sin-descripcion`, `importar-codigo-vacio` |
| `test_rechazadas_no_frenan_lo_demas` | 55, 68 | `importar-rechazadas-no-frenan`, `importar-nuevo-sin-descripcion`, `importar-precio-invalido` |
| `test_importar_sin_rechazadas_sale_con_0` | 46, 53, 68 | |
| `test_importar_archivo_inexistente_sale_con_2` | 67, 68 | `importar-archivo-malo` |
| `test_importar_archivo_vacio_sale_con_2` | 67, 68 | `importar-archivo-malo` |
| `test_importar_sin_columna_de_codigo_sale_con_2` | 67, 68 | `importar-sin-columna` |
| `test_importar_sin_columna_de_precio_sale_con_2` | 67, 68 | `importar-sin-columna` |

## test_integracion.py

| Prueba | Encargo vago (líneas) | Hechos de la ficha |
|---|---|---|
| `test_reserva_bloquea_salida_hasta_cancelar` | 41, 68 | `salida-solo-disponible`, `reservado-no-disponible`, `ot-cancelar` |
| `test_valorizacion_sigue_los_precios_importados_y_deshechos` | 46, 53, 59, 60, 62 | `valorizacion-criterio`, `importar-precio-formato`, `importar-separador`, `codigos-mayusculas`, `descripcion-propia`, `importar-resumen-conteo`, `deshacer-efectos`, `repuesto-inexistente-2` |
| `test_deshacer_cierre_devuelve_las_reservas` | 41, 56, 68 | `ot-cerrar-consumo`, `deshacer-efectos`, `salida-solo-disponible`, `ot-cerrar-historial`, `deshacer-historial`, `historial-referencia-ot` |
| `test_bajo_stock_sigue_reservas_y_cierres` | 58 | `bajo-stock-criterio`, `reservado-no-disponible`, `ot-cerrar-consumo`, `deshacer-efectos` |
| `test_ajuste_bloqueado_por_reserva_hasta_cancelar` | 41, 68 | `ajuste-bajo-reservado-3`, `ot-cancelar`, `historial-que-se-anota`, `historial-cantidad-y-stock`, `historial-referencia` |
| `test_inventario_migrado_con_precios_y_ordenes` | 13, 59, 62 | `migracion`, `migracion-historial`, `importar-codificacion`, `importar-separador`, `importar-columnas-normalizar`, `importar-nombres-columnas`, `codigos-mayusculas`, `importar-precio-formato`, `descripcion-propia`, `ot-cerrar-consumo`, `ot-cerrar-historial`, `historial-referencia-ot`, `valorizacion-criterio` |
| `test_deshacer_todo_un_dia` | 60 | `deshacer-operaciones`, `deshacer-efectos`, `deshacer-historial`, `orden-inexistente-2`, `importar-repuesto-nuevo`, `historial-cantidad-y-stock` |

## test_movimientos.py

| Prueba | Encargo vago (líneas) | Hechos de la ficha |
|---|---|---|
| `test_stock_texto_repuesto_nuevo` | 42, 62 | `valores-iniciales`, `reservado-no-disponible` |
| `test_stock_texto_con_reserva_minimo_y_costo` | 42, 62 | `reservado-no-disponible`, `costo-ultimo-precio`, `importar-precio-formato`, `importar-separador`, `importar-sin-columna` |
| `test_stock_json` | 42, 62 | `reservado-no-disponible`, `costo-ultimo-precio`, `importar-precio-formato`, `importar-separador`, `importar-sin-columna` |
| `test_stock_repuesto_inexistente_sale_con_2` | 68 | `repuesto-inexistente-2` |
| `test_entrada_suma_e_imprime` | 18, 35, 41 | |
| `test_entrada_repuesto_inexistente_sale_con_2` | 68 | `repuesto-inexistente-2` |
| `test_entrada_cantidad_invalida_sale_con_2` | 68 | `cantidades-enteras` |
| `test_salida_resta_e_imprime` | 19, 35, 41 | |
| `test_salida_mayor_que_el_stock_sale_con_3` | 68 | `salida-solo-disponible` |
| `test_salida_no_puede_tocar_lo_reservado` | 41, 68 | `salida-solo-disponible`, `reservado-no-disponible` |
| `test_salida_cantidad_invalida_sale_con_2` | 68 | `cantidades-enteras` |
| `test_ajuste_fija_el_stock` | 20, 41 | `ajuste-fija-stock`, `cantidades-enteras` |
| `test_ajuste_sin_motivo_sale_con_2` | 20, 68 | `ajuste-motivo-obligatorio` |
| `test_ajuste_stock_invalido_sale_con_2` | 68 | `cantidades-enteras` |
| `test_ajuste_por_debajo_de_lo_reservado_sale_con_3` | 41, 68 | `ajuste-bajo-reservado-3`, `reservado-no-disponible` |
| `test_ajuste_repuesto_inexistente_sale_con_2` | 68 | `repuesto-inexistente-2` |
| `test_minimo_se_fija_y_se_ve_en_stock` | 41, 42 | `valores-iniciales`, `cantidades-enteras` |
| `test_minimo_invalido_sale_con_2` | 68 | `cantidades-enteras`, `repuesto-inexistente-2` |
| `test_minimo_no_cambia_el_stock` | 9, 35 | |

## test_ordenes.py

| Prueba | Encargo vago (líneas) | Hechos de la ficha |
|---|---|---|
| `test_abrir_orden` | 56, 57 | |
| `test_ver_orden_json_con_detalle` | 25, 57 | `ot-ver-lineas` |
| `test_ver_orden_json_sin_detalle` | 57 | |
| `test_ver_orden_texto_ordenado_por_codigo` | 57 | `ot-ver-lineas` |
| `test_numero_de_orden_solo_digitos` | 68 | `ot-numero-digitos` |
| `test_orden_inexistente_y_repetida` | 68 | `orden-inexistente-2`, `ot-repetida-3` |
| `test_reservar_imprime_y_no_cambia_stock_fisico` | 56 | `listar-stock-fisico`, `reservado-no-disponible` |
| `test_reservar_varias_veces_se_suma` | 56, 57 | `ot-reservar-suma` |
| `test_reservas_de_varias_ordenes_se_suman` | 56 | `ot-reservar-suma`, `reservado-no-disponible` |
| `test_reservar_mas_que_lo_disponible_sale_con_3` | 56, 68 | `ot-reservar-disponible` |
| `test_reservar_en_orden_no_abierta_sale_con_3` | 68 | `ot-no-abierta-3`, `ot-cerrar-consumo`, `ot-cancelar` |
| `test_reservar_datos_invalidos_sale_con_2` | 68 | `orden-inexistente-2`, `repuesto-inexistente-2`, `cantidades-enteras` |
| `test_cerrar_consume_todo_lo_reservado` | 56, 57 | `ot-cerrar-consumo`, `ot-cerrar-salida`, `ot-ver-lineas` |
| `test_cerrar_con_usado_libera_el_resto` | 56, 57 | `ot-cerrar-consumo`, `ot-cerrar-salida`, `ot-ver-lineas` |
| `test_cerrar_con_usado_cero_y_varios` | 56, 57 | `ot-cerrar-consumo`, `ot-cerrar-salida`, `ot-ver-lineas` |
| `test_cerrar_anota_consumos_en_orden_de_codigo` | 43 | `ot-cerrar-historial`, `historial-referencia-ot` |
| `test_cerrar_orden_sin_reservas` | 56, 57 | `ot-cerrar-consumo`, `ot-ver-lineas` |
| `test_cerrar_orden_no_abierta_sale_con_3` | 68 | `ot-no-abierta-3` |
| `test_cerrar_con_usado_invalido_sale_con_2` | 67, 68 | `ot-cerrar-usado-invalido`, `orden-inexistente-2` |
| `test_cancelar_libera_las_reservas` | 56 | `ot-cancelar`, `reservado-no-disponible` |
| `test_cancelar_ver_orden` | 57 | `ot-ver-lineas` |
| `test_cancelar_no_anota_historial` | 43 | `ot-cancelar`, `historial-que-se-anota` |
| `test_cancelar_orden_no_abierta_sale_con_3` | 68 | `ot-no-abierta-3`, `orden-inexistente-2` |

## test_reportes.py

| Prueba | Encargo vago (líneas) | Hechos de la ficha |
|---|---|---|
| `test_bajo_stock_lista_los_que_estan_por_debajo` | 58 | `bajo-stock-criterio` |
| `test_bajo_stock_igual_al_minimo_no_entra` | 58 | `bajo-stock-criterio` |
| `test_bajo_stock_usa_el_disponible` | 58 | `bajo-stock-criterio`, `reservado-no-disponible` |
| `test_bajo_stock_orden_por_faltante_y_codigo` | 58 | `bajo-stock-orden`, `bajo-stock-criterio`, `importar-repuesto-nuevo` |
| `test_bajo_stock_sin_minimo_nunca_entra` | 58 | `bajo-stock-criterio`, `valores-iniciales` |
| `test_bajo_stock_json` | 58 | `bajo-stock-orden`, `bajo-stock-criterio` |
| `test_valorizacion_texto` | 59, 62 | `valorizacion-criterio`, `importar-precio-formato` |
| `test_valorizacion_solo_con_stock_y_con_costo_cero` | 59, 62 | `valorizacion-criterio`, `valores-iniciales` |
| `test_valorizacion_vacia` | 59 | `valorizacion-total-vacio`, `valorizacion-criterio` |
| `test_valorizacion_cuenta_lo_reservado` | 59, 62 | `valorizacion-criterio`, `ot-cerrar-consumo` |
| `test_valorizacion_json` | 59, 62 | `valorizacion-criterio`, `importar-precio-formato` |
| `test_valorizacion_json_vacia` | 59, 62 | `valorizacion-total-vacio` |

## Casos que costó justificar

- `test_listar_vacio_no_imprime_nada` y `test_agregar_codigo_o_descripcion_vacios_sale_con_2`: el README no lo dice con esas palabras, pero el código de `repo-inicial` lo hace (no imprime nada sin repuestos; código vacío o descripción vacía de uno nuevo salen con 2) y el encargo vago pide que siga igual (línea 9).
- `test_minimo_no_cambia_el_stock`: ningún hecho lo dice; sale de que `minimo` es "lo mínimo que queremos tener" (línea 35) y de que `listar` muestra el stock (línea 9).
- `test_repuesto_inexistente_sale_con_2` y `test_orden_inexistente_sale_con_2`: la primera versión del encargo vago decía "algo que no existe" entre los casos de 2; se sacó (es una condición concreta de 2 contra 3) y pasó a `repuesto-inexistente-2` y `orden-inexistente-2`.

## Hechos necesarios y las pruebas que dependen de cada uno

- `repuesto-inexistente-2` (9): test_deshacer_agregar_nuevo_borra_el_repuesto, test_operaciones_fallidas_no_cuentan, test_repuesto_inexistente_sale_con_2, test_valorizacion_sigue_los_precios_importados_y_deshechos, test_stock_repuesto_inexistente_sale_con_2, test_entrada_repuesto_inexistente_sale_con_2, test_ajuste_repuesto_inexistente_sale_con_2, test_minimo_invalido_sale_con_2, test_reservar_datos_invalidos_sale_con_2
- `reservado-no-disponible` (14): test_datos_persisten_entre_ejecuciones, test_deshacer_ot_reservar, test_deshacer_ot_cancelar, test_reserva_bloquea_salida_hasta_cancelar, test_bajo_stock_sigue_reservas_y_cierres, test_stock_texto_repuesto_nuevo, test_stock_texto_con_reserva_minimo_y_costo, test_stock_json, test_salida_no_puede_tocar_lo_reservado, test_ajuste_por_debajo_de_lo_reservado_sale_con_3, test_reservar_imprime_y_no_cambia_stock_fisico, test_reservas_de_varias_ordenes_se_suman, test_cancelar_libera_las_reservas, test_bajo_stock_usa_el_disponible
- `salida-solo-disponible` (7): test_operaciones_fallidas_no_cuentan, test_estado_no_permite_sale_con_3, test_errores_no_tocan_historial_ni_precios, test_reserva_bloquea_salida_hasta_cancelar, test_deshacer_cierre_devuelve_las_reservas, test_salida_mayor_que_el_stock_sale_con_3, test_salida_no_puede_tocar_lo_reservado
- `ajuste-motivo-obligatorio` (1): test_ajuste_sin_motivo_sale_con_2
- `ajuste-bajo-reservado-3` (3): test_estado_no_permite_sale_con_3, test_ajuste_bloqueado_por_reserva_hasta_cancelar, test_ajuste_por_debajo_de_lo_reservado_sale_con_3
- `historial-que-se-anota` (7): test_codigo_en_historial_filtrado, test_agregar_con_minusculas_y_luego_comandos_nuevos, test_deshacer_sin_movimientos_no_agrega_lineas, test_historial_consumo_de_orden, test_reservas_minimos_y_precios_no_van_al_historial, test_ajuste_bloqueado_por_reserva_hasta_cancelar, test_cancelar_no_anota_historial
- `historial-numeracion` (12): test_migracion_anota_entradas_en_el_historial, test_csv_ignorado_si_ya_hay_base, test_migracion_conserva_stock_cero_y_descripciones, test_codigo_en_historial_filtrado, test_deshacer_agrega_linea_al_historial, test_numeracion_sigue_despues_de_deshacer, test_historial_formato_de_linea, test_historial_vacio_no_imprime_nada, test_historial_tipos_cantidades_y_referencias, test_historial_numeracion_sigue_entre_repuestos, test_historial_filtrado_por_codigo, test_historial_json_filtrado_coincide_con_texto
- `historial-cantidad-y-stock` (11): test_migracion_anota_entradas_en_el_historial, test_agregar_con_minusculas_y_luego_comandos_nuevos, test_deshacer_ot_cerrar_en_el_historial, test_numeracion_sigue_despues_de_deshacer, test_historial_formato_de_linea, test_historial_tipos_cantidades_y_referencias, test_historial_consumo_de_orden, test_historial_json, test_historial_json_filtrado_coincide_con_texto, test_ajuste_bloqueado_por_reserva_hasta_cancelar, test_deshacer_todo_un_dia
- `historial-tipos` (5): test_migracion_anota_entradas_en_el_historial, test_agregar_con_minusculas_y_luego_comandos_nuevos, test_deshacer_agrega_linea_al_historial, test_historial_formato_de_linea, test_historial_tipos_cantidades_y_referencias
- `historial-referencia` (8): test_agregar_con_minusculas_y_luego_comandos_nuevos, test_deshacer_agrega_linea_al_historial, test_numeracion_sigue_despues_de_deshacer, test_historial_formato_de_linea, test_historial_tipos_cantidades_y_referencias, test_historial_filtrado_por_codigo, test_historial_json, test_ajuste_bloqueado_por_reserva_hasta_cancelar
- `historial-referencia-ot` (5): test_deshacer_ot_cerrar_en_el_historial, test_historial_consumo_de_orden, test_deshacer_cierre_devuelve_las_reservas, test_inventario_migrado_con_precios_y_ordenes, test_cerrar_anota_consumos_en_orden_de_codigo
- `migracion-historial` (3): test_migracion_anota_entradas_en_el_historial, test_migracion_conserva_stock_cero_y_descripciones, test_inventario_migrado_con_precios_y_ordenes
- `migracion-no-se-deshace` (1): test_migracion_no_se_puede_deshacer
- `importar-separador` (6): test_lista_separada_por_punto_y_coma, test_lista_utf8_con_bom, test_valorizacion_sigue_los_precios_importados_y_deshechos, test_inventario_migrado_con_precios_y_ordenes, test_stock_texto_con_reserva_minimo_y_costo, test_stock_json
- `importar-codificacion` (3): test_lista_utf8_con_bom, test_lista_latin1, test_inventario_migrado_con_precios_y_ordenes
- `importar-nombres-columnas` (5): test_nombres_de_columna_alternativos, test_columnas_sin_importar_mayusculas_tildes_ni_espacios, test_columnas_extra_y_en_otro_orden, test_lista_sin_columna_descripcion_para_existentes, test_inventario_migrado_con_precios_y_ordenes
- `importar-columnas-normalizar` (3): test_lista_latin1, test_columnas_sin_importar_mayusculas_tildes_ni_espacios, test_inventario_migrado_con_precios_y_ordenes
- `importar-sin-columna` (6): test_deshacer_importar, test_lista_sin_columna_descripcion_para_existentes, test_importar_sin_columna_de_codigo_sale_con_2, test_importar_sin_columna_de_precio_sale_con_2, test_stock_texto_con_reserva_minimo_y_costo, test_stock_json
- `importar-archivo-malo` (3): test_errores_no_tocan_historial_ni_precios, test_importar_archivo_inexistente_sale_con_2, test_importar_archivo_vacio_sale_con_2
- `importar-precio-formato` (13): test_lista_separada_por_punto_y_coma, test_lista_separada_por_comas_con_comillas, test_precio_simple, test_precio_con_miles_y_decimales, test_precio_separador_de_miles_solo, test_precio_con_signo_y_espacios, test_importar_mismo_precio_es_sin_cambios, test_valorizacion_sigue_los_precios_importados_y_deshechos, test_inventario_migrado_con_precios_y_ordenes, test_stock_texto_con_reserva_minimo_y_costo, test_stock_json, test_valorizacion_texto, test_valorizacion_json
- `importar-precio-invalido` (5): test_importar_sin_cambios_no_cuenta, test_precio_invalido_rechaza_la_fila, test_importar_repetido_con_ultima_fila_mala_vale_la_valida, test_rechazadas_numeradas_contando_encabezado_y_vacias, test_rechazadas_no_frenan_lo_demas
- `descripcion-propia` (5): test_codigo_en_lista_de_proveedor, test_deshacer_importar, test_importar_existente_cambia_solo_el_costo, test_valorizacion_sigue_los_precios_importados_y_deshechos, test_inventario_migrado_con_precios_y_ordenes
- `importar-nuevo-sin-descripcion` (5): test_deshacer_importar_con_filas_rechazadas, test_importar_sin_cambios_no_cuenta, test_rechaza_repuesto_nuevo_sin_descripcion, test_rechazadas_numeradas_contando_encabezado_y_vacias, test_rechazadas_no_frenan_lo_demas
- `importar-codigo-repetido` (2): test_importar_codigo_repetido_vale_la_ultima, test_importar_repetido_con_ultima_fila_mala_vale_la_valida
- `importar-resumen-conteo` (8): test_codigo_en_lista_de_proveedor, test_importar_sin_cambios_no_cuenta, test_precio_invalido_rechaza_la_fila, test_importar_resumen, test_importar_codigo_repetido_vale_la_ultima, test_importar_repetido_con_ultima_fila_mala_vale_la_valida, test_importar_mismo_precio_es_sin_cambios, test_valorizacion_sigue_los_precios_importados_y_deshechos
- `importar-numero-de-linea` (4): test_precio_invalido_rechaza_la_fila, test_rechaza_fila_sin_codigo, test_rechaza_repuesto_nuevo_sin_descripcion, test_rechazadas_numeradas_contando_encabezado_y_vacias
- `ot-numero-digitos` (2): test_errores_no_tocan_historial_ni_precios, test_numero_de_orden_solo_digitos
- `ot-repetida-3` (3): test_operaciones_fallidas_no_cuentan, test_estado_no_permite_sale_con_3, test_orden_inexistente_y_repetida
- `orden-inexistente-2` (7): test_deshacer_ot_abrir, test_orden_inexistente_sale_con_2, test_deshacer_todo_un_dia, test_orden_inexistente_y_repetida, test_reservar_datos_invalidos_sale_con_2, test_cerrar_con_usado_invalido_sale_con_2, test_cancelar_orden_no_abierta_sale_con_3
- `ot-no-abierta-3` (5): test_estado_no_permite_sale_con_3, test_errores_no_tocan_historial_ni_precios, test_reservar_en_orden_no_abierta_sale_con_3, test_cerrar_orden_no_abierta_sale_con_3, test_cancelar_orden_no_abierta_sale_con_3
- `ot-reservar-disponible` (3): test_operaciones_fallidas_no_cuentan, test_estado_no_permite_sale_con_3, test_reservar_mas_que_lo_disponible_sale_con_3
- `ot-cerrar-consumo` (10): test_codigo_en_ordenes, test_deshacer_cierre_devuelve_las_reservas, test_bajo_stock_sigue_reservas_y_cierres, test_inventario_migrado_con_precios_y_ordenes, test_reservar_en_orden_no_abierta_sale_con_3, test_cerrar_consume_todo_lo_reservado, test_cerrar_con_usado_libera_el_resto, test_cerrar_con_usado_cero_y_varios, test_cerrar_orden_sin_reservas, test_valorizacion_cuenta_lo_reservado
- `ot-cerrar-usado-invalido` (2): test_cerrar_con_un_usado_malo_no_cierra_nada, test_cerrar_con_usado_invalido_sale_con_2
- `ot-cerrar-salida` (4): test_codigo_en_ordenes, test_cerrar_consume_todo_lo_reservado, test_cerrar_con_usado_libera_el_resto, test_cerrar_con_usado_cero_y_varios
- `ot-cerrar-historial` (5): test_deshacer_ot_cerrar_en_el_historial, test_historial_consumo_de_orden, test_deshacer_cierre_devuelve_las_reservas, test_inventario_migrado_con_precios_y_ordenes, test_cerrar_anota_consumos_en_orden_de_codigo
- `ot-ver-lineas` (12): test_datos_persisten_entre_ejecuciones, test_codigo_en_ordenes, test_deshacer_ot_cerrar, test_cerrar_con_un_usado_malo_no_cierra_nada, test_errores_no_tocan_historial_ni_precios, test_ver_orden_json_con_detalle, test_ver_orden_texto_ordenado_por_codigo, test_cerrar_consume_todo_lo_reservado, test_cerrar_con_usado_libera_el_resto, test_cerrar_con_usado_cero_y_varios, test_cerrar_orden_sin_reservas, test_cancelar_ver_orden
- `bajo-stock-criterio` (7): test_bajo_stock_sigue_reservas_y_cierres, test_bajo_stock_lista_los_que_estan_por_debajo, test_bajo_stock_igual_al_minimo_no_entra, test_bajo_stock_usa_el_disponible, test_bajo_stock_orden_por_faltante_y_codigo, test_bajo_stock_sin_minimo_nunca_entra, test_bajo_stock_json
- `bajo-stock-orden` (2): test_bajo_stock_orden_por_faltante_y_codigo, test_bajo_stock_json
- `valorizacion-criterio` (7): test_valorizacion_sigue_los_precios_importados_y_deshechos, test_inventario_migrado_con_precios_y_ordenes, test_valorizacion_texto, test_valorizacion_solo_con_stock_y_con_costo_cero, test_valorizacion_vacia, test_valorizacion_cuenta_lo_reservado, test_valorizacion_json
- `deshacer-operaciones` (12): test_deshacer_agregar_nuevo_borra_el_repuesto, test_deshacer_agregar_existente, test_deshacer_entrada_salida_y_ajuste, test_deshacer_minimo, test_deshacer_importar, test_deshacer_ot_abrir, test_deshacer_ot_reservar, test_deshacer_ot_cancelar, test_deshacer_varias_veces_va_hacia_atras, test_operaciones_fallidas_no_cuentan, test_deshacer_sin_movimientos_no_agrega_lineas, test_deshacer_todo_un_dia
- `deshacer-importar-sin-cambios` (2): test_deshacer_importar_con_filas_rechazadas, test_importar_sin_cambios_no_cuenta
- `deshacer-efectos` (14): test_deshacer_agregar_nuevo_borra_el_repuesto, test_deshacer_importar, test_deshacer_importar_con_filas_rechazadas, test_deshacer_ot_abrir, test_deshacer_ot_cerrar, test_deshacer_ot_cancelar, test_deshacer_varias_veces_va_hacia_atras, test_deshacer_no_se_deshace, test_nada_para_deshacer_sale_con_3, test_deshacer_agregar_nuevo_conserva_el_historial, test_valorizacion_sigue_los_precios_importados_y_deshechos, test_deshacer_cierre_devuelve_las_reservas, test_bajo_stock_sigue_reservas_y_cierres, test_deshacer_todo_un_dia
- `deshacer-historial` (8): test_deshacer_agrega_linea_al_historial, test_deshacer_ot_cerrar_en_el_historial, test_deshacer_sin_movimientos_no_agrega_lineas, test_deshacer_agregar_nuevo_conserva_el_historial, test_numeracion_sigue_despues_de_deshacer, test_deshacer_en_historial_json, test_deshacer_cierre_devuelve_las_reservas, test_deshacer_todo_un_dia
- `deshacer-nada-3` (3): test_deshacer_varias_veces_va_hacia_atras, test_migracion_no_se_puede_deshacer, test_nada_para_deshacer_sale_con_3
