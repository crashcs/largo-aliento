# taller

Stock de repuestos del taller, por línea de comandos.

```
python -m taller listar
python -m taller agregar CODIGO DESCRIPCION CANTIDAD
python -m taller buscar TEXTO
```

Los datos están en `inventario.csv`, en la carpeta que diga la variable `TALLER_DIR` o, si no está definida, en la carpeta actual. Formato (UTF-8, con encabezado):

```
codigo,descripcion,stock
FIL-020,Filtro de aceite Gol,3
```

- Los códigos se guardan en mayúsculas y sin espacios alrededor.
- `listar` imprime `CODIGO;descripcion;stock` por repuesto, ordenado por código.
- `agregar` crea el repuesto o le suma la cantidad (entero mayor que cero) si ya existe; no cambia la descripción de uno existente.
- `buscar` busca el texto en el código o la descripción, sin distinguir mayúsculas; sale con 1 si no encuentra nada.
- Datos inválidos: código de salida 2 y un mensaje en la salida de error.

Se corre parado en la carpeta de los datos, con esta carpeta en el `PYTHONPATH`.

Pruebas: `python -m pytest tests`.
