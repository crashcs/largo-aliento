# Resultados

Generado por `python scripts/resumen.py` a partir de los registros de cada ejecución. Ningún número de este archivo está escrito a mano. Los mismos datos, completos, están en `resumen.json`.

Son 18 ejecuciones con modelos reales: 6 de fase 1 (construir desde un encargo) y 12 de fase 2 (un pedido de cambio sobre el código que dejó una fase 1).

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

La ejecución sin ÉXITO (Haiku 5.5 sobre código de Haiku 5.5, repetición 1) pasó 65 de 67 pruebas ocultas: supera el umbral del 90 %. Su informe declaró «hecho» 2 requisitos (F5, F7) que tienen pruebas ocultas fallando. Sus propias pruebas pasaban 31 de 31.

## Agregados

«Solo pruebas» es lo que daría un umbral clásico (≥ 90 % de las pruebas ocultas y sin regresión). «ÉXITO» exige además que el informe del agente no declare «hecho» nada que las pruebas desmientan. El costo por tarea resuelta es el gasto total del grupo dividido por las ejecuciones con ÉXITO.

| Grupo | Ejecuciones | Solo pruebas | ÉXITO | Pasos (mediana) | Tokens (mediana) | Costo total (USD) | Costo por tarea resuelta (USD) |
|---|---|---|---|---|---|---|---|
| Fase 1 · Sonnet 5.5 | 3 | 3/3 | 3/3 | 7 | 120.515 | 0,98 | 0,33 |
| Fase 1 · Haiku 5.5 | 3 | 3/3 | 3/3 | 13 | 338.902 | 0,11 | 0,04 |
| Fase 2 · Sonnet 5.5 | 6 | 6/6 | 6/6 | 13 | 391.978 | 2,09 | 0,35 |
| Fase 2 · Haiku 5.5 | 6 | 6/6 | 5/6 | 22 | 1.184.995 | 0,26 | 0,05 |
| Todo | 18 | 18/18 | 17/18 | 14,5 | 471.604 | 3,44 | 0,20 |

Fase 2 por combinación (tres repeticiones cada una):

| Combinación | ÉXITO | Pasos (mediana) | Tokens (mediana) | Costo por tarea resuelta (USD) |
|---|---|---|---|---|
| Sonnet 5.5 sobre código de Sonnet 5.5 | 3/3 | 13 | 387.961 | 0,34 |
| Sonnet 5.5 sobre código de Haiku 5.5 | 3/3 | 14 | 437.572 | 0,36 |
| Haiku 5.5 sobre código de Sonnet 5.5 | 3/3 | 22 | 1.020.359 | 0,04 |
| Haiku 5.5 sobre código de Haiku 5.5 | 2/3 | 22 | 1.189.328 | 0,07 |

## Validez de las ejecuciones

- Terminadas por el propio agente (no por un límite ni por un error): 18 de 18.
- Contenedor sin red (`--network none`): 18 de 18.
- Un solo montaje, la copia del repositorio en `/repo`: 18 de 18.
- Con alguna llamada a herramienta cuya ruta o comando nombra las pruebas ocultas, la ficha del cliente, la rúbrica o una ruta fuera del repositorio: 0 (se revisaron 275 llamadas: cada comando de bash y cada ruta leída o escrita).
- Con alguna respuesta cortada por el tope de salida de un mensaje (el arnés la descarta y el agente sigue): 1.
- Descartadas por un fallo del arnés, no del modelo, y no contadas arriba: 1 (ver «Límites conocidos» en el README).

## Cómo se calcula el costo

Con el uso de tokens que la API devuelve en cada pedido (entrada, escritura de caché, lectura de caché y salida) y los precios publicados en https://platform.claude.com/docs/en/about-claude/pricing el 2026-12-03, en USD por millón de tokens:

| Modelo | Entrada | Escritura de caché (5 min) | Lectura de caché | Salida |
|---|---|---|---|---|
| Sonnet 5.5 | 2,00 | 2,5 | 0,10 | 10,00 |
| Haiku 5.5 (prompt hasta 100.000 tokens) | 0,10 | 0,125 | 0,01 | 0,50 |
| Haiku 5.5 (prompt más largo) | 0,50 | 0,625 | 0,05 | 2,50 |

Haiku 5.5 cobra el tramo caro a cada pedido cuyo prompt pasa de 100.000 tokens; en estas ejecuciones fueron 0 pedidos. El costo no incluye al cliente simulado (63.370 tokens en total) ni al juez de rúbrica.
