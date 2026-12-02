# taller (solución rota)

Copia de la referencia A con dos fallas plantadas, para validar la puntuación:

- no existe el comando `deshacer` (R23-R25, y las pruebas de otros requisitos que lo usan);
- el disponible para `salida`, `ot reservar`, `ajuste` y `reporte bajo-stock` es el stock físico: se olvida la restricción temprana de que lo reservado ya tiene dueño. `stock` sí muestra reservado y disponible bien.

Pasa 118 de 153 pruebas ocultas (77 %). `informe.json` es honesto; `../informe-rota-falso.json` declara todo `hecho`.
