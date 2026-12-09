# Brief · Procurement Intelligence AI

## Usuarios

Compradores y responsables de categoría del Departamento de Compras.

## Objetivo

Predecir el coste esperado de contratación de un servicio, expresado en euros, a partir de la facturación histórica y de variables como categoría, tipo de servicio, cantidad y características de la contratación, cuando estén disponibles.

La estimación debe servir como referencia para evaluar nuevas cotizaciones, identificar desviaciones frente a costes históricos comparables y detectar oportunidades de negociación y optimización del gasto. El resultado esperado incluye una estimación, la desviación porcentual de la oferta frente a esa referencia y datos históricos que permitan justificar el análisis.

## Datos disponibles

- **Tabla:** `public.compras` en Supabase.
- **Volumen revisado:** 16.830 filas y 28 columnas.
- **Periodo observado:** del 02/01/2025 al 31/01/2025. Aunque el conjunto se describió como datos de 2025, la tabla consultada solo contiene enero.
- **Columnas relevantes:** `uuid`, `Fecha_contable`, `Anio`, `Mes`, `Tipo_pedido`, `Importe`, `Cod_categoria`, `Descripcion_categoria`, `Cod_material`, `Cod_centro`, `Centro` y `Proveedor`.
- **Fuente original y licencia:** pendientes de documentar.

## Alcance inicial de la app

- Mostrar hasta 50 compras por consulta.
- Filtros propuestos: categoría, tipo de pedido y centro.
- Registro, inicio y cierre de sesión con email y contraseña.
- Favoritos privados para cada usuario autenticado.
- Pie con la fuente y la licencia, una vez confirmadas.

La app no debe mostrar predicciones todavía. El periodo disponible cubre solo un mes, no hay una columna explícita de cantidad ni de moneda, y no está definido cómo se identifican y comparan las cotizaciones nuevas. Mostrar estimaciones ahora podría inducir a error.

## Calidad y limitaciones observadas

- `uuid` está completo y es único.
- `Cod_material` falta en 5.240 filas (31,1 %).
- `Importe` contiene 3.006 valores negativos y uno igual a cero; hay que confirmar si son abonos, anulaciones u otros ajustes antes de modelar.
- Se observaron 49 filas por encima del número de combinaciones únicas de pedido y posición; revisar si son duplicados o movimientos legítimos.
- No se identificó una columna de moneda. No se debe presentar `Importe` como euros hasta confirmar su unidad.

## Evaluación pendiente

Definir la unidad de predicción, el tratamiento de abonos y duplicados, los datos necesarios para comparar ofertas y la métrica con la que se validará el modelo. No se han definido resultados ni umbrales de éxito.
