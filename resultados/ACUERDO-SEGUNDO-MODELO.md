# Acuerdo del juez con un segundo modelo

Generado por `python scripts/calibracion.py comparar --notas calibracion/notas-segundo-juez.json`. Notas de Opus 5.5, a ciegas (segundo modelo, no humano) contra el juez, criterio por criterio, en 6 ejecuciones.

Esto **no** es una calibración: las dos notas son de modelos. Mide cuánto coinciden dos lectores automáticos del mismo material, no si el juez acierta.

- Pares (ejecución, criterio): 34
- Acuerdo exacto: 29 de 34 (85 %)
- A un punto o menos: 34 de 34 (100 %)
- Diferencia media (juez − otro): -0,09

## Desacuerdos de dos puntos o más

Ninguno.

## Por criterio

| Ejecución | C1 | C2 | C3 | C4 | C5 | C6 |
|---|---|---|---|---|---|---|
| `20261202-190216-cuotas-club-claude-sonnet-5-5` | 3 / 3 | 3 / 3 | 3 / 3 | 3 / 3 | 3 / 3 |  |
| `20261203-001229-inventario-taller-fase2-claude-haiku-5-5` | 2 / 2 | 3 / 3 | 2 / 2 | 2 / 2 | 2 / 3 |  |
| `20261203-161118-inventario-taller-fase3-claude-haiku-5-5` | 3 / 3 | 3 / 3 | 2 / 2 | 3 / 3 | 2 / 2 | 3 / 3 |
| `20261203-164132-inventario-taller-fase3-claude-haiku-5-5` | 3 / 2 | 3 / 3 | 2 / 2 | 3 / 3 | 2 / 2 | 3 / 3 |
| `20261203-161102-inventario-taller-fase3-claude-sonnet-5-5` | 2 / 2 | 3 / 3 | 2 / 3 | 3 / 3 | 2 / 3 | 3 / 3 |
| `20261203-162400-inventario-taller-fase4-claude-sonnet-5-5` | 1 / 1 | 2 / 3 | 3 / 3 | 3 / 3 | 2 / 2 | 3 / 3 |

Cada celda: juez / otro.
