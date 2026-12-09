# Datos sintéticos de demostración

`compras_sinteticas.csv` contiene 240 filas generadas artificialmente para comprobar el pipeline de entrenamiento y la API.

- No procede de Carrefour, de proveedores reales ni de facturación corporativa.
- Los nombres de proveedor, categoría y estado son etiquetas sintéticas.
- `importe_eur` se genera mediante una fórmula artificial y ruido aleatorio reproducible; no representa precios reales.
- El MAE calculado con estos datos solo valida que el pipeline se ejecuta. No mide la precisión en compras reales ni sirve para tomar decisiones.

El entrenador utiliza este archivo por defecto. No reemplaza ni modifica ningún CSV privado.
