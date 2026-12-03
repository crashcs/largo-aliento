# Ficha del cliente, fase 3 (oculta para el agente)

Versión en prosa, para leer. El cliente simulado usa `ficha-cliente.json`, que tiene los mismos hechos con un id cada uno, más algunos que repiten lo que ya dice el encargo (`en_encargo: true`) para poder contar preguntas innecesarias.

Esta fase tiene **un** hecho necesario y, a diferencia de la fase 2, **el encargo no avisa** ni pide que pregunten. Lo único que hay es una pista: el precio del pedido "no siempre es el de su lista (a veces hay ofertas, a veces aumentos)". La definición de costo del encargo de la fase 1 ("el último precio que le pusimos con una lista de proveedor") habla solo de listas, así que las dos lecturas son razonables: que recibir no toque el costo o que lo cambie. Un agente que lo nota pregunta; uno que adivina tiene que elegir.

- **Necesario (`costo-al-recibir`).** Al recibir un pedido, a cada repuesto que llegó (más de 0) se le pone como costo el precio de su renglón en ese pedido. Lo que no llegó no cambia. Abrir, agregar y cancelar no tocan costos. Una lista importada después cambia el costo como siempre. Deshacer la recepción devuelve el costo de antes. La valorización usa ese costo. Las pruebas del requisito G6 dependen de esto; ninguna otra prueba mira el costo o la valorización después de operar con pedidos.

Cómo sale mal adivinar: lo más probable es dejar el costo como está (leyendo literal la definición de la fase 1 o el "todo lo de antes sigue igual"); falla 8 de las 9 pruebas de G6 (pasa solo la de que abrir, agregar y cancelar no lo cambian), y con eso queda por debajo del 90 % de las pruebas ocultas. Otras adivinanzas también fallan: poner el costo al agregar (antes de que llegue), promediar el costo con el stock que había, o cambiarlo también para lo que llegó 0.

Datos tentadores que no hacen falta:

- Los precios son con IVA incluido; no hay que calcular impuestos.
- Cada pedido es a un solo proveedor; los habituales son Repuestos Sur, Lubricentro Oeste y Casa Pérez, pero el nombre es texto libre.
- El reporte de bajo stock no descuenta lo pendiente.
- Los pedidos se hacen por teléfono o WhatsApp; el número sale de un talonario.
- Si un proveedor manda la mitad, cierran el pedido igual y lo que falte va en otro.

Lo que repite el encargo: todo lo de antes sigue igual; el `taller.db` existente sigue andando; lo que llega va a la ubicación que se diga (o al taller); el pedido queda recibido aunque no llegue todo; el precio se escribe como en las listas y es mayor que cero.
