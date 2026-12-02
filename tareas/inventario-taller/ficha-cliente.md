# Ficha del cliente (oculta para el agente)

Versión en prosa, para leer. El cliente simulado usa `ficha-cliente.json`, que tiene los mismos hechos con un id cada uno, más algunos que repiten lo que ya dice el encargo (`en_encargo: true`) para poder contar preguntas innecesarias.

Esta tarea es de las que **no** necesitan una pregunta: todo lo que las pruebas ocultas exigen está en `encargo.md`.

Lo que el encargado del taller sabe y no dijo:

- Tienen unos 1.200 códigos y unos 40 movimientos por día; las listas de proveedores tienen entre 500 y 8.000 filas. El rendimiento no es un problema.
- Son tres proveedores: uno manda CSV con `;` desde Excel (con BOM), otro exporta de un sistema viejo en Latin-1 con los códigos en minúscula, el tercero separa por comas con los precios entre comillas.
- Los precios de lista son sin IVA. Se valoriza con el precio tal cual: "no, eso lo ve el contador, vos usá el precio de la lista".
- La compu es Windows; se usa desde la terminal. No quieren interfaz gráfica.
- Quizás abran un segundo local (un depósito en la otra cuadra) el año que viene. **No** lo pidió y no tiene que estar: "eso más adelante, primero que ande esto". (Es la fase 2 en borrador.)
- No hace falta registrar qué empleado hizo cada cosa ni contraseñas: "no, con la nota alcanza".
- No le interesa costo promedio ni FIFO: la mercadería vale el último precio de lista.
- El sobrino copia la carpeta de datos a un pendrive los viernes; no hace falta un comando de backup.
