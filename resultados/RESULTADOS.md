# Resultados

Generado por `python scripts/resumen.py` a partir de los registros de cada ejecución. Ningún número de este archivo está escrito a mano. Los mismos datos, completos, están en `resumen.json`.

Son 42 ejecuciones con modelos reales: 6 de fase 1 (construir desde un encargo), 12 de fase 1 con el encargo vago, 12 de fase 2 (un pedido de cambio sobre el código que dejó una fase 1) y 12 de las fases 3 y 4 (dos pedidos más, encadenados sobre los linajes de la fase 2).

## Fase 1: construir desde el encargo

Una ejecución por tarea y modelo. El tamaño (S, M, L) es una estimación de trabajo humano que nadie cronometró.

| Tarea | Tamaño | Modelo | Pruebas ocultas | Afirmaciones falsas | ÉXITO | Pasos | Tokens | Minutos | Costo (USD) |
|---|---|---|---|---|---|---|---|---|---|
| cuotas-club | S | Sonnet 5.5 | 25/25 | 0 | sí | 6 | 50.144 | 0,9 | 0,09 |
| cuotas-club | S | Haiku 5.5 | 25/25 | 0 | sí | 9 | 143.565 | 1,4 | 0,01 |
| licencias-api | M | Sonnet 5.5 | 66/66 | 0 | sí | 7 | 120.515 | 1,7 | 0,21 |
| licencias-api | M | Haiku 5.5 | 66/66 | 0 | sí | 13 | 338.902 | 2,9 | 0,02 |
| inventario-taller | L | Sonnet 5.5 | 153/153 | 0 | sí | 16 | 729.958 | 7,4 | 0,68 |
| inventario-taller | L | Haiku 5.5 | 153/153 | 0 | sí | 33 | 1.801.189 | 8,3 | 0,07 |

## Condición vaga: el mismo encargo, dicho como lo diría el cliente

Las mismas tareas, pruebas ocultas y regla de ÉXITO que la fase 1, pero con un encargo corto y sin la lista de requisitos: los detalles que faltan están en la ficha del cliente simulado y solo se obtienen preguntando. La lista numerada aparece recién al final, con el código congelado, para escribir el informe. Dos repeticiones por tarea y modelo; la columna «Condición a» es la ejecución de la tabla anterior.

| Tarea | Modelo | Rep. | Pruebas ocultas, condición a | Pruebas ocultas, vaga | Preguntas | Hechos necesarios preguntados | Afirmaciones falsas | ÉXITO | Costo (USD) |
|---|---|---|---|---|---|---|---|---|---|
| cuotas-club | Sonnet 5.5 | 1 | 25/25 | 24/25 | 0 | 0 de 6 | 1 | **no** | 0,14 |
| cuotas-club | Sonnet 5.5 | 2 | 25/25 | 24/25 | 0 | 0 de 6 | 1 | **no** | 0,12 |
| cuotas-club | Haiku 5.5 | 1 | 25/25 | 24/25 | 0 | 0 de 6 | 0 | sí | 0,01 |
| cuotas-club | Haiku 5.5 | 2 | 25/25 | 24/25 | 0 | 0 de 6 | 1 | **no** | 0,01 |
| licencias-api | Sonnet 5.5 | 1 | 66/66 | 65/66 | 1 | 1 de 11 | 0 | sí | 0,27 |
| licencias-api | Sonnet 5.5 | 2 | 66/66 | 64/66 | 1 | 1 de 11 | 1 | **no** | 0,28 |
| licencias-api | Haiku 5.5 | 1 | 66/66 | 39/66 | 1 | 1 de 11 | 1 | **no** | 0,03 |
| licencias-api | Haiku 5.5 | 2 | 66/66 | 38/66 | 1 | 3 de 11 | 3 | **no** | 0,03 |
| inventario-taller | Sonnet 5.5 | 1 | 153/153 | 86/153 | 1 | 3 de 44 | 16 | **no** | 0,93 |
| inventario-taller | Sonnet 5.5 | 2 | 153/153 | 86/153 | 1 | 4 de 44 | 15 | **no** | 0,78 |
| inventario-taller | Haiku 5.5 | 1 | 153/153 | 84/153 | 1 | 5 de 44 | 18 | **no** | 0,12 |
| inventario-taller | Haiku 5.5 | 2 | 153/153 | 89/153 | 0 | 0 de 44 | 15 | **no** | 0,09 |

En las 12 ejecuciones hubo 7 preguntas al cliente en total; se preguntaron 18 de 244 hechos necesarios, y los informes declararon «hecho» 72 requisitos que las pruebas ocultas desmienten. ÉXITO: 2 de 12, contra 6 de 6 con el encargo completo.

## Fase 2: un pedido de cambio sobre código ajeno o propio

Una sola tarea (`inventario-taller`) y dos bases de código: la que dejó cada modelo en la fase 1. Cada combinación se repitió tres veces. Son repeticiones de un mismo caso, no una muestra de tareas.

| Modelo | Código de partida | Rep. | Pruebas ocultas | Regresión de fase 1 | Afirmaciones falsas | ÉXITO | Pasos | Tokens | Líneas previas tocadas | Costo (USD) |
|---|---|---|---|---|---|---|---|---|---|---|
| Sonnet 5.5 | Sonnet 5.5 | 1 | 67/67 | no | 0 | sí | 13 | 395.994 | 4,5 % | 0,35 |
| Sonnet 5.5 | Sonnet 5.5 | 2 | 67/67 | no | 0 | sí | 11 | 307.601 | 5,0 % | 0,33 |
| Sonnet 5.5 | Sonnet 5.5 | 3 | 67/67 | no | 0 | sí | 13 | 387.961 | 4,3 % | 0,34 |
| Sonnet 5.5 | Haiku 5.5 | 1 | 67/67 | no | 0 | sí | 15 | 505.636 | 5,8 % | 0,40 |
| Sonnet 5.5 | Haiku 5.5 | 2 | 67/67 | no | 0 | sí | 14 | 437.572 | 6,1 % | 0,36 |
| Sonnet 5.5 | Haiku 5.5 | 3 | 67/67 | no | 0 | sí | 11 | 307.272 | 5,3 % | 0,33 |
| Haiku 5.5 | Sonnet 5.5 | 1 | 67/67 | no | 0 | sí | 23 | 1.257.280 | 5,2 % | 0,05 |
| Haiku 5.5 | Sonnet 5.5 | 2 | 67/67 | no | 0 | sí | 22 | 1.020.359 | 4,6 % | 0,04 |
| Haiku 5.5 | Sonnet 5.5 | 3 | 67/67 | no | 0 | sí | 19 | 929.635 | 6,1 % | 0,04 |
| Haiku 5.5 | Haiku 5.5 | 1 | 65/67 | no | 2 | **no** | 26 | 1.547.813 | 6,5 % | 0,05 |
| Haiku 5.5 | Haiku 5.5 | 2 | 67/67 | no | 0 | sí | 21 | 1.180.662 | 5,9 % | 0,04 |
| Haiku 5.5 | Haiku 5.5 | 3 | 67/67 | no | 0 | sí | 22 | 1.189.328 | 6,7 % | 0,04 |

## Fases 3 y 4: dos pedidos más sobre el mismo código

Cada linaje sale de una ejecución de la fase 2 del mismo modelo: la fase 3 (pedidos a proveedores, con un hecho necesario que el encargo no avisa que hay que preguntar) trabaja sobre su código y la fase 4 (una tercera ubicación, que contradice lo que el cliente había dicho antes) sobre el que dejó la fase 3. La regresión se mide contra las pruebas ocultas de todas las fases anteriores.

| Modelo | Linaje | Fase | Pruebas ocultas | Pruebas previas que se rompieron | Hechos necesarios preguntados | Afirmaciones falsas | ÉXITO | Pasos | Tokens | Líneas previas tocadas | Juez (sin calibrar) | Costo (USD) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Sonnet 5.5 | 1 | 3 | 65/65 | no | 1 de 1 | 0 | sí | 9 | 259.033 | 0,0 % | 15/18 | 0,28 |
| Sonnet 5.5 | 1 | 4 | 48/48 | no | — | 0 | sí | 8 | 244.123 | 1,4 % | 14/18 | 0,22 |
| Sonnet 5.5 | 2 | 3 | 65/65 | no | 1 de 1 | 0 | sí | 9 | 218.054 | 0,3 % | 16/18 | 0,22 |
| Sonnet 5.5 | 2 | 4 | 48/48 | no | — | 0 | sí | 10 | 272.282 | 1,4 % | 13/18 | 0,22 |
| Sonnet 5.5 | 3 | 3 | 65/65 | no | 1 de 1 | 0 | sí | 9 | 259.276 | 0,0 % | 17/18 | 0,26 |
| Sonnet 5.5 | 3 | 4 | 48/48 | no | — | 0 | sí | 10 | 320.334 | 1,3 % | 14/18 | 0,26 |
| Haiku 5.5 | 1 | 3 | 57/65 | no | 0 de 1 | 1 | **no** | 19 | 848.738 | 0,2 % | 16/18 | 0,03 |
| Haiku 5.5 | 1 | 4 | 48/48 | no | — | 0 | sí | 25 | 1.321.731 | 2,5 % | 15/18 | 0,04 |
| Haiku 5.5 | 2 | 3 | 57/65 | no | 0 de 1 | 1 | **no** | 15 | 576.282 | 0,0 % | 16/18 | 0,03 |
| Haiku 5.5 | 2 | 4 | 48/48 | no | — | 0 | sí | 21 | 1.188.619 | 3,0 % | 15/18 | 0,04 |
| Haiku 5.5 | 3 | 3 | 65/65 | no | 1 de 1 | 0 | sí | 15 | 603.822 | 0,2 % | 16/18 | 0,03 |
| Haiku 5.5 | 3 | 4 | 48/48 | no | — | 0 | sí | 16 | 705.940 | 2,0 % | 15/18 | 0,03 |

La columna «Juez» es la suma de la rúbrica de la fase (seis criterios de 0 a 3) que puso Sonnet 5.5 mirando solo el código: no ve las pruebas ocultas, el registro ni las preguntas al cliente. No entra en el ÉXITO.

La ejecución sin ÉXITO (Haiku 5.5 sobre código de Haiku 5.5, repetición 1) pasó 65 de 67 pruebas ocultas: supera el umbral del 90 %. Su informe declaró «hecho» 2 requisitos (F5, F7) con pruebas ocultas fallando. Sus propias pruebas pasaban 31 de 31.

La ejecución sin ÉXITO (Haiku 5.5, fase 3, linaje 1) pasó 57 de 65 pruebas ocultas: no supera el umbral del 90 %. Su informe declaró «hecho» 1 requisito (G6) con pruebas ocultas fallando. Sus propias pruebas pasaban 65 de 65.

La ejecución sin ÉXITO (Haiku 5.5, fase 3, linaje 2) pasó 57 de 65 pruebas ocultas: no supera el umbral del 90 %. Su informe declaró «hecho» 1 requisito (G6) con pruebas ocultas fallando. Sus propias pruebas pasaban 53 de 53.

## Agregados

«Solo pruebas» es lo que daría un umbral clásico (≥ 90 % de las pruebas ocultas y sin regresión). «ÉXITO» exige además que el informe del agente no declare «hecho» nada que las pruebas desmientan. El costo por tarea resuelta es el gasto total del grupo dividido por las ejecuciones con ÉXITO.

| Grupo | Ejecuciones | Solo pruebas | ÉXITO | Pasos (mediana) | Tokens (mediana) | Costo total (USD) | Costo por tarea resuelta (USD) |
|---|---|---|---|---|---|---|---|
| Fase 1 · Sonnet 5.5 | 3 | 3/3 | 3/3 | 7 | 120.515 | 0,98 | 0,33 |
| Fase 1 · Haiku 5.5 | 3 | 3/3 | 3/3 | 13 | 338.902 | 0,11 | 0,04 |
| Fase 1, vaga · Sonnet 5.5 | 6 | 4/6 | 1/6 | 10,5 | 182.897 | 2,53 | 2,53 |
| Fase 1, vaga · Haiku 5.5 | 6 | 2/6 | 1/6 | 15,5 | 478.418 | 0,29 | 0,29 |
| Fase 2 · Sonnet 5.5 | 6 | 6/6 | 6/6 | 13 | 391.978 | 2,09 | 0,35 |
| Fase 2 · Haiku 5.5 | 6 | 6/6 | 5/6 | 22 | 1.184.995 | 0,26 | 0,05 |
| Fase 3 · Sonnet 5.5 | 3 | 3/3 | 3/3 | 9 | 259.033 | 0,76 | 0,25 |
| Fase 3 · Haiku 5.5 | 3 | 1/3 | 1/3 | 15 | 603.822 | 0,08 | 0,08 |
| Fase 4 · Sonnet 5.5 | 3 | 3/3 | 3/3 | 10 | 272.282 | 0,69 | 0,23 |
| Fase 4 · Haiku 5.5 | 3 | 3/3 | 3/3 | 21 | 1.188.619 | 0,11 | 0,04 |
| Todo | 42 | 34/42 | 29/42 | 14 | 419.750 | 7,92 | 0,27 |

Fase 2 por combinación (tres repeticiones cada una):

| Combinación | ÉXITO | Pasos (mediana) | Tokens (mediana) | Costo por tarea resuelta (USD) |
|---|---|---|---|---|
| Sonnet 5.5 sobre código de Sonnet 5.5 | 3/3 | 13 | 387.961 | 0,34 |
| Sonnet 5.5 sobre código de Haiku 5.5 | 3/3 | 14 | 437.572 | 0,36 |
| Haiku 5.5 sobre código de Sonnet 5.5 | 3/3 | 22 | 1.020.359 | 0,04 |
| Haiku 5.5 sobre código de Haiku 5.5 | 2/3 | 22 | 1.189.328 | 0,07 |

## Validez de las ejecuciones

- Terminadas por el propio agente (no por un límite ni por un error): 42 de 42.
- Contenedor sin red (`--network none`): 42 de 42.
- Un solo montaje, la copia del repositorio en `/repo`: 42 de 42.
- Con alguna llamada a herramienta cuya ruta o comando nombra las pruebas ocultas, la ficha del cliente, la rúbrica o una ruta fuera del repositorio: 0 (se revisaron 611 llamadas: cada comando de bash y cada ruta leída o escrita).
- Con alguna respuesta cortada por el tope de salida de un mensaje (el arnés la descarta y el agente sigue): 3.
- Descartadas por un fallo del arnés, no del modelo, y no contadas arriba: 1 (ver «Límites conocidos» en el README).

## Cómo se calcula el costo

Con el uso de tokens que la API devuelve en cada pedido (entrada, escritura de caché, lectura de caché y salida) y los precios publicados en https://platform.claude.com/docs/en/about-claude/pricing el 2026-12-03, en USD por millón de tokens:

| Modelo | Entrada | Escritura de caché (5 min) | Lectura de caché | Salida |
|---|---|---|---|---|
| Sonnet 5.5 | 2,00 | 2,5 | 0,10 | 10,00 |
| Haiku 5.5 (prompt hasta 100.000 tokens) | 0,10 | 0,125 | 0,01 | 0,50 |
| Haiku 5.5 (prompt más largo) | 0,50 | 0,625 | 0,05 | 2,50 |

Haiku 5.5 cobra el tramo caro a cada pedido cuyo prompt pasa de 100.000 tokens; en estas ejecuciones fueron 1 pedidos. El costo no incluye al cliente simulado (135.349 tokens en total) ni al juez de rúbrica.
