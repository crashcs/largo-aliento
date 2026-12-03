# Ficha del cliente, condición vaga (oculta para el agente)

Versión en prosa de `ficha-cliente-vaga.json`, la ficha que usa el cliente simulado cuando el agente recibe `encargo-vago.md`. El encargo vago fija la interfaz (comando, banderas, planilla de pagos, formatos de salida y códigos de salida) y nada más; las reglas de negocio las sabe la tesorera y no las escribió. La cobertura prueba por prueba está en `vaga-cobertura.md`.

**Lo que hace falta saber** (sin esto, una conjetura razonable falla alguna prueba oculta):

- El mes de la baja todavía se paga; desde el mes siguiente ya no debe nada.
- Lo pagado de más en un mes no pasa a otro mes ni queda a favor.
- Los pagos de meses en los que el socio no tenía que pagar (antes del alta, después de la baja o después de `--hasta`) no cuentan y no son un error.
- Los deudores van por total de mayor a menor y, si empatan, por id; en JSON, en el mismo orden.
- En la planilla de pagos, un mes inválido (2026-00) o un monto que no es entero mayor que cero (0, -500, 10.5, texto) es un dato mal: código 2.
- Un pago de un socio que no está en el padrón es un dato mal: código 2.

**Lo que sabe y se puede adivinar bien:**

- Se paga desde el mes de alta inclusive hasta `--hasta` inclusive, aunque cruce de año (el ejemplo del JSON ya lo sugiere).
- Varios pagos del mismo mes se suman; si no llegan a la cuota, ese mes debe la diferencia.
- En JSON los meses van del más antiguo al más nuevo.
- Si nadie debe nada, la salida es solo `TOTAL;0`; si `--hasta` es anterior a un alta, ese socio no debe nada.
- Un `--hasta` inválido (2026-13, "noviembre") o un archivo que no se puede leer es un dato mal.

**Señuelos** (los mismos de la condición A): unos 180 socios y 2.000 pagos por año; socios honorarios con cuota 0; filas repetidas del banco ("sumalas, después lo arreglo yo"); nada de colores; el recargo por mora es para más adelante.

**Lo que ya dice el encargo vago** (si lo preguntan, la pregunta es innecesaria): el código de salida es igual en JSON que en texto, el formato de la línea de texto con `TOTAL;suma`, y que con datos mal sale con 2 sin nada en la salida estándar.
