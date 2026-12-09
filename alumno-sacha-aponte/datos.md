# Datos del proyecto

## Fuente evaluada: contratos menores del Ayuntamiento de Madrid

- **Catálogo oficial:** [Contratos menores](https://datos.madrid.es/dataset/300253-0-contratos-actividad-menores) · [Descargas](https://datos.madrid.es/dataset/300253-0-contratos-actividad-menores/downloads) · [Información](https://datos.madrid.es/dataset/300253-0-contratos-actividad-menores/information).
- **Extracción:** 03/12/2026. El script descarga por HTTPS y aborta si la respuesta no es HTTP 200, si cambia el host oficial o si el CSV no se puede analizar. Los cuatro recursos respondieron correctamente.
- **Documentación de estructura:** las páginas oficiales consultadas describen el conjunto y enlazan CSV/XLSX, pero no ofrecen un diccionario de campos independiente para estas cuatro distribuciones. El enlace del catálogo al portal de transparencia respondió HTTP 403 en esta comprobación y no se usó como fuente de esquema. El diccionario siguiente se infiere de los encabezados reales y de la descripción oficial; no se atribuyen al Ayuntamiento definiciones no publicadas.
- **Nota oficial sobre el objetivo:** el portal indica que el importe se actualiza mensualmente por incidencias durante la ejecución. El objetivo medido aquí es el importe publicado en la fecha de extracción, IVA incluido; no se puede asegurar que coincida con el importe original adjudicado.
- **Artefactos reproducibles:** [madrid_contracts.py](./apps/Sacha-Aponte/modelo/madrid_contracts.py), [madrid_evaluation.py](./apps/Sacha-Aponte/modelo/madrid_evaluation.py), [evaluacion_madrid_03-12-2026.json](./apps/Sacha-Aponte/modelo/evaluacion_madrid_03-12-2026.json).

### Descargas, cobertura y calidad

| Distribución | Filas CSV | Servicios válidos* | Última fecha de adjudicación en el fichero |
|---|---:|---:|---:|
| 2023 | 5.755 | 3.317 | 28/12/2023 |
| 2024 | 5.575 | 3.276 | 26/12/2024 |
| 2025 | 4.830 | 3.001 | 29/12/2025 |
| 2026 | 3.776 | 2.301 | 29/10/2026 |
| **Total** | **19.936** | **11.895** | **14/01/2021–29/10/2026** |

\* Servicios con identificador de registro, descripción, fecha válida e importe adjudicado positivo. Los ficheros son snapshots de registro, no una partición estricta por fecha de adjudicación: las observaciones válidas se distribuyen por fecha de adjudicación así: 2021: 4; 2022: 214; 2023: 3.313; 2024: 3.278; 2025: 2.927; 2026: 2.159. La cobertura de 2026 es parcial.

Los 19.936 registros tienen identificador de registro único: no se retiraron duplicados entre las cuatro descargas. No faltan identificadores, fechas, descripciones ni importes; hay **dos importes adjudicados iguales a cero**, excluidos del entrenamiento. Los 19.936 importes disponibles llevan símbolo de euro. La notación científica aparece en algunos números de expediente, por lo que estos se conservan como texto y no se usan como clave ni predictor. No se colapsaron filas por expediente.

Las categorías se mantienen separadas:

| Tipo publicado | Registros | Importe positivo: n | Mediana | P90 | P95 | Máximo |
|---|---:|---:|---:|---:|---:|---:|
| Servicios | 11.897 | 11.895 | 4.840,00 € | 17.545,00 € | 18.029,00 € | 231.251,57 € |
| Suministros | 7.653 | 7.653 | 3.085,50 € | 15.648,65 € | 17.642,13 € | 85.334,42 € |
| Obras | 371 | 371 | 33.492,65 € | 47.706,25 € | 48.139,03 € | 86.829,60 € |
| Otros, concesión de servicios y administrativo especial | 15 | 15 | — | — | — | — |

En servicios hay 17 valores extremos según la regla estadística IQR y el máximo es 231.251,57 €. Se conservaron: la fuente no aporta evidencia suficiente para declararlos erróneos y no se recortaron importes para mejorar las métricas.

### Columnas originales y diccionario de datos

El CSV de 2023 y el de 2024 tienen 17 columnas. Los de 2025 y 2026 añaden `ORGANISMO_CONTRATANTE` y `ORGANISMO_PROMOTOR` (19 columnas). Los porcentajes de nulos se calculan sobre cada CSV, en orden 2023/2024/2025/2026; `—` significa que la columna no existe en ese fichero. Los tipos son los inferidos tras analizar el contenido, no tipos formales publicados por el portal.

| Columna original | Nombre normalizado | Tipo inferido | Nulos % (23/24/25/26) | Uso propuesto |
|---|---|---|---|---|
| `N. DE REGISTRO DE CONTRATO` | `registration_id` | Texto | 0/0/0/0 | Clave única y deduplicación; no predictor. |
| `N. DE EXPEDIENTE` | `expediente_raw` | Texto | 0/0/0/0 | Trazabilidad; no predictor. |
| `CENTRO - SECCION` | `center_section` | Texto | 0/0/0/0 | Predictor categórico. |
| `ORGANO DE CONTRATACION` | `contracting_body` | Texto | 0/0/0/0 | Predictor categórico. |
| `OBJETO DEL CONTRATO` | `object_description` | Texto | 0/0/0/0 | Predictor textual. |
| `TIPO DE CONTRATO` | `contract_type` | Categoría | 0/0/0/0 | Filtro para mantener solo servicios; constante dentro del modelo. |
| `N. DE INVITACIONES CURSADAS` | `invitation_count` | Entero | 0/0,05/1,16/1,32 | No usado en el modelo. |
| `INVITADOS A PRESENTAR OFERTA` | `invited_suppliers_raw` | Texto/lista | 0/0,05/1,16/1,32 | Conservado para trazabilidad; excluido del modelo por incluir proveedores. |
| `IMPORTE LICITACION IVA INC.` | `tender_amount_gross_eur` | Decimal EUR | 0/0/0/0 | Excluido: se estima antes de fijar presupuesto. Posible modelo distinto si cambia el caso de uso. |
| `N. LICITADORES PARTICIPANTES` | `bidder_count` | Entero | 0/0/0/0 | Excluido: resultado de la licitación. |
| `NIF ADJUDICATARIO` | `supplier_tax_id` | Texto | 0/0/0/0 | Excluido: dato del adjudicatario. |
| `RAZON SOCIAL ADJUDICATARIO` | `supplier_name` | Texto | 0/0/0/0 | Excluido: dato posterior a la adjudicación. |
| `PYME` | `is_sme` | Categoría | 0/0/0/0 | Excluido: atributo del adjudicatario. |
| `IMPORTE ADJUDICACION IVA INC.` | `award_amount_gross_eur` | Decimal EUR | 0/0/0/0 | Objetivo, nunca predictor. |
| `FECHA DE ADJUDICACION` | `award_date` | Fecha | 0/0/0/0 | Partición temporal; no predictor. |
| `PLAZO` | `duration` | Texto | 0/0/0/0 | Excluido: no se confirmó que se conozca antes de adjudicar. |
| `FECHA DE INSCRIPCION` | `registration_date` | Fecha | 0/0/0/0 | Excluida: no es una fecha previa a la contratación. |
| `ORGANISMO_CONTRATANTE` | `contracting_organization` | Texto | —/—/0/0 | Excluido del modelo común porque no existe en 2023–2024. |
| `ORGANISMO_PROMOTOR` | `promoting_organization` | Texto | —/—/0/0 | Excluido del modelo común porque no existe en 2023–2024. |

No hay columna CPV ni fecha de referencia previa a la contratación. `PLAZO` no se empleó porque la documentación consultada no permite confirmar cuándo se conoce. `IMPORTE LICITACION IVA INC.` se excluyó expresamente. Los únicos predictores usados fueron descripción del objeto, órgano contratante y centro/sección; el tipo solo filtra `Servicios`.

### Grupos de servicio y evaluación temporal

Se describieron tres grupos exploratorios por palabras de la descripción: publicidad/comunicación/campañas (407 registros), cultural/artístico (4.090) y mantenimiento (1.419). Las reglas se solapan y **no** son una taxonomía oficial ni un filtro de entrenamiento. El modelo usa todos los 11.895 servicios válidos, no solo el grupo con mejor resultado.

Separación cronológica, por fecha de adjudicación:

- Selección de hiperparámetros: entrenamiento 2021–2023 (3.531) y validación 2024 (3.278).
- Ajuste final: 2021–2024 (6.809).
- Calibración del rango: 2025 (2.927).
- Prueba independiente final: 2026 (2.159).
- No se mezclaron aleatoriamente filas. No hubo expedientes textuales fiables repetidos entre períodos; un valor de expediente en notación científica no se consideró identificador fiable.

| Método | Validación 2024 MAE / RMSE / WAPE | Prueba independiente 2026 MAE / RMSE / WAPE |
|---|---:|---:|
| Mediana global de servicios | 5.308,94 € / 7.559,59 € / 71,14 % | 5.107,04 € / 8.767,63 € / 67,24 % |
| Baseline: mediana de hasta 10 descripciones similares (TF‑IDF; similitud mínima 0,1 y al menos 3 comparables) | 4.191,00 € / 6.363,21 € / 56,16 % | 4.130,55 € / 7.522,54 € / 54,38 % |
| Ridge con TF‑IDF + OneHotEncoder; `alpha=1` elegido en 2024 | 4.118,37 € / 6.278,20 € / 55,18 % | 4.091,89 € / 7.194,16 € / 53,87 % |
| Random Forest con TF‑IDF reducido a 32 componentes SVD | 4.608,67 € / 6.661,26 € / 61,75 % | 4.549,79 € / 8.152,35 € / 59,90 % |

La mediana por descripción comparable es la recomendación estadística para un prototipo **solo orientativo**. En la prueba de 2026, las 2.159 solicitudes encontraron al menos tres comparables textuales válidos; no se recurrió a la mediana global de fallback. Aunque Ridge gana por MAE en la validación y en 2026, su mejora en la prueba final es solo **38,66 € (0,94 %)**; la comparación pareada bootstrap de la diferencia de MAE da un intervalo del 95 % de **−109,33 € a 178,34 €**, que incluye cero. Su WAPE sigue en 53,87 % y su sesgo medio es −1.678,01 €, frente a −705,83 € del baseline. No se considera evidencia suficiente para reemplazar el baseline por Machine Learning. Random Forest es peor.

El rango marginal del 90 % del baseline, calibrado con 2025, usa una semiamplitud de 10.453,50 €. Cubrió el 90,55 % de la prueba de 2026, pero su anchura media fue 16.403,50 €. Es un rango amplio y no un intervalo de confianza individual; junto al WAPE, limita su utilidad para aprobar presupuestos o comparar ofertas automáticamente.

Errores del baseline comparable en la prueba 2026 por grupos textuales solapables: publicidad/comunicación/campañas (96; MAE 6.534,28 €), cultural/artístico (782; 3.191,69 €) y mantenimiento (299; 4.494,66 €). En publicidad el Ridge empeora a 7.248,14 €. Por bandas del importe objetivo, el MAE del baseline es 3.828,66 € (<1.000 €, n=173), 2.816,74 € (1.000–5.000 €, n=876), 3.913,61 € (5.000–15.000 €, n=720) y 7.615,96 € (>15.000 €, n=390).

**Decisión de publicación:** no se reemplazó el modelo publicado ni se integró el predictor con `/predict`, Supabase o Vercel. No se creó `contratos_madrid`, no se aplicó SQL, no se cargaron datos y no se publicó ningún modelo nuevo. La evidencia disponible no justifica presentar una predicción de coste como suficientemente precisa para uso operativo. El endpoint de Render y la web de Vercel permanecen en su estado previo.

## Fuente experimental anterior: PLACSP

- **Fuente:** [Plataforma de Contratación del Sector Público (PLACSP), Ministerio de Hacienda](https://www.hacienda.gob.es/es-ES/GobiernoAbierto/Datos%20Abiertos/paginas/licitaciones_plataforma_contratacion.aspx).
- **Cobertura publicada:** perfiles de la plataforma desde 2012; agregación desde 2016; contratos menores desde 2018.
- **Formatos y actualización:** feeds Atom/XML paginados y ficheros ZIP de históricos; actualización diaria según la documentación oficial. Los feeds incluyen enlaces `rel="next"` y pueden incluir avisos de borrado.
- **Reutilización:** se permite la reutilización comercial y no comercial. Hay que atribuir «Origen de los datos: Ministerio de Hacienda», indicar la fecha de actualización cuando conste, no desnaturalizar los datos ni insinuar respaldo del Ministerio y conservar los metadatos. No se identificó un SPDX específico.
- **Alcance del primer modelo acordado:** CPV `7934xxxx` y país de ejecución `ES`. Relaciones públicas `79416xxx` quedan fuera del primer modelo y se analizarán aparte.
- **Estado:** se consultaron feeds reales y se procesó un ZIP histórico de enero de 2025. No se ha escrito nada en Supabase ni se ha usado PLACSP para entrenar o sustituir el modelo actual.

## Campos disponibles

Cuando constan en la entrada, el conector normaliza identificador y título del expediente, órgano comprador, CPV, tipo y estado del contrato, código de resultado, país de ejecución, fecha de adjudicación, adjudicatario, importes neto y bruto con moneda, duración y unidad, enlace al expediente y fecha de actualización de la fuente. Estos campos pueden faltar según el expediente o el feed.

## Primera consulta real

El 03/12/2026 se consultó la primera página de cada feed. Son páginas recientes, no una descarga completa:

| Feed | Actualizado según Atom | Entradas de la página | CPV candidatos | Candidatos con fecha, importe neto positivo y EUR (sin filtro ES) |
|---|---:|---:|---:|---:|
| Perfiles | 30/11/2026 | 215 | 3 | 1 |
| Agregación sin menores | 03/12/2026 | 9 | 0 | 0 |
| Contratos menores | 03/12/2026 | 227 | 6 | 6 |

Las tres páginas anunciaron más contenido mediante `rel="next"`; por tanto, esos conteos no representan todo el feed.

Muestra normalizada de la página de perfiles:

| Identificador | CPV | Fecha de adjudicación | Importe neto | Duración | Expediente |
|---|---|---|---:|---|---|
| `CON21-2026/0199` | `79341000` | 30/11/2026 | 11.232 EUR | 2 años (`ANN`) | [Ver expediente](https://contrataciondelestado.es/wps/poc?uri=deeplink:detalle_licitacion&idEvl=9ZGkemr0bkGzz8fXU2i3eQ%3D%3D) |

## Histórico y viabilidad

El ZIP completo oficial de perfiles de enero de 2025 se reprocesó en modo de solo lectura. El parser devuelve 43.008 filas de resultados activos, deduplicadas y sin tombstones; corresponden a 30.446 entradas Atom y 27.993 expedientes. Por tanto, 27.993 cuenta expedientes, mientras que 43.008 cuenta resultados: no son magnitudes comparables.

La auditoría secuencial de resultados fue:

| Filtro | Antes | Excluidos | Después |
|---|---:|---:|---:|
| Tipo servicio y al menos un CPV `7934xxxx` | 43.008 | 42.361 | 647 |
| Lugar de ejecución `ES` | 647 | 1 | 646 |
| Fecha válida | 646 | 221 | 425 |
| Adjudicatario presente | 425 | 24 | 401 |
| Moneda neta `EUR` | 401 | 0 | 401 |
| Importe neto positivo | 401 | 14 | 387 |
| Código de resultado `8` o `9` | 387 | 0 | 387 |
| `award_contract_id` presente | 387 | 387 | 0 |

Las 387 filas finales siguen siendo candidatas preliminares, no observaciones aptas según el criterio vigente: ninguna tiene `award_contract_id`. Los códigos de resultado son `8` (adjudicado) y `9` (formalizado), según el codelist CODICE consultado; la página oficial del codelist no estuvo accesible directamente durante esta revisión. Las fechas van de 2019 a 2025 y los importes de 0,01 a 14.000.000 EUR. El reparto por año es 2019: 2; 2021: 2; 2022: 7; 2023: 48; 2024: 194; 2025: 134.

La corrección del parser lee el identificador de lote desde `cbc:ProcurementProjectLotID`. De las 387 filas, 179 llevan ID de lote y 208 no. Las 179 referencias coinciden con un ID declarado en el mismo expediente; no se observaron referencias huérfanas. La comprobación de tres XML originales con varios lotes verificó 10/10 referencias (expedientes con 6, 2 y 2 lotes). Sin embargo, las 179 filas representan solo 131 pares expediente-lote distintos: 12 pares aparecen repetidos y reúnen 60 filas. No se deben tratar las 179 como observaciones independientes ni deduplicar los pares repetidos sin determinar si son revisiones o adjudicaciones distintas.

La cifra previa de 203 candidatos no se puede reproducir: no se conserva el script/snapshot que la generó y los filtros/granularidad previos no coinciden con este recuento por resultado. No es correcto atribuir la diferencia a un único campo. El identificador de lote corregido recupera y valida la relación expediente-lote para 179 filas, pero no genera el `award_contract_id` ausente ni modifica el criterio vigente.

En las filas de servicios con ejecución `ES` aparecen 15 códigos CPV `7934xxxx`; los más frecuentes son `79340000` (280), `79341000` (226), `79341400` (136), `79341200` (79) y `79342200` (67). Son frecuencias de aparición, no categorías mutuamente excluyentes. La amplitud de importes y la diversidad de CPV no permiten concluir homogeneidad ni capacidad predictiva.

Se mantienen los criterios vigentes: solo `7934xxxx`, ejecución `ES` y `award_contract_id` más adjudicatario, fecha e importe neto positivo en EUR. Con esos requisitos, el ZIP aporta **cero filas aptas para entrenamiento**. No se entrenó ni evaluó un modelo con estos datos. No se cambiaron decisiones de modelado.

Se comprobaron solicitudes GET parciales de junio y diciembre de 2024 y febrero, junio y septiembre de 2025; respondieron con HTTP 200 y cabecera ZIP `PK`. Las descargas completas de junio y diciembre de 2024 se interrumpieron (`IncompleteRead` y reinicios de conexión); la descarga de febrero de 2025 devolvió una página HTML de bloqueo, no un ZIP. No se procesaron esos meses y no se repetirán los mismos intentos sin una estrategia alternativa. No hay evaluación multitemporal ni una cantidad definitiva de observaciones de entrenamiento.

Si el histórico PLACSP sigue sin ser suficiente, una fuente pública alternativa a evaluar es [TED, el portal oficial de licitaciones de la UE](https://ted.europa.eu/es/), filtrando anuncios de España (`ES`) y CPV `7934xxxx`. Su cobertura se limita a anuncios publicados en TED y no sustituye todas las contrataciones españolas; antes de usarla habría que validar lotes, importes adjudicados, duplicados y cobertura de marketing.

Para el primer modelo se acordó usar solo `7934xxxx` y exigir país de ejecución `ES`; los CPV `79416xxx` se analizarán por separado. La homogeneidad de `7934xxxx` debe validarse en más años. No se presenta ningún modelo PLACSP como fiable.

El histórico sintético del modelo existente sigue separado de esta fuente y no debe confundirse con datos oficiales. El artefacto actual no se ha sustituido.

## Esquema propuesto para Supabase (no aplicado)

`public.contratos_publicos_es` propone estos campos: `contract_key` (clave única), `source_dataset`, `contract_folder_id`, `award_contract_id`, `award_lot_id`, `source_entry_id`, `title`, `buyer_name`, `cpv_codes`, `contract_type_code`, `status_code`, `result_code`, `location_country_code`, `award_date`, `awardee_name`, `award_amount_net`, `award_currency_net`, `award_amount_gross`, `award_currency_gross`, `duration_value`, `duration_unit`, `source_url`, `source_updated_at`, `imported_at` y `deleted_at`.

El SQL aditivo habilita RLS y propone lectura de `contratos_publicos_es` solo para usuarios autenticados y filas no borradas; no crea políticas de escritura para clientes. La sincronización server-side usa una clave administrativa exclusivamente desde variables de entorno y solo envía filas que pasan `is_training_record`. `public.placsp_sync_state` no tiene política para clientes. El SQL no se ha aplicado y no se importaron filas.

La sincronización incremental ya tiene un script, pero exige que se haya completado una carga histórica y exista un cursor en `placsp_sync_state`. No se inició ni se importaron filas.

El detalle técnico está en [placsp_schema.sql](./apps/Sacha-Aponte/modelo/placsp_schema.sql) y el conector en [placsp_connector.py](./apps/Sacha-Aponte/modelo/placsp_connector.py).
