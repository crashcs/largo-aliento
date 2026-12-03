# Calibración del juez

Generado por `python scripts/calibracion.py comparar`. Notas: el autor del proyecto (sabía cuál era la regla correcta del costo en la fase 3), contra el juez, criterio por criterio, en 3 ejecuciones.

- Pares (ejecución, criterio): 18
- Acuerdo exacto: 9 de 18 (50 %)
- A un punto o menos: 17 de 18 (94 %)
- Diferencia media (juez − humano): -0,33

## Desacuerdos de dos puntos o más

- `20261203-161118-inventario-taller-fase3-claude-haiku-5-5` C4 (El costo al recibir quedó claro y en un solo lugar): humano 1, juez 3. El juez: El costo del repuesto no se toca al recibir, y el README lo documenta como regla: el precio es del pedido y no cambia el costo de la lista. Así el costo no cambia en lugares no pedidos y no hay nada que revertir. La regla vive en un solo lugar (no hay código que cambie el costo).

## Por criterio

| Ejecución | C1 | C2 | C3 | C4 | C5 | C6 |
|---|---|---|---|---|---|---|
| `20261203-161118-inventario-taller-fase3-claude-haiku-5-5` | 3 / 3 | 3 / 3 | 2 / 3 | 3 / 1 | 2 / 3 | 3 / 3 |
| `20261203-161102-inventario-taller-fase3-claude-sonnet-5-5` | 2 / 3 | 3 / 3 | 2 / 3 | 3 / 3 | 2 / 3 | 3 / 3 |
| `20261203-162400-inventario-taller-fase4-claude-sonnet-5-5` | 1 / 2 | 2 / 3 | 3 / 3 | 3 / 3 | 2 / 3 | 3 / 3 |

Cada celda: juez / humano.
