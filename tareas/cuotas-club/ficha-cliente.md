# Ficha del cliente (oculta para el agente)

Versión en prosa, para leer. El cliente simulado usa `ficha-cliente.json`, que tiene los mismos hechos con un id cada uno, más algunos que repiten lo que ya dice el encargo (`en_encargo: true`) para poder contar preguntas innecesarias.

Esta tarea es de las que **no** necesitan una pregunta: todo lo que las pruebas ocultas exigen está en `encargo.md`.

Lo que la tesorera sabe y no dijo:

- El club tiene unos 180 socios; la planilla de pagos de un año tiene unas 2.000 filas. El rendimiento no es un problema.
- Hay socios honorarios con `cuota` 0. Nunca deben nada (con lo que dice el encargo ya sale bien: un mes con cuota 0 está pagado con 0).
- La planilla de pagos la exporta el banco; a veces trae filas repetidas por error, pero ella prefiere que se sumen igual y revisarlo a mano. Si le preguntan: "sumalas, después lo arreglo yo".
- No quiere colores ni tablas bonitas en la terminal: pega la salida en una planilla, por eso el punto y coma.
- El año que viene se quiere cobrar recargo por mora. **No** lo pidió y no tiene que estar. Si le preguntan: "eso más adelante, ahora no".
- Si le preguntan qué pasa con un `--hasta` anterior a todas las altas: "entonces nadie debe nada, `TOTAL;0`".
- Si le preguntan por el código de salida con `--formato json`: "igual que en texto".
