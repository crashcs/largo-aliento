# Ficha del cliente, fase 2 (oculta para el agente)

Versión en prosa, para leer. El cliente simulado usa `ficha-cliente.json`, que tiene los mismos hechos con un id cada uno, más algunos que repiten lo que ya dice el encargo (`en_encargo: true`) para poder contar preguntas innecesarias.

Esta fase tiene **un** hecho necesario. El encargo lo anuncia sin decirlo: "Con las órdenes de trabajo hay un tema con el depósito [...] Antes de decidir cómo se reserva y se consume con dos ubicaciones, preguntame."

- **Necesario (`ordenes-solo-taller`).** Las órdenes de trabajo reservan y consumen solo del taller. Lo del depósito nunca cuenta para reservar y nunca está reservado; si en el taller no alcanza, `ot reservar` sale con 3 y primero hay que traerlo con `mover`. Al cerrar, el consumo sale del taller. Una salida, un ajuste o un mover desde el taller no pueden dejarlo por debajo de lo reservado. Las pruebas del requisito F6 dependen de esto; ninguna otra.

Datos tentadores que no hacen falta:

- El depósito está a media cuadra; ahí va lo que se compra por caja y lo que rota poco.
- No habrá una tercera ubicación: "son dos y van a seguir siendo dos".
- Mover no tiene costo ni cambia precios.
- El depósito se cuenta una vez por mes; para el programa es un `ajuste --ubicacion deposito`.

Lo que repite el encargo: todo lo de antes sigue igual; el `taller.db` existente sigue andando y todo lo que tiene está en el taller; `agregar` carga en el taller; el mínimo es uno por repuesto; solo se mueve lo disponible en el origen.
