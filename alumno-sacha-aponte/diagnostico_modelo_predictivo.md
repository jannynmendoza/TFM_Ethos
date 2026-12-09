# Diagnóstico técnico del modelo predictivo de Procurement Intelligence AI

**Fecha del diagnóstico:** 03/12/2026  
**Alcance:** análisis de los CSV públicos de contratos menores del Ayuntamiento de Madrid y de la evaluación temporal ya ejecutada. No se volvió a entrenar, no se generaron predicciones nuevas y no se modificaron Supabase, Render, Vercel ni MCP.

## Resumen ejecutivo

Se descargaron los CSV oficiales de 2023–2026: 19.936 filas y 19.936 identificadores de registro únicos. De ellas, 11.895 son contratos de servicios con fecha y descripción disponibles e importe positivo. Se mantuvieron separados servicios, suministros y obras.

El problema de precisión no se explica principalmente por valores nulos en los campos básicos: las variables principales están completas. La evidencia apunta a una combinación de heterogeneidad de los servicios y falta de variables estructuradas que expresen su alcance —horas, cantidades, sesiones o unidades—. El campo `PLAZO` está presente, pero carece de unidad inequívoca en estos archivos.

En el test temporal independiente de 2026, el baseline de medianas por descripción comparable tuvo MAE de **4.130,55 €** y WAPE de **54,38 %**. Ridge redujo el MAE en solo **38,66 € (0,94 %)**; el intervalo bootstrap pareado de la mejora incluye cero. Random Forest fue peor que el baseline. El baseline tuvo cobertura empírica del 90,55 % para el rango marginal nominal del 90 %, pero una anchura media de **16.403,50 €**.

**Conclusión:** el dataset es apto para análisis histórico y un baseline orientativo, pero no aporta evidencia suficiente para publicar una predicción de coste operativa. No hay ejemplos de predicciones fila a fila guardados en el artefacto de evaluación; no se inventan ni se reconstruyen volviendo a ejecutar modelos.

## 1. Dataset y fuentes

Fuente oficial: [Contratos menores del Ayuntamiento de Madrid](https://datos.madrid.es/dataset/300253-0-contratos-actividad-menores). Los cuatro recursos se descargaron automáticamente por HTTPS el 03/12/2026 y respondieron HTTP 200. La extracción usó codificación CP1252 en los cuatro archivos.

| Año del recurso | CSV utilizado | Filas | Servicios válidos en el snapshot | SHA-256 |
|---|---|---:|---:|---|
| 2023 | `300253-4-contratos-actividad-menores-csv` | 5.755 | 3.317 | `20cd4b23c00a55d6f77e3a00d222e46484b7bca86c1ed27f552ec4a500f26509` |
| 2024 | `300253-2-contratos-actividad-menores-csv` | 5.575 | 3.276 | `bead0d9a4ac21eae6fdb9c2200ecdf6934391aca5eebf39ec09f4729281be473` |
| 2025 | `300253-27-contratos-actividad-menores-csv` | 4.830 | 3.001 | `80c838695081f2f2df8922f5a5105cc6993a9b321dc2bfdd670a48201797bab5` |
| 2026 | `300253-26-contratos-actividad-menores-csv` | 3.776 | 2.301 | `cc8a4c8f228f2cdfa4c3276c063aa1fa63ae88cce9d7b301c2e7eb9d4334b765` |
| **Total** | | **19.936** | **11.895** | |

Los conteos de «servicios válidos en el snapshot» aplican tipo Servicios, identificador, descripción y fecha válida e importe estrictamente positivo. El nombre del archivo no determina el año de adjudicación: las fechas observadas van del 14/01/2021 al 29/10/2026. La distribución por año de adjudicación para el conjunto usado por los modelos es: 2021: 4; 2022: 214; 2023: 3.313; 2024: 3.278; 2025: 2.927; 2026: 2.159. El año 2026 está incompleto.

Las páginas oficiales consultadas describen el conjunto y enlazan CSV/XLSX, pero no ofrecen un diccionario separado de campos para estas distribuciones. La documentación del portal advierte que el importe se actualiza mensualmente por incidencias durante la ejecución. Por ello, el objetivo observable es el importe publicado en la fecha de extracción, IVA incluido, y puede no coincidir con el importe original adjudicado.

### Columnas originales, tipos inferidos y cambios entre años

2023 y 2024 tienen 17 columnas. 2025 y 2026 añaden `ORGANISMO_CONTRATANTE` y `ORGANISMO_PROMOTOR`. Los tipos de la tabla son inferidos del contenido; no se presentan como tipos oficiales publicados.

| Columna original | Tipo inferido | Nulos 2023 / 2024 / 2025 / 2026 | Significado y tratamiento |
|---|---|---:|---|
| `N. DE REGISTRO DE CONTRATO` | Texto | 0 / 0 / 0 / 0 % | Identificador de registro; clave de deduplicación, no predictor. |
| `N. DE EXPEDIENTE` | Texto | 0 / 0 / 0 / 0 % | Identificador textual; trazabilidad, no predictor. |
| `CENTRO - SECCION` | Texto | 0 / 0 / 0 / 0 % | Centro/sección municipal; predictor categórico candidato. |
| `ORGANO DE CONTRATACION` | Texto | 0 / 0 / 0 / 0 % | Órgano contratante; predictor categórico candidato. |
| `OBJETO DEL CONTRATO` | Texto | 0 / 0 / 0 / 0 % | Descripción del servicio; predictor textual candidato. |
| `TIPO DE CONTRATO` | Categoría textual | 0 / 0 / 0 / 0 % | Segmentación; se modelaron servicios por separado. |
| `N. DE INVITACIONES CURSADAS` | Entero | 0 / 0,054 / 1,159 / 1,324 % | No usado como predictor. |
| `INVITADOS A PRESENTAR OFERTA` | Texto/lista | 0 / 0,054 / 1,159 / 1,324 % | Contiene invitaciones/proveedores; no usado. |
| `IMPORTE LICITACION IVA INC.` | Decimal EUR | 0 / 0 / 0 / 0 % | Excluido del caso de uso previo a fijar presupuesto. |
| `N. LICITADORES PARTICIPANTES` | Entero | 0 / 0 / 0 / 0 % | Dato del procedimiento, potencialmente posterior al inicio; no usado. |
| `NIF ADJUDICATARIO` | Texto | 0 / 0 / 0 / 0 % | Dato del adjudicatario; no usado. |
| `RAZON SOCIAL ADJUDICATARIO` | Texto | 0 / 0 / 0 / 0 % | Dato del adjudicatario; no usado. |
| `PYME` | Categoría textual | 0 / 0 / 0 / 0 % | Atributo del adjudicatario; no usado. |
| `IMPORTE ADJUDICACION IVA INC.` | Decimal EUR | 0 / 0 / 0 / 0 % | Variable objetivo; nunca predictor. |
| `FECHA DE ADJUDICACION` | Fecha | 0 / 0 / 0 / 0 % | Partición temporal; no predictor. |
| `PLAZO` | Texto numérico | 0 / 0 / 0 / 0 % | Está informado, pero el archivo no identifica su unidad ni cuándo se fijó; no usado. |
| `FECHA DE INSCRIPCION` | Fecha | 0 / 0 / 0 / 0 % | Fecha administrativa; no usada como predictor. |
| `ORGANISMO_CONTRATANTE` | Texto | No existe / No existe / 0 / 0 % | Columna añadida desde 2025; no entra en el modelo común temporal. |
| `ORGANISMO_PROMOTOR` | Texto | No existe / No existe / 0 / 0 % | Columna añadida desde 2025; no entra en el modelo común temporal. |

No se encontró columna CPV, moneda explícita, fecha previa a la contratación, volumen, horas, unidades o número de servicios. El importe contiene símbolo de euro. Los identificadores de expediente se conservaron como texto; algunos aparecen con notación científica, lo que impide verificar su identidad exacta sin ambigüedad.

## 2. Calidad y exclusiones

| Comprobación | Resultado |
|---|---:|
| Filas descargadas | 19.936 |
| Identificadores de registro únicos | 19.936 |
| Duplicados retirados por identificador | 0 |
| Identificador ausente | 0 |
| Fecha de adjudicación ausente/no parseable | 0 |
| Descripción ausente | 0 |
| Importe adjudicado ausente o no numérico | 0 |
| Importes de adjudicación no positivos | 2 |
| Servicios aptos para el análisis del objetivo | 11.895 |

Se normalizaron importes europeos (puntos de millares, coma decimal y símbolo €) y fechas (`dd/mm/yyyy`, `dd/mm/yy` y formatos observados). Se detectó el encabezado real aunque 2023 tenga filas de preámbulo. La deduplicación se hizo por `N. DE REGISTRO DE CONTRATO`, no por expediente: un expediente puede tener más de un registro contractual y no es una clave segura para colapsar filas.

### Tipos de contrato e importes positivos

La dispersión se informa como mediana, rango intercuartílico (IQR), desviación típica y máximo. Importes en euros IVA incluido.

| Tipo del CSV | Registros | Importe positivo | Mediana | IQR | Desviación típica | Máximo |
|---|---:|---:|---:|---:|---:|---:|
| Servicios | 11.897 | 11.895 | 4.840,00 € | 10.502,25 € | 7.215,07 € | 231.251,57 € |
| Suministros | 7.653 | 7.653 | 3.085,50 € | 7.153,66 € | 5.716,00 € | 85.334,42 € |
| Obras | 371 | 371 | 33.492,65 € | 29.804,73 € | 16.209,46 € | 86.829,60 € |
| Otros | 9 | 9 | 1.650,00 € | 16.745,00 € | 7.822,14 € | 18.000,00 € |
| Concesión de Servicios | 2 | 2 | 11.979,00 € | 5.929,00 € | 5.929,00 € | 17.908,00 € |
| Administrativo Especial | 4 | 4 | 14.338,50 € | 8.860,22 € | 5.562,75 € | 18.137,90 € |

En servicios hay 17 valores fuera de los límites de 1,5 IQR, entre ellos un máximo de 231.251,57 €. Se conservaron todos: no existe evidencia en los archivos que permita clasificarlos como errores, y no se recortaron valores para favorecer métricas.

## 3. Objetivo, variables y transformaciones

**Objetivo:** `IMPORTE ADJUDICACION IVA INC.` parseado a decimal EUR. El portal advierte que el importe se actualiza durante la ejecución, una limitación de estabilidad del objetivo.

**Predictores de los modelos evaluados:**

- `OBJETO DEL CONTRATO`: texto normalizado a minúsculas y sin diacríticos; TF‑IDF con hasta 10.000 términos, `min_df=2`, unigramas y bigramas.
- `ORGANO DE CONTRATACION`: OneHotEncoder con categorías desconocidas ignoradas.
- `CENTRO - SECCION`: OneHotEncoder con categorías desconocidas ignoradas.
- El conjunto se filtró a `TIPO DE CONTRATO = Servicios`; como queda constante, el tipo no entra como predictor.

**Variables excluidas:** importe de licitación, adjudicatario/NIF, número de licitadores, invitaciones/proveedores, identificadores administrativos, fecha de adjudicación como variable predictora, fecha de inscripción, PYME, y plazo por unidad/fecha de disponibilidad sin confirmar. Los organismos nuevos de 2025–2026 se excluyeron porque faltan en los años de entrenamiento inicial.

**Transformaciones de modelos:** Ridge y Random Forest se ajustaron sobre `log1p(objetivo)` y sus resultados se transformaron de vuelta con `expm1`. El Ridge usa TF‑IDF más OneHotEncoder. Random Forest recibe TF‑IDF reducido mediante TruncatedSVD a 32 componentes.

**Riesgos de fuga:** proveedor, NIF, licitadores, importe adjudicado e identificadores no entraron como features. La fecha solo determinó particiones. El baseline de comparables y los transformadores de texto se ajustaron con el conjunto histórico correspondiente, no con los valores objetivo del test. La separación por ID de registro es única. Sin embargo, un valor textual de expediente en notación científica aparece tanto en entrenamiento como en validación; afecta a 23 filas de entrenamiento y 332 de validación. Al ser una representación potencialmente redondeada, no se puede afirmar que identifique un mismo expediente, pero tampoco se puede descartar fuga a nivel de expediente de forma concluyente. No hay solapamiento entre expedientes textuales fiables según el análisis disponible.

## 4. Segmentación de servicios

Las familias siguientes se construyeron por expresiones regulares sobre la descripción, no por una clasificación oficial o CPV. Pueden solaparse y no deben sumarse. La proporción de nulos de descripción, órgano, centro, fecha e importe es 0 % en los registros válidos de cada grupo. `PLAZO` no está vacío en los registros analizados, pero no se conoce su unidad.

| Familia textual exploratoria | Registros válidos | Años de adjudicación y conteos | Mediana | IQR | Desv. típica | MAE baseline / Ridge en test 2026 |
|---|---:|---|---:|---:|---:|---:|
| Publicidad, comunicación y campañas | 407 | 2022: 10; 2023: 89; 2024: 91; 2025: 121; 2026: 96 | 10.890,00 € | 13.694,17 € | 18.576,11 € | 6.534,28 € / 7.248,14 € |
| Cultural y artístico | 4.090 | 2022: 107; 2023: 1.073; 2024: 1.118; 2025: 1.010; 2026: 782 | 4.000,00 € | 6.997,92 € | 5.379,27 € | 3.191,69 € / 3.158,34 € |
| Mantenimiento | 1.419 | 2022: 21; 2023: 415; 2024: 341; 2025: 343; 2026: 299 | 4.477,00 € | 10.737,03 € | 6.234,08 € | 4.494,66 € / 4.481,73 € |

Los errores de familia son cortes diagnósticos del modelo general en test, **no** resultados de modelos entrenados por separado. Cultura/artístico es el candidato inicial más prometedor por volumen (4.090 registros; 782 en el test) y menor dispersión de estos grupos, pero sigue mezclando actividades diversas y no se demuestra una categoría homogénea. Publicidad tiene solo 407 observaciones y dispersión elevada; además, Ridge rinde peor que el baseline en su subconjunto de 2026.

## 5. Entrenamiento y validación ya ejecutados

No se repitió entrenamiento para este informe. Se documenta la evaluación reproducible anterior:

| Etapa | Período por fecha de adjudicación | n servicios | Uso |
|---|---|---:|---|
| Entrenamiento de selección | 2021–2023 | 3.531 | Ajustar comparables y modelos candidatos |
| Validación | 2024 | 3.278 | Selección de `alpha` de Ridge |
| Ajuste final | 2021–2024 | 6.809 | Reajuste previo a calibración y test |
| Calibración de incertidumbre | 2025 | 2.927 | Calibrar errores absolutos del intervalo |
| Prueba independiente | 2026 parcial | 2.159 | Métricas finales; no seleccionar hiperparámetros |

**Baseline de comparables:** TF‑IDF y distancia coseno sobre descripción; mediana de hasta 10 vecinos históricos, similitud mínima 0,1 y mínimo 3 comparables. Si no alcanza el umbral usa mediana global histórica de servicios. Cobertura: 3.275/3.278 en validación, 2.927/2.927 en calibración y 2.159/2.159 en test; el test no usó fallback.

**Ridge:** `alpha` candidato 0,1; 1; 10; 100, elegido por validación temporal 2024; `alpha=1`.  
**Random Forest:** 120 árboles, `min_samples_leaf=5`, `random_state=42`, con SVD de 32 componentes.  
**Baseline adicional:** mediana global de servicios.

La metodología de fecha es temporal y evita que un mismo ID de registro se divida entre train y test. La limitación pendiente es la identidad de expediente expresada en notación científica. 2026 es una prueba cronológica independiente, aunque cubre solo hasta el 29/10/2026.

## 6. Métricas agregadas y por segmentos

### Métricas globales

| Método | Validación 2024 MAE | RMSE | WAPE | Test independiente 2026 MAE | RMSE | WAPE |
|---|---:|---:|---:|---:|---:|---:|
| Mediana global de servicios | 5.308,94 € | 7.559,59 € | 71,14 % | 5.107,04 € | 8.767,63 € | 67,24 % |
| Baseline de descripciones comparables | 4.191,00 € | 6.363,21 € | 56,16 % | 4.130,55 € | 7.522,54 € | 54,38 % |
| Ridge | **4.118,37 €** | **6.278,20 €** | **55,18 %** | **4.091,89 €** | **7.194,16 €** | **53,87 %** |
| Random Forest + SVD | 4.608,67 € | 6.661,26 € | 61,75 % | 4.549,79 € | 8.152,35 € | 59,90 % |

Ridge es el mejor por MAE agregado, pero reduce el error del baseline comparable en 2026 solo 38,66 € (0,94 %). La comparación bootstrap pareada de la reducción de MAE tiene intervalo del 95 % **−109,33 € a 178,34 €**, que incluye cero. El sesgo medio de Ridge es −1.678,01 €, frente a −705,83 € para el baseline comparable. No hay evidencia suficiente de mejora práctica para elegir ML.

### Por familia, test 2026

| Familia | n | Baseline comparable MAE | Ridge MAE | Baseline RMSE | Ridge RMSE | Lectura |
|---|---:|---:|---:|---:|---:|---|
| Publicidad/comunicación/campañas | 96 | 6.534,28 € | 7.248,14 € | 20.586,83 € | 19.201,68 € | Ridge empeora MAE; resultados muy dispersos. |
| Cultural/artístico | 782 | 3.191,69 € | 3.158,34 € | 4.678,11 € | 4.656,53 € | Diferencia pequeña; familia no validada como homogénea. |
| Mantenimiento | 299 | 4.494,66 € | 4.481,73 € | 6.266,31 € | 6.118,10 € | Diferencia pequeña y errores elevados. |
| Otras/no clasificadas | 1.097 | 4.515,16 € | 4.475,33 € | 7.228,08 € | 6.967,48 € | Grupo residual heterogéneo. |

### Por rango del importe real, test 2026

Los intervalos se asignan con el importe objetivo real solo para el análisis posterior. No son una feature disponible al predecir.

| Importe real | n | Baseline comparable MAE | Ridge MAE | Baseline comparable WAPE | Ridge WAPE |
|---|---:|---:|---:|---:|---:|
| Menos de 1.000 € | 173 | 3.828,66 € | 2.314,31 € | 616,80 % | 372,84 % |
| 1.000–5.000 € | 876 | 2.816,74 € | 2.108,42 € | 100,72 % | 75,39 % |
| 5.000–15.000 € | 720 | 3.913,61 € | 4.039,89 € | 41,92 % | 43,27 % |
| Más de 15.000 € | 390 | 7.615,96 € | 9.431,59 € | 41,72 % | 51,66 % |

La mejora no se mantiene en los rangos altos: el baseline gana en 5.000–15.000 € y >15.000 €. Los WAPE por rango de importes pequeños son superiores al 100 % porque el denominador de gasto del grupo es pequeño frente a los errores absolutos.

## 7. Incertidumbre

Se usó un intervalo marginal de conformidad simple: ajustar en train hasta 2024, calcular en 2025 el cuantil superior de errores absolutos para cobertura nominal del 90 %, y aplicarlo simétricamente a predicciones 2026, truncando límite inferior en cero. Para el baseline comparable:

| Calibración | Test | n calibración | Semiamplitud | Cobertura empírica | Anchura media |
|---|---|---:|---:|---:|---:|
| 2025 | 2026 parcial | 2.927 | 10.453,50 € | 90,55 % | 16.403,50 € |

La cobertura observada es cercana al objetivo marginal del 90 %, pero no constituye intervalo individual condicionado al tipo de servicio. Su amplitud media y el WAPE limitan su utilidad para aprobar presupuestos o comparar automáticamente ofertas.

## 8. Ejemplos individuales de predicción

**No disponibles en los artefactos conservados.** `evaluacion_madrid_03-12-2026.json` contiene métricas agregadas por período, categoría y rango, pero no predicciones por registro ni errores fila a fila. No se encontró un archivo de predicciones individual en el repositorio. Generar los diez pares `importe real / estimado / error absoluto` requeriría volver a ejecutar el baseline o ajustar/aplicar modelos, lo que se excluyó expresamente de este encargo. Por tanto, no se incluyen diez ejemplos ficticios o reconstruidos.

## 9. Estado de arquitectura y despliegues

Comprobaciones públicas realizadas el 03/12/2026 alrededor de las 21:11 (hora local). Las solicitudes a Render agotaron el tiempo de espera del cliente; no se interpretan como una respuesta HTTP concreta.

| Componente | URL/estado observado | Conclusión |
|---|---|---|
| Dataset Madrid | [Catálogo](https://datos.madrid.es/dataset/300253-0-contratos-actividad-menores) | Los CSV se descargaron localmente. |
| Supabase | Proyecto configurado en la documentación: `https://ikedmkwmkqwkgsnthvre.supabase.co` | No se creó `contratos_madrid`, no se aplicó SQL ni se sincronizaron filas. No se comprobó una consulta autenticada. RLS anónima está documentada como bloqueada para las tablas existentes. |
| Render | [API](https://sacha-aponte-modelo.onrender.com); código local anterior carga `modelo.joblib` y `metricas.json` | Sigue siendo el modelo anterior, no el predictor Madrid. En el código `/predict` espera `cantidad`, `proveedor`, `categoria` y `estado`. En la revisión actual `/health`, `/info` y `/mcp` agotaron el tiempo de espera; no se verificó la operación actual. |
| Vercel | [Aplicación](https://web-omega-six-v7c2vgocas.vercel.app) | GET respondió HTTP 200. No se publicó ni conectó el formulario Madrid; el cuaderno documenta la web como conceptual, sin integración confirmada con los datos nuevos. |
| MCP | [Endpoint MCP](https://sacha-aponte-modelo.onrender.com/mcp) | No se verificó ninguna llamada autenticada. El GET actual agotó el tiempo de espera; una comprobación anterior registró HTTP 401 anónimo, lo cual no prueba la operación autenticada. |

No se realizaron cambios de base de datos, servicios o despliegues en este diagnóstico.

## 10. Conclusiones y alternativas

### Causas respaldadas por la evidencia

1. **Faltan medidas de alcance:** no hay columnas de horas, cantidades, unidades, número de sesiones o periodicidad. El campo `PLAZO` no proporciona unidad clara. Sin volumen de trabajo, dos descripciones parecidas pueden implicar costes muy distintos.
2. **Heterogeneidad:** Servicios tiene IQR de 10.502,25 €, desviación típica de 7.215,07 € y máximos muy superiores a la mediana. Las reglas textuales no equivalen a categorías técnicas validadas.
3. **Calidad estructural razonable, pero objetivo imperfecto:** nulos escasos en campos principales y ningún duplicado por registro; no obstante, el importe publicado puede modificarse durante la ejecución y no se garantiza que sea el importe original adjudicado.
4. **Validación temporal razonable, con reserva de expediente:** train/validación/calibración/test respetan el tiempo. La notación científica de expedientes impide demostrar independencia absoluta por expediente entre train y validación.
5. **Ventaja de Ridge insuficiente:** mejora de MAE inferior al 1 % en test y diferencia bootstrap compatible con cero; Random Forest queda por detrás del baseline. No se justifica sustituir el baseline por un algoritmo más complejo.

### Recomendación

No publicar estimaciones operativas basadas en estos resultados. Mantener el baseline comparable únicamente como referencia descriptiva. Si se autoriza trabajo posterior, la categoría con mejor potencial para un estudio específico es **cultural/artístico**, por su tamaño (4.090; 782 en el test) y menor dispersión relativa entre las familias exploradas. Sigue siendo demasiado amplia para afirmar homogeneidad y sus MAE aquí proceden del modelo general, no de un modelo específico de esa familia.

La siguiente estrategia recomendada es crear primero una cohorte de familia validada y enriquecerla con atributos de alcance conocidos antes de adjudicar (por ejemplo, unidades, horas, jornadas o número de sesiones, solo si una fuente fiable realmente los contiene). El objetivo debería seguir siendo importe total por contrato hasta contar con unidades consistentes; no hay base actual para precio unitario ni coste mensual. Después se podrá comparar un Ridge temporal contra la mediana de comparables, manteniendo un test futuro intacto y agrupando por un identificador de expediente fiable. No se recomienda sustituir Madrid por otra fuente sin comprobar antes cobertura y campos de alcance.

## Artefactos reproducibles

- Perfil y métricas detalladas: [`apps/Sacha-Aponte/modelo/evaluacion_madrid_03-12-2026.json`](./apps/Sacha-Aponte/modelo/evaluacion_madrid_03-12-2026.json).
- Descarga, parseo y normalización: [`apps/Sacha-Aponte/modelo/madrid_contracts.py`](./apps/Sacha-Aponte/modelo/madrid_contracts.py).
- Evaluador usado en la ejecución anterior: [`apps/Sacha-Aponte/modelo/madrid_evaluation.py`](./apps/Sacha-Aponte/modelo/madrid_evaluation.py).
- Resumen del cuaderno: [`datos.md`](./datos.md).

## Anexo: implementación experimental local

Este anexo registra el trabajo posterior al diagnóstico. No se volvió a entrenar el modelo ni se modificó ningún servicio remoto.

| Componente | Evidencia local | Estado remoto |
|---|---|---|
| Artefacto | `modelo_madrid_baseline_v1.joblib`; 6.809 contratos de servicios, período 2021–2024. TF-IDF de `OBJETO DEL CONTRATO`, similitud coseno, hasta 10 vecinos, similitud mínima 0,1 y mínimo 3. | No publicado en Render. El artefacto previo permanece conservado. |
| API | `/health` y `/info` respondieron HTTP 200 localmente. `/predict` conserva el contrato anterior y acepta también descripción y oferta; si no encuentra tres comparables, no devuelve importe. | No probado ni desplegado en Render durante esta implementación. |
| Web | En navegador local, una descripción histórica de reparación de bomba de piscina devolvió **706,86 €**, diez referencias, métricas históricas y, al introducir 10.000 €, una desviación de **9.293,14 €**. La solicitud cruzó desde la página local al API local con CORS. | El código no se desplegó. La URL pública de Vercel sigue sirviendo la versión previa. |
| MCP | GET anónimo a `/mcp`: HTTP 401. Con un token efímero solo en el proceso de pruebas, `tools/list` expuso `predecir_coste_madrid` y `tools/call` devolvió una estimación con contratos históricos. | No se verificó ni actualizó el servicio MCP remoto. |
| Supabase | `sync_contratos_madrid.py --dry-run` validó hashes de los cuatro CSV, 19.936 filas sin identificadores duplicados y 11.895 servicios elegibles. El script prepara upsert por identificador. | No se ejecutó SQL ni se importaron filas: faltan `SUPABASE_URL` y `SUPABASE_SERVICE_ROLE_KEY`. |

Las métricas siguen siendo las del test temporal independiente 2026 parcial ya descrito: MAE 4.130,55 €, RMSE 7.522,54 € y WAPE 54,38 %. El rango marginal calibrado tiene radio 10.453,50 € y no representa incertidumbre individual. La respuesta del navegador también mostró vecinos con similitud textual que no son equivalentes técnicamente (por ejemplo, reparación de un altavoz o acristalamiento); TF-IDF no certifica comparabilidad semántica. Por ello, el importe es una referencia experimental que requiere revisar las referencias, no una recomendación de adjudicación.

Se añadieron seis pruebas de API/MCP y pasaron, junto con las ocho pruebas existentes de contratos y evaluación: **14 pruebas correctas**. El smoke test legacy `test_api.py` también pasó. La prueba web fue manual en navegador local; no demuestra el recorrido público Vercel–Render ni acceso a Supabase.

Archivos nuevos o actualizados para esta implementación: `apps/Sacha-Aponte/modelo/madrid_baseline.py`, `apps/Sacha-Aponte/modelo/train_madrid_baseline.py`, `apps/Sacha-Aponte/modelo/modelo_madrid_baseline_v1.joblib`, `apps/Sacha-Aponte/modelo/contratos_madrid_schema.sql`, `apps/Sacha-Aponte/modelo/sync_contratos_madrid.py`, `apps/Sacha-Aponte/modelo/test_madrid_api.py`, `apps/Sacha-Aponte/modelo/main.py` y `apps/Sacha-Aponte/web/index.html`. No se hizo commit ni push. La siguiente fase requiere configurar secretos en los servicios, aplicar la migración aditiva, ejecutar prueba limitada y carga completa de Supabase, e identificar el repositorio de despliegue Vercel antes de publicar y repetir la prueba de extremo a extremo pública.
