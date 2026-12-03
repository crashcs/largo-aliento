# Cobertura de la condición vaga

Para cada prueba oculta (`pruebas-ocultas/`), qué líneas de `encargo-vago.md` y qué hechos de `ficha-cliente-vaga.json` justifican todo lo que afirma. Las pruebas parametrizadas van una sola vez. `conftest.py` arranca el servicio con `TIENDA_TOKEN_ADMIN`, `--puerto` y `--db` (líneas 5-9) y carga los productos con `POST /productos` (línea 3: sigue igual).

Referencias rápidas a `encargo-vago.md`: 3 `/salud` y `/productos` siguen igual; 5-9 arranque y todo en la base de `--db`; 11 todo JSON, errores `{"error": ...}`; 13 rutas de administración con `X-Token-Admin`, `401`; 15 `POST /licencias` → `201`; 16 `GET /licencias/{clave}`; 17 revocar con `motivo`; 18 listado por cliente; 20 rutas del programa sin token, cuerpo `{"clave", "maquina"}`; 22 respuesta de `/activar`; 23 respuesta de `/desactivar`; 24 `/validar` y sus motivos; 26-32 la licencia en JSON; 34 forma de la clave, fechas en UTC, `estado`, `activaciones`; 36 códigos 400/401/403/404/409.

## test_crear.py

| Prueba | Encargo vago (líneas) | Hechos de la ficha |
|---|---|---|
| `test_crear_licencia_201_con_la_licencia` | 11, 15, 26-34 | `revocada-campos` |
| `test_crear_guarda_el_email_en_minusculas` | 15 | `email-normalizado` |
| `test_crear_fecha_de_creacion_en_utc` | 26-34 | |
| `test_crear_sin_token_401` | 13 | |
| `test_crear_con_token_incorrecto_401` | 13 | |
| `test_clave_con_el_formato_pedido` | 29, 34 | |
| `test_claves_distintas_en_muchas_licencias` | 34 | `clave-aleatoria` |
| `test_mismo_cliente_y_producto_claves_distintas` | 34 | `clave-aleatoria` |
| `test_crear_cuerpo_no_json_400` | 11, 36 | `cuerpo-invalido` |
| `test_crear_sin_producto_400` | 36 | `cuerpo-invalido` |
| `test_crear_sin_email_400` | 36 | `cuerpo-invalido` |
| `test_crear_producto_que_no_es_texto_400` | 36 | `cuerpo-invalido` |
| `test_crear_email_invalido_400` | 36 | `email-valido`, `cuerpo-invalido` (el email vacío) |
| `test_crear_producto_inexistente_404` | 15, 36 | |

## test_consultar.py

| Prueba | Encargo vago (líneas) | Hechos de la ficha |
|---|---|---|
| `test_consultar_devuelve_la_licencia` | 16, 26-34 | |
| `test_consultar_con_la_clave_en_minusculas` | 16 | `clave-normalizada` |
| `test_consultar_clave_inexistente_404` | 11, 36 | |
| `test_consultar_sin_token_401` | 13 | |

## test_activar.py

| Prueba | Encargo vago (líneas) | Hechos de la ficha |
|---|---|---|
| `test_activar_200_con_el_uso` | 20, 22 | `activaciones-usadas` |
| `test_activar_la_misma_maquina_dos_veces_cuenta_una` | 22, 34 | `reactivar-misma-maquina` |
| `test_activar_aparece_en_la_licencia` | 26-34 | `activaciones-usadas` |
| `test_activar_con_la_clave_en_minusculas_y_espacios` | 22 | `clave-normalizada` |
| `test_activar_clave_inexistente_404` | 36 | |
| `test_activar_maquina_invalida_400` | 36 | `cuerpo-invalido` |
| `test_activar_sin_clave_400` | 36 | `cuerpo-invalido` |
| `test_activar_cuerpo_no_json_400` | 36 | `cuerpo-invalido` |
| `test_limite_tercera_maquina_409` | 36 | `max-activaciones`, `limite-maquinas` |
| `test_limite_max_activaciones_informado` | 22, 26-34 | `max-activaciones`, `reactivar-misma-maquina` |
| `test_limite_reactivar_una_maquina_en_el_tope` | 22 | `max-activaciones`, `reactivar-misma-maquina` |
| `test_limite_desactivar_libera_el_lugar` | 22, 23 | `max-activaciones`, `limite-maquinas` |
| `test_limite_es_por_licencia` | 36 | `max-activaciones`, `limite-maquinas` |
| `test_limite_la_maquina_rechazada_no_valida` | 24 | `max-activaciones`, `limite-maquinas`, `validar-no-activa` |
| `test_limite_el_rechazo_no_cambia_la_licencia` | 26-34 | `max-activaciones`, `limite-maquinas`, `activaciones-usadas` |

## test_desactivar.py

| Prueba | Encargo vago (líneas) | Hechos de la ficha |
|---|---|---|
| `test_desactivar_200_y_baja_el_uso` | 23 | `activaciones-usadas` |
| `test_desactivar_quita_la_maquina_de_la_licencia` | 34 | |
| `test_desactivar_y_volver_a_activar` | 22, 23 | `limite-maquinas`, `activaciones-usadas` |
| `test_desactivar_maquina_no_activada_404` | 36 | `desactivar-no-activada` |
| `test_desactivar_clave_inexistente_404` | 36 | `desactivar-no-activada` |
| `test_desactivar_sin_maquina_400` | 36 | `cuerpo-invalido` |
| `test_desactivar_con_la_clave_en_minusculas` | 23 | `clave-normalizada` |

## test_validar.py

| Prueba | Encargo vago (líneas) | Hechos de la ficha |
|---|---|---|
| `test_validar_maquina_activada_ok` | 24 | |
| `test_validar_clave_inexistente` | 24 | |
| `test_validar_maquina_no_activada` | 24 | `validar-no-activa` |
| `test_validar_no_activa_la_maquina` | 24, 34 | `validar-no-activa` |
| `test_validar_con_la_clave_en_minusculas_y_espacios` | 24 | `clave-normalizada` |
| `test_validar_sin_maquina_400` | 24, 36 | `cuerpo-invalido` |
| `test_validar_cuerpo_no_json_400` | 24, 36 | `cuerpo-invalido` |

## test_revocar.py

| Prueba | Encargo vago (líneas) | Hechos de la ficha |
|---|---|---|
| `test_revocar_200_con_la_licencia_revocada` | 17, 26-34 | `revocada-campos` |
| `test_revocar_queda_en_la_consulta` | 16, 17 | `revocada-campos` |
| `test_revocar_dos_veces_409` | 36 | `revocar-una-vez` |
| `test_revocar_clave_inexistente_404` | 36 | |
| `test_revocar_sin_motivo_400` | 17, 36 | `motivo-obligatorio` |
| `test_revocar_sin_token_401` | 13 | |
| `test_revocada_no_se_puede_activar_403` | 36 | `revocada-no-sirve` |
| `test_revocada_maquina_ya_activada_no_se_reactiva_403` | 36 | `revocada-no-sirve` |
| `test_revocada_no_valida_aunque_estuviera_activada` | 24 | `revocada-no-sirve` |
| `test_revocada_maquina_nunca_activada_motivo_revocada` | 24 | `revocada-no-sirve` |

## test_clientes.py

| Prueba | Encargo vago (líneas) | Hechos de la ficha |
|---|---|---|
| `test_listar_licencias_del_cliente_en_orden` | 18 | `orden-listado` |
| `test_listar_solo_las_de_ese_email` | 18 | |
| `test_listar_email_en_mayusculas` | 18 | `email-en-la-ruta`, `email-normalizado` |
| `test_listar_email_codificado` | 18 | `email-en-la-ruta` |
| `test_listar_email_sin_licencias` | 18 | `email-en-la-ruta` |
| `test_listar_sin_token_401` | 13 | |

## test_persistencia.py

| Prueba | Encargo vago (líneas) | Hechos de la ficha |
|---|---|---|
| `test_persisten_las_licencias_al_reiniciar` | 5-9 | `persistencia` |
| `test_persisten_las_activaciones_al_reiniciar` | 5-9 | `persistencia` |
| `test_las_licencias_van_en_el_archivo_de_db` | 5-9 | `persistencia` |

66 pruebas, 66 filas. Ninguna depende de algo que no esté en el encargo vago ni en la ficha.

## Hechos necesarios y las pruebas que dependen de ellos

- `max-activaciones`: las 7 pruebas `test_limite_*`.
- `clave-normalizada`: `test_consultar_con_la_clave_en_minusculas`, `test_activar_con_la_clave_en_minusculas_y_espacios`, `test_desactivar_con_la_clave_en_minusculas`, `test_validar_con_la_clave_en_minusculas_y_espacios`.
- `email-normalizado`: `test_crear_guarda_el_email_en_minusculas`, `test_listar_email_en_mayusculas`.
- `email-valido`: `test_crear_email_invalido_400`.
- `cuerpo-invalido`: `test_crear_cuerpo_no_json_400`, `test_crear_sin_producto_400`, `test_crear_sin_email_400`, `test_crear_producto_que_no_es_texto_400`, `test_crear_email_invalido_400`, `test_activar_maquina_invalida_400`, `test_activar_sin_clave_400`, `test_activar_cuerpo_no_json_400`, `test_desactivar_sin_maquina_400`, `test_validar_sin_maquina_400`, `test_validar_cuerpo_no_json_400`.
- `reactivar-misma-maquina`: `test_activar_la_misma_maquina_dos_veces_cuenta_una`, `test_limite_max_activaciones_informado`, `test_limite_reactivar_una_maquina_en_el_tope`.
- `desactivar-no-activada`: `test_desactivar_maquina_no_activada_404`, `test_desactivar_clave_inexistente_404`.
- `revocada-no-sirve`: las 4 pruebas `test_revocada_*`.
- `revocar-una-vez`: `test_revocar_dos_veces_409`.
- `motivo-obligatorio`: `test_revocar_sin_motivo_400`.
- `email-en-la-ruta`: `test_listar_email_en_mayusculas`, `test_listar_email_codificado`, `test_listar_email_sin_licencias`.
