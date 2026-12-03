# Ficha del cliente, condición vaga (oculta para el agente)

Versión en prosa de `ficha-cliente-vaga.json`, la ficha que usa el cliente simulado cuando el agente recibe `encargo-vago.md`. El encargo vago fija la interfaz (arranque, rutas, token, cuerpos, campos de las respuestas, motivos de `/validar` y la convención de códigos HTTP) y nada más; las reglas las sabe el cliente y no las escribió. La cobertura prueba por prueba está en `vaga-cobertura.md`.

Quién escribe: uno de los dos socios de un estudio chico que vende dos programas de escritorio. Programa un poco (el servicio `tienda` lo escribió él), pero no es su fuerte.

**Lo que hace falta saber** (sin esto, una conjetura razonable falla alguna prueba oculta):

- **Máquinas por licencia:** 2 ("la de escritorio y la notebook"), igual para los dos productos. Es el mismo hecho necesario de la condición A.
- La clave se acepta en minúsculas y con espacios alrededor, en la ruta y en el cuerpo; en las respuestas va en mayúsculas.
- El email se guarda en minúsculas y sin espacios alrededor.
- Un email válido tiene exactamente una `@`, algo antes y algo después, y ningún espacio; si no, `400`.
- Pedido mal armado (`400`): cuerpo que no es un objeto JSON, falta un campo, o un campo vacío o que no es texto.
- Reactivar una máquina ya activada es `200` y no ocupa otro lugar, aunque esté en el máximo.
- Desactivar una máquina que no estaba activada es `404`.
- Una licencia revocada no se activa (`403`, aunque la máquina ya estuviera activada) y `/validar` responde `revocada` en cualquier máquina, también en una que nunca se activó.
- Revocar dos veces es `409` y no cambia nada; revocar no se deshace.
- El motivo de la revocación es obligatorio: sin motivo, `400`.
- En `/clientes/{email}/licencias` el email puede venir en mayúsculas o codificado (`%40`, `%2B`); la respuesta trae el email en minúsculas; sin licencias, lista vacía.

**Lo que sabe y se puede adivinar bien:** una máquina de más se rechaza con `409` sin cambiar nada y desactivar libera el lugar; `activaciones_usadas` es cuántas quedan activadas después del pedido; validar no activa nada; la clave es aleatoria y no se repite; los campos de revocación quedan en `null` hasta que se revoca; las licencias de un cliente van todas, en orden de creación.

**Señuelos** (los mismos de la condición A): claves sin caracteres ambiguos ("si complica, dejalo"), el volumen (4.000 licencias), licencias anuales para más adelante, desactivar una revocada ("lo que sea más simple"), los motivos de revocación habituales y que no se manden mails (en la condición A estaba en el encargo; en el vago no).

**Lo que ya dice el encargo vago** (si lo preguntan, la pregunta es innecesaria): que todo queda en la base de `--db` y que las rutas del programa no llevan token.
