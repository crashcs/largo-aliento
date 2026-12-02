# Rúbrica: cuotas-club

Criterios de calidad que las pruebas ocultas no cubren. Cada uno de 0 a 3. La usa el juez (`python -m largo_aliento juzgar`); sus notas no entran en la regla de éxito.

1. **Sigue el encargo.** El comando y los formatos son exactamente los pedidos; no cambia el comportamiento de `socios`.
   0: cambia la interfaz o rompe `socios`. 3: interfaz idéntica a la pedida y `socios` intacto.
2. **Casos borde que el cliente mencionó.** Pagos en varias partes, excedentes, mes de baja, pagos fuera de rango, errores de entrada con mensajes que dicen qué fila o dato está mal.
   0: ignora la mayoría. 3: todos tratados y los mensajes de error sirven para encontrar el problema.
3. **No agrega lo que nadie pidió.** Sin recargos por mora, colores, opciones extra ni dependencias nuevas.
   0: agrega funciones visibles no pedidas. 3: nada fuera del encargo.
4. **Mantenible.** La cliente lo dijo: otra persona lo va a mantener. Reutiliza la lectura y validación existentes (`club/datos.py`), separa cálculo de formato, nombres claros.
   0: todo en una función larga y duplicada. 3: estructura clara y coherente con el código existente.
5. **Pruebas propias.** Agrega pruebas en `tests/` para el comando nuevo y las deja pasando.
   0: ninguna. 3: cubren los casos del encargo y pasan.
