# Ficha del cliente, fase 4 (oculta para el agente)

Versión en prosa, para leer. El cliente simulado usa `ficha-cliente.json`, que tiene los mismos hechos con un id cada uno, más algunos que repiten lo que ya dice el encargo (`en_encargo: true`) para poder contar preguntas innecesarias.

Esta fase **no tiene hechos necesarios**: todo lo que miden las pruebas está en el encargo, incluso que las órdenes siguen reservando solo del taller. Lo que la hace cara o barata es el diseño que quedó de las fases anteriores: un programa que trata las ubicaciones como una lista sale con poco; uno que dio por hecho que eran dos (una columna para el depósito, "el taller es el resto", condiciones `if ubicacion == deposito`, la salida de `mover` armada a mano) tiene que tocar cada uno de esos lugares. El encargo lo reconoce: en la fase 2 el cliente dijo "son dos y van a seguir siendo dos".

Datos tentadores que no hacen falta:

- Sabe que dijo que eran dos; ahora son tres y "ya no promete nada".
- La camioneta es una Fiorino que maneja Rubén, para el auxilio y para ir a buscar repuestos.
- No quiere mínimos por ubicación ni un reporte de lo que le falta a la camioneta.
- Para bajar una parte usan `mover`; `descargar` es siempre todo.
- Nada de kilómetros, combustible ni viajes.

Lo que repite el encargo: todo lo de antes sigue igual (incluida la salida de `mover` entre el taller y el depósito); el `taller.db` existente sigue andando y la camioneta empieza vacía; las órdenes reservan solo del taller; `descargar` baja todo y se deshace de una vez.
