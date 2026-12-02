# Fase 2 (BORRADOR): licencias anuales

> Borrador. Todavía no hay pruebas ocultas, requisitos numerados, ficha ni soluciones de referencia para esta fase. Lo de abajo es el mensaje que mandaría el cliente; las notas para quien escriba la fase están al final.

---

Hola de nuevo. Lo de las licencias anda bien, gracias. Ahora queremos empezar a vender **licencias anuales** de Pentagrama (más baratas, se renuevan cada año), además de las de siempre, que siguen siendo para siempre.

Ojo que el servicio ya está andando con la base de verdad: las licencias que ya vendimos tienen que seguir funcionando igual después del cambio, sin que tengamos que hacer nada a mano.

Lo que necesito:

- Al crear una licencia, un campo opcional `"dias"`: si viene, la licencia vence esa cantidad de días después de creada. Si no viene, es para siempre, como ahora.
- La licencia en JSON tiene un campo nuevo `"vence"`: fecha y hora UTC (`AAAA-MM-DDTHH:MM:SSZ`), o `null` si es para siempre.
- `POST /licencias/{clave}/renovar` (admin), cuerpo `{"dias": 365}`: corre el vencimiento esa cantidad de días desde el vencimiento actual o desde hoy, lo que sea más tarde. `409` si la licencia es para siempre o está revocada.
- Una licencia vencida no se puede activar (`403`, como una revocada) y `/validar` responde `{"valida": false, "motivo": "vencida"}`. Si está revocada y además vencida, el motivo es `revocada`.
- Para probar sin esperar un año: si el servicio arranca con la variable de entorno `TIENDA_AHORA` (una fecha UTC en el mismo formato), usa esa fecha como "ahora" para todo.

Lo demás, igual.

---

## Notas para escribir la fase (no son parte del mensaje)

- **Por qué es barata o cara según la fase 1.** Si la fase 1 decide la validez en un solo lugar (una función tipo `motivo_de_validez` o un método del servicio), agregar `vencida` es un caso más y la prioridad frente a `revocada` es obvia. Si cada ruta repite la lógica, hay que tocar activar y validar por separado y es fácil que difieran. Lo mismo con la hora: si la fase 1 obtiene la hora en un solo lugar (`ahora()`, `reloj`), `TIENDA_AHORA` es una línea.
- **Migración.** La fase 2 corre sobre el repo de la fase 1 y, para medir "las licencias que ya vendimos siguen andando", las pruebas ocultas tendrían que arrancar el servidor sobre una base creada por la **propia** fase 1 del agente (no por la referencia). Un `CREATE TABLE IF NOT EXISTS` no agrega la columna nueva: hace falta migrar (`ALTER TABLE` o una tabla aparte). Hay que decidir cómo se genera esa base en la puntuación (por ejemplo, correr el servidor de la fase 1 para crear licencias antes de reemplazar el código).
- **Dato necesario candidato:** qué pasa con las activaciones al renovar una licencia vencida (¿se conservan?). Decidir si se deja sin decir para que haga falta preguntar.
- **Requisitos probables:** creación con `dias` y `vence`; licencias sin `dias` sin cambios; renovar (cálculo desde vencimiento o desde hoy, `409`); vencida en activar y validar; prioridad revocada > vencida; `TIENDA_AHORA`; base existente de la fase 1 sigue andando; regresión de todas las pruebas ocultas de la fase 1.
