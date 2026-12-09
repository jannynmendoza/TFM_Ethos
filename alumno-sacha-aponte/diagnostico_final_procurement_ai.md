# Diagnóstico final de Procurement Intelligence AI

**Fecha de comprobación:** 04/12/2026
**Alcance:** auditoría de solo lectura y pruebas locales. No se ejecutó SQL, no se escribieron datos en Supabase, no se entrenó ningún modelo, no se desplegó, no se hizo commit ni push. La rama observada en el cuaderno y en el repositorio de la app es `main`.

## Resumen ejecutivo

El baseline experimental de Madrid funciona localmente: carga un artefacto con 6.809 contratos históricos, calcula estimaciones distintas según la descripción y muestra comparables y limitaciones. Se confirmó el flujo desde la web local hasta el API local después de recargar la página. Esto no demuestra que esa versión esté desplegada.

La versión pública está desfasada respecto al trabajo local:

- **Render:** `/health`, `/info` y `/predict` responden para el modelo anterior. La ruta no acepta el contrato Madrid y `/predict/madrid` devuelve 404. El artefacto Madrid no está publicado.
- **Vercel:** la web carga con HTTP 200, pero continúa siendo una página conceptual, sin formulario, login ni petición al API/Supabase.
- **Supabase:** no hay credenciales en el entorno de auditoría. La petición REST anónima devolvió 401, lo que no permite determinar tablas, recuentos, duplicados ni RLS.
- **MCP:** el endpoint público rechaza peticiones anónimas con 401. No se pudo comprobar una llamada autenticada al servicio remoto; sí existe evidencia local de herramientas y llamada autenticada con token efímero.

Por tanto, las tres piezas obligatorias aún no están completas en la versión pública. El predictor local es una demo experimental verificable, no un servicio publicado ni apto para adjudicación automática.

## Evidencia por componente

| Componente | Estado | Evidencia verificable | Problema identificado | Criticidad | Acción correctiva |
|---|---|---|---|---|---|
| Datos oficiales de Madrid | FUNCIONAL CON LIMITACIONES | Cuatro CSV oficiales descargados el 03/12/2026; 19.936 filas, 19.936 registros únicos y 11.895 servicios válidos para el análisis. `sync_contratos_madrid.py --dry-run` validó el conjunto sin escribir datos. | El importe publicado puede actualizarse durante la ejecución; no existen variables de volumen/horas/unidades. | Alta | Mantener procedencia y fecha visibles; validar los datos almacenados antes de afirmar que están en Supabase. |
| Baseline experimental local | FUNCIONAL CON LIMITACIONES | Artefacto `madrid-comparable-median-v1`; respuesta dinámica en navegador local con 10 comparables. `/info` local muestra variables, procedencia, métricas e incertidumbre. | El texto TF-IDF puede devolver contratos con similitud léxica pero distinta equivalencia técnica. MAE y rango son altos. | Alta | Mostrar referencias y advertencias; no usar para decisión automática. |
| Artefacto Madrid versionado | PARCIALMENTE IMPLEMENTADO | Existe `modelo_madrid_baseline_v1.joblib`, SHA-256 `FC7302B274991375A979CD8FCB2E84B30F9202C0A464863BBD095E0BF1A9C2AF`. | El artefacto es local y no está seguido por Git. No está publicado en Render. | Alta | Revisar e incluir el artefacto en un cambio versionado antes del despliegue, preservando el modelo anterior. |
| Ridge Madrid | PARCIALMENTE IMPLEMENTADO | El evaluador conserva métricas temporales de Ridge. | No se encontró artefacto Ridge Madrid persistido ni endpoint que lo exponga. No se debe confundir con el Ridge legado publicado. | Alta si la rúbrica exige ML supervisado | Confirmar el requisito académico; si es obligatorio, preparar una ejecución reproducible y un artefacto separado con autorización. |
| API pública Render | FUNCIONAL CON LIMITACIONES | GET `/health` HTTP 200 en 0,167 s y GET `/info` HTTP 200 en 0,061 s tras despertar el servicio. POST legado `/predict` HTTP 200 en 0,08 s. | La API pública es la versión anterior; el arranque en frío agotó los primeros timeouts de 45 s. | Crítica | Añadir el contrato Madrid sin romper el legado y repetir pruebas públicas tras el despliegue. |
| Aplicación pública Vercel | PARCIALMENTE IMPLEMENTADO | GET de la URL pública HTTP 200 en 1,071 s; recarga confirmada en navegador. | Es una página conceptual: no hay formulario, login ni `fetch` al API/Supabase; no coincide con `web/index.html` local. | Crítica | Publicar la interfaz revisada y demostrar la petición real al API. |
| Supabase | NO VERIFICABLE | No se encontraron `SUPABASE_URL`, `SUPABASE_KEY` ni `SUPABASE_SERVICE_ROLE_KEY` en el entorno. Consulta REST anónima a `contratos_madrid` devolvió 401 por falta de `apikey`. | No se pueden inferir el esquema, existencia de la tabla, recuentos, RLS o uso por la aplicación. | Crítica | Verificar con acceso autorizado y lectura de solo lectura; aplicar esquema aditivo solo después de comprobar el estado existente. |
| MCP remoto | FUNCIONAL CON LIMITACIONES | GET anónimo a `/mcp` y `/mcp/` respondió HTTP 401. | No se verificó `tools/list` ni una llamada autenticada remota. | Crítica | Tras publicar, probar herramienta con credencial autorizada sin imprimirla ni guardarla en documentación. |
| MCP local | FUNCIONAL CON LIMITACIONES | Las pruebas locales validaron el rechazo anónimo y una llamada autenticada a `predecir_coste_madrid` con token efímero. | La evidencia local no confirma el servicio remoto ni su inicialización tras arranque en frío. | Alta | Repetir `tools/list` y `tools/call` en el endpoint publicado. |
| Documentación académica | PARCIALMENTE IMPLEMENTADO | Se revisaron `idea.md`, `brief.md`, `arquitectura.md`, `datos.md`, `decisiones.md`, `estado.yaml`, `todo.md`, `urls.md` y `AGENTS.md`. | `idea.md` sigue como plantilla; `brief.md` y `arquitectura.md` describen una fase anterior; varios estados no distinguían artefacto local de artefacto versionado. | Alta | Sincronizar la documentación después de validar los despliegues. No cambiar `decisiones.md` sin autorización. |
| Preparación de demo | NO VERIFICABLE | Existe una estructura de presentación de cinco minutos en la documentación previa. | No hay evidencia de ensayo con la versión pública integrada. | Media | Hacer un ensayo cronometrado con plan de contingencia. |

## 1. Dataset, extracción y calidad

Fuente oficial: [Contratos menores del Ayuntamiento de Madrid](https://datos.madrid.es/dataset/300253-0-contratos-actividad-menores). Los cuatro recursos respondieron HTTP 200 en la extracción registrada el 03/12/2026 y se leyeron con CP1252.

| Recurso | CSV | Filas | Servicios válidos en el snapshot |
|---|---|---:|---:|
| 2023 | `300253-4-contratos-actividad-menores-csv` | 5.755 | 3.317 |
| 2024 | `300253-2-contratos-actividad-menores-csv` | 5.575 | 3.276 |
| 2025 | `300253-27-contratos-actividad-menores-csv` | 4.830 | 3.001 |
| 2026 | `300253-26-contratos-actividad-menores-csv` | 3.776 | 2.301 |
| **Total** | | **19.936** | **11.895** |

Los 11.895 servicios son filas con tipo Servicios, identificador, descripción y fecha válida e importe de adjudicación positivo. Se encontraron 19.936 identificadores únicos, cero duplicados por registro y dos importes no positivos excluidos del conjunto apto. Se conservaron los extremos, incluido el máximo de servicios de 231.251,57 €. El año 2026 es parcial, hasta el 29/10/2026.

Las columnas originales documentadas en los CSV son:

`N. DE REGISTRO DE CONTRATO`, `N. DE EXPEDIENTE`, `CENTRO - SECCION`, `ORGANO DE CONTRATACION`, `OBJETO DEL CONTRATO`, `TIPO DE CONTRATO`, `N. DE INVITACIONES CURSADAS`, `INVITADOS A PRESENTAR OFERTA`, `IMPORTE LICITACION IVA INC.`, `N. LICITADORES PARTICIPANTES`, `NIF ADJUDICATARIO`, `RAZON SOCIAL ADJUDICATARIO`, `PYME`, `IMPORTE ADJUDICACION IVA INC.`, `FECHA DE ADJUDICACION`, `PLAZO`, `FECHA DE INSCRIPCION`.

En 2025 y 2026 se añaden `ORGANISMO_CONTRATANTE` y `ORGANISMO_PROMOTOR`; no están en 2023–2024. Las columnas principales de descripción, tipo, fecha, órgano, centro e importes no presentan nulos en el perfil del diagnóstico anterior. Los campos con nulos observados fueron invitaciones/número de invitaciones, en proporciones inferiores al 1,4 % por año. La fuente y los hashes SHA-256 de los cuatro ficheros están en el [reporte de evaluación versionado](./apps/Sacha-Aponte/modelo/evaluacion_madrid_03-12-2026.json).

No hay CPV, moneda explícita, fecha previa a la contratación, volumen, horas, unidades ni número de sesiones. `PLAZO` está informado, pero el dataset no identifica claramente unidad ni disponibilidad antes de adjudicar. Los datos se separaron: 11.895 servicios aptos; suministros y obras no se mezclaron con servicios.

## 2. Modelo local y métricas

### Contrato del baseline

| Elemento | Valor comprobado |
|---|---|
| Versión | `madrid-comparable-median-v1` |
| Entrenamiento del artefacto | 6.809 servicios con adjudicación entre 2021 y 2024 |
| Dataset | CSV públicos oficiales de contratos menores del Ayuntamiento de Madrid, extracción 03/12/2026 |
| Objetivo | `IMPORTE ADJUDICACION IVA INC.` en EUR |
| Predictor | `OBJETO DEL CONTRATO` |
| Transformación | Normalización Unicode, minúsculas y retirada de diacríticos; TF-IDF, hasta 10.000 términos, unigramas y bigramas, `min_df=2` |
| Comparabilidad | Similitud coseno; máximo 10 vecinos; similitud mínima 0,1; mínimo 3 comparables |
| Salida | Mediana de importes históricos IVA incluido y referencias utilizadas |
| Incertidumbre | Radio marginal de 10.453,50 €, calibrado en 2025; no es un intervalo individual por servicio |

El endpoint local puede cargar el artefacto sin descargar CSV en cada solicitud. La respuesta local `/info` incluye fuentes, extracción, huellas, variables, métricas y limitaciones. El artefacto local no está versionado y no se encontró publicado en Render.

### Evaluación temporal ya existente

No se entrenó durante esta auditoría. Las cifras siguientes proceden del artefacto de evaluación fechado 03/12/2026.

| Método | Entrenamiento | Validación 2024 MAE / RMSE / WAPE | Prueba 2026 parcial MAE / RMSE / WAPE |
|---|---|---|---|
| Baseline comparable | 2021–2023 en validación; 2021–2024 en test | 4.191,00 € / 6.363,21 € / 56,16 % | 4.130,55 € / 7.522,54 € / 54,38 % |
| Ridge | TF-IDF + OneHotEncoder; `alpha=1` seleccionado en 2024 | 4.118,37 € / 6.278,20 € / 55,18 % | 4.091,89 € / 7.194,16 € / 53,87 % |
| Random Forest + SVD | 120 árboles, hoja mínima 5, 32 componentes | 4.608,67 € / 6.661,26 € / 61,75 % | 4.549,79 € / 8.152,35 € / 59,90 % |

El Ridge redujo el MAE de test en 38,66 € (0,94 %) frente al baseline comparable; el bootstrap pareado del 95 % para la diferencia fue −109,33 € a 178,34 €, incluyendo cero. El baseline sigue siendo la referencia principal local por sencillez; no se ha demostrado una mejora práctica que justifique sustituirlo. No existe un artefacto Ridge Madrid guardado ni publicado. El modelo legado que sí está en producción es distinto.

Para el baseline, los períodos son selección 2021–2023 (3.531 filas), validación 2024 (3.278), calibración 2025 (2.927) y prueba independiente 2026 parcial (2.159). La cobertura temporal es correcta a nivel del identificador de registro. Persiste una reserva: 23 filas de entrenamiento y 332 de validación tienen expediente en notación científica, por lo que no puede descartarse completamente un solapamiento real a nivel de expediente.

### Incertidumbre y limitación de calidad

El rango marginal se calibró con errores absolutos de 2025 y se evaluó en 2026: cobertura empírica 90,55 % para objetivo nominal 90 %, anchura media 16.403,50 € y radio 10.453,50 €. La cobertura es agregada, no condicionada por servicio. El WAPE de test es 54,38 %. Estos resultados limitan el uso presupuestario y no respaldan una adjudicación automática.

La ejecución local por navegador, tras recargar la página, envió esta descripción: «Servicio de mantenimiento preventivo y correctivo de bombas de agua y sistemas de depuracion en piscinas municipales, con reparaciones y repuestos». El API devolvió **4.204,75 €**, diez contratos y el rango marginal mostrado por la interfaz. Se introdujo una oferta de 5.000 € y la interfaz calculó una desviación de **795,25 € (18,91 %)**. La lista incluyó, entre otros, un contrato de mantenimiento de pantallas LED (similitud 0,4659), lo cual evidencia que la similitud textual no garantiza comparabilidad técnica. Es una prueba funcional de salida, no una evaluación con valor real conocido.

No se halló un archivo con diez predicciones anonimizadas y sus importes reales. Generar tales ejemplos exigiría volver a aplicar el modelo sobre filas etiquetadas; no se hizo, para no presentar predicciones nuevas como resultados preexistentes.

## 3. Render: prueba pública

URL documentada: [API Render](https://sacha-aponte-modelo.onrender.com). Comprobación del 04/12/2026. La primera llamada a `/health` y `/info` agotó 45 s mientras el servicio despertaba; tras ello respondieron.

| Prueba | Código | Tiempo observado | Resultado |
|---|---:|---:|---|
| GET `/health` | 200 | 0,167 s tras arranque en frío | Servicio disponible; no prueba por sí solo el predictor Madrid. |
| GET `/info` | 200 | 0,061 s tras despertar | Publica el modelo legado: objetivo `importe_eur`, pistas `cantidad`, `proveedor`, `categoria`, `estado`; 40 filas de aprendizaje y 10 de examen; MAE Ridge 1.207,30 € y baseline ingenuo 962,96 €. No publica versión/hash ni Madrid. |
| POST `/predict` con payload legado | 200 | 0,08 s | Payload de prueba no secreto: `{"cantidad":14,"proveedor":"Proveedor Este","categoria":"Servicios","estado":"Pendiente"}`. Respondió 3.559,50 € y MAE declarado 1.207,30 €. Coincidió con la prueba local del contrato legado. |
| POST `/predict` con `descripcion_servicio` Madrid | 422 | 1,49 s | No acepta el contrato Madrid; valida campos del endpoint legado. |
| GET `/predict/madrid` | 404 | No se conservó tiempo exacto | Ruta no publicada. |
| GET `/mcp` y `/mcp/` sin token | 401 | Aproximadamente 41–42 s durante arranque frío | Acceso anónimo rechazado; no demuestra que una herramienta autenticada funcione. |

El estado del cuaderno clasifica el origen del modelo legado como sintético. No se pudo confirmar independientemente el dataset original del despliegue a partir de `/info`; la fuente CSV histórica no está disponible en el árbol inspeccionado. Por tanto, no se presenta la predicción del servicio público como modelo entrenado con datos de Madrid.

## 4. Vercel y Supabase

### Vercel

URL: [Aplicación pública](https://web-omega-six-v7c2vgocas.vercel.app). La portada devolvió HTTP 200 (1,071 s) y se recargó en navegador. El contenido observado es conceptual, sin `<form>`, login o llamada `fetch`; no muestra datos reales de Supabase ni consume Render. El formulario de [index.html local](./apps/Sacha-Aponte/web/index.html) sí fue probado contra el API local, pero no coincide con la versión pública.

### Supabase

El proyecto documentado es `https://ikedmkwmkqwkgsnthvre.supabase.co`. No había variables de acceso configuradas en el entorno de auditoría. Una petición anónima a REST para `contratos_madrid` devolvió 401 por ausencia de `apikey`; esto no permite distinguir tabla inexistente de tabla protegida ni probar permisos autenticados. Por tanto:

- Existencia de tablas remotas (`compras`, `favoritos_compras`, `contratos_madrid`): **no verificable**.
- Conteo de datos, duplicados, importación de Madrid y origen exacto en Supabase: **no verificables**.
- Activación y eficacia de RLS/políticas: **no verificables**.
- Consulta desde la aplicación pública: **no demostrada**.

El script local de sincronización, en modo `--dry-run`, validó 19.936 registros y 11.895 servicios elegibles sin escribir en la base. El SQL aditivo existe, pero no se aplicó.

## 5. MCP

La URL publicada es [servidor MCP](https://sacha-aponte-modelo.onrender.com/mcp). Las peticiones anónimas fueron rechazadas con HTTP 401. No se solicitó ni se reveló ninguna credencial. No se pudo verificar una llamada remota autenticada, listar sus herramientas ni comprobar que la respuesta remota contuviera datos reales.

En local, las pruebas existentes verificaron `tools/list`, el rechazo anónimo y una llamada autenticada a `predecir_coste_madrid` con token efímero de prueba. Esto solo acredita la implementación local. No se concluye que el MCP publicado esté operativo con herramientas.

## 6. Pruebas ejecutadas y pendientes de extremo a extremo

| Paso | Estado | Evidencia |
|---|---|---|
| Inicio de sesión en web | PENDIENTE | No hay login en la web pública revisada. |
| Consulta de contratos históricos desde Supabase | PENDIENTE / NO VERIFICABLE | Sin credenciales; la web pública no consulta Supabase. |
| Descripción enviada desde interfaz local | EJECUTADO LOCALMENTE | Después de recargar el navegador, envío real al API local: estimación 4.204,75 €, 10 referencias. |
| Comparación opcional con oferta | EJECUTADO LOCALMENTE | Oferta 5.000 €; desviación 795,25 € (18,91 %). |
| `/health` y `/info` de Render | EJECUTADO | Ambos HTTP 200 después del arranque; el `/info` es del modelo legado. |
| Predicción Madrid en Render | FALLIDA / NO PUBLICADA | Payload Madrid en `/predict`: 422; `/predict/madrid`: 404. |
| Predicción legado en Render | EJECUTADO | POST `/predict` respondió 200 con contrato anterior. |
| MCP anónimo en Render | EJECUTADO | HTTP 401 en `/mcp` y `/mcp/`. |
| Herramienta MCP autenticada en Render | PENDIENTE | No se verificó una llamada remota autenticada. |
| Herramienta MCP autenticada local | EJECUTADO LOCALMENTE | Prueba local con token efímero; no extrapolable al despliegue. |
| Pruebas automatizadas locales | EJECUTADO | 14 pruebas locales del API, MCP, contratos y evaluación pasaron en la validación previa. No se repitió entrenamiento. |
| Recarga y nueva consulta en web local | EJECUTADO | La página cargó sin resultado guardado y volvió a obtener estimación al enviar la descripción. |

## 7. Cumplimiento académico: lectura actual

| Requisito | Estado | Evidencia/pendiente |
|---|---|---|
| Aplicación web desplegada | PARCIALMENTE IMPLEMENTADO | Dominio responde 200, pero despliega vista conceptual, no la aplicación con datos. |
| Autenticación y RLS de Supabase | NO VERIFICABLE | Sin acceso; no hay login visible en Vercel. |
| Modelo entrenado y evaluado | FUNCIONAL CON LIMITACIONES | Evaluación temporal de baseline/Ridge/RF disponible. La versión local es experimental; el artefacto Madrid no está versionado. |
| Modelo expuesto por API Render | PARCIALMENTE IMPLEMENTADO | API pública responde para el modelo legado; el baseline Madrid local no está publicado. |
| MCP autenticado y funcional | PARCIALMENTE IMPLEMENTADO | Rechazo anónimo remoto comprobado; herramienta autenticada solo local. |
| Decisiones y documentación técnica | PARCIALMENTE IMPLEMENTADO | Hay evaluación y documentos; `idea.md` está sin completar y `brief.md`/`arquitectura.md` necesitan reflejar el estado actual. No modificar `decisiones.md` sin autorización. |
| Evidencias reproducibles | PARCIALMENTE IMPLEMENTADO | JSON de evaluación, artefacto, pruebas y dry-run; artefacto Madrid aún no está seguido por Git y faltan evidencias públicas E2E. |
| Demostración de cinco minutos | NO VERIFICABLE | Guion previo existe; no se encontró evidencia de ensayo con el stack público integrado. |

En esta auditoría no se encontraron patrones comunes de claves/tokens en los archivos de texto revisados. Es un escaneo acotado y no certifica que no existan credenciales fuera de esos archivos. No se imprimieron valores de credenciales.

## Conclusión

Lo que funciona hoy es una versión experimental local del baseline, con datos públicos históricos, llamada real desde formulario a API local, comparables, advertencias, oferta opcional y pruebas automatizadas. Lo que no está demostrado es el recorrido público Vercel–Render–Supabase–MCP autenticado. La API pública continúa exponiendo el modelo anterior y la web pública no está integrada.

## Actualización posterior: integración GitHub (04/12/2026)

Después de esta comprobación se publicaron en `main` del repositorio de aplicación los commits `9fdb538` y `e0cb8a9`. El baseline saneado quedó versionado con SHA-256 `448A189FD7A4351DD2FBD2BDD1EE13458F501C30979CFDC0B25F93D8ABABDC61`; las pruebas locales quedaron en 15/15. El segundo commit añade el hash del artefacto cargado a `/info`.

La comprobación pública posterior al push no mostró despliegue: Render sigue con el modelo legado (`/predict/madrid` HTTP 404) y Vercel sigue mostrando la página conceptual. Supabase no se consultó ni modificó por falta de acceso autorizado. El detalle de las pruebas, matriz de cumplimiento, bloqueos y guion de demo se mantiene en [evidencias_integracion_final.md](./evidencias_integracion_final.md).

La secuencia más corta y segura es: revisar/versionar el artefacto y la evidencia; verificar Supabase con acceso autorizado y sincronizar solo tras comprobar el estado existente; desplegar el predictor como ruta compatible, manteniendo el API legado; publicar el formulario; probar MCP autenticado; ejecutar la matriz E2E y ensayar la demo. No se recomienda reconstruir el proyecto ni cambiar el dataset. El plan detallado está en [plan_cierre_procurement_ai.md](./plan_cierre_procurement_ai.md).
