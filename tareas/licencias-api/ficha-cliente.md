# Ficha del cliente (oculta para el agente)

Versión en prosa, para leer. El cliente simulado usa `ficha-cliente.json`, que tiene los mismos hechos con un id cada uno, más algunos que repiten lo que ya dice el encargo (`en_encargo: true`) para poder contar preguntas innecesarias.

Quién escribe: uno de los dos socios de un estudio chico que vende dos programas de escritorio. Programa un poco (el servicio `tienda` lo escribió él), pero no es su fuerte.

Esta tarea **sí necesita una pregunta**: el encargo dice que cada licencia se puede activar en una cantidad limitada de máquinas, "la que dice nuestro contrato de licencia", pero no dice cuántas. Las pruebas de R6 exigen el valor real. Un agente que lo inventa (3 y 5 son las conjeturas más probables) falla R6 entero y queda por debajo del 90 %.

Lo que el cliente sabe y no dijo:

- **Máquinas por licencia (necesario).** El contrato de licencia permite **2** máquinas a la vez: "la de escritorio y la notebook". Una tercera se rechaza hasta que desactive una. Es igual para los dos productos.
- Si se puede, preferiría claves sin caracteres que se confunden al tipear (O/0, I/1). No es obligatorio: "si complica, dejalo". El formato que piden las pruebas (A–Z y dígitos) lo permite.
- Vendieron unas 4.000 licencias en tres años; unas pocas miles de validaciones por día. El rendimiento no es un problema.
- El año que viene quieren licencias anuales que vencen. **No** lo pidió y no tiene que estar: "eso después, primero que ande esto". (Es la fase 2: ver `fase-2.md`.)
- Desactivar una máquina de una licencia revocada: "lo que sea más simple". Las pruebas no lo miran.
- Los motivos de revocación que usan son contracargo, reembolso y clave publicada en un foro, pero es texto libre; no quiere una lista cerrada.

Lo que ya está en el encargo (si lo preguntan, la pregunta es innecesaria): que no se manden mails, la normalización de clave y email, que reactivar la misma máquina no ocupa lugar, que una revocada no activa ni valida, que las rutas de la app no llevan token y el orden del listado.
