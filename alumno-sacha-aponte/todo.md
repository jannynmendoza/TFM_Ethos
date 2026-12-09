# Qué falta

## Siguientes tres (revisión del 09/12/2026, en este orden)

- [ ] **1. Agente conectado al MCP publicado (30–45 min):** configurar el cliente MCP con el token en variable de entorno (archivo no versionado), ejecutar `tools/list` en Render y una pregunta que llame a `predecir_coste_madrid`; pegar en la bitácora la lista de herramientas, la pregunta, la respuesta y las herramientas llamadas, sin token.
- [ ] **2. Vercel publica la web del repo de la app (45–60 min):** apuntar el proyecto de Vercel a `joanelablnc-lgtm/Sacha-Aponte`, carpeta `web/`; comprobar 200 y una estimación real de `/predict/madrid` desde la URL pública; anotar el repo en `urls.md`.
- [ ] **3. Login de Supabase y listado de `compras` en la web (60 min):** Supabase Auth con clave publicable, política RLS de lectura para `authenticated`, 50 filas con un filtro y, si da tiempo, un favorito por usuario; probar con dos usuarios y anotarlo en la bitácora.

- [ ] Completar el recorrido público Vercel–Render–Supabase–MCP; la API Madrid ya está verificada en Render, pero la web pública sigue conceptual y los datos/MCP autenticado siguen pendientes.
- [ ] Verificar el estado remoto de `contratos_madrid`, recuentos y RLS con acceso autorizado; el 401 anónimo no permite inferir si la tabla existe.
- [ ] Probar una llamada MCP autenticada publicada y ejecutar `tools/list` más la herramienta Madrid; el 401 anónimo ya está confirmado, pero no acredita una llamada autenticada.
- [ ] Alinear la documentación académica después de verificar servicios; no cambiar `decisiones.md` sin autorización.
- [ ] No publicar CSV privados, `.venv`, claves, contraseñas ni tokens.

## Verificación final (04/12/2026)

- [x] Artefacto baseline Madrid local: 6.809 contratos de servicios (2021–2024), objetivo `IMPORTE ADJUDICACION IVA INC.` y predictor `OBJETO DEL CONTRATO`.
- [x] API local `/health` y `/info` HTTP 200; baseline dinámico validado desde el formulario local después de recargar.
- [x] Prueba de interfaz local: estimación 4.204,75 €, diez referencias; oferta de 5.000 € y desviación de 795,25 € (18,91 %). La salida es experimental y no demuestra calidad comercial.
- [x] Pruebas locales del API, MCP, filtrado seguro, contratos y evaluación: 15/15 correctas; no se volvió a entrenar.
- [x] GitHub: commits `9fdb538` y `e0cb8a9` publicados en `main`; se conservan el artefacto y la ruta legado.
- [x] Render P0.4: despliegue `dep-dc9998eq1p3s73cteaig` Live sobre commit `e0cb8a9`; `/health` y `/info` 200; `/info` confirma `madrid-comparable-median-v1` y el hash esperado; `/predict/madrid` devuelve estimación real y referencias (200), entrada corta 422, sin comparables no inventa estimación (200) y `/predict` legado sigue en 200.
- [x] Vercel responde 200, pero tras los pushes sigue mostrando la página conceptual sin formulario, login ni consulta a Render/Supabase.
- [x] MCP remoto sin token devuelve 401; la llamada autenticada local pasó, pero la llamada autenticada remota sigue pendiente.
- [ ] Supabase, tablas, conteos y RLS remotos siguen no verificables sin credenciales autorizadas.
- [x] P0.1: artefacto minimizado conservando los 6.809 registros, vectorizador, matriz, referencias públicas y metadatos; estimaciones, referencias, errores y respuestas API coinciden exactamente con el original.
- [x] P0.1: se retiraron campos no usados, incluidos `supplier_tax_id`, `supplier_name`, `invited_suppliers_raw`, `bidder_count`, `tender_amount_gross_eur` y otros. Las respuestas API no incluyen sus claves ni valores identificativos comprobados.
- [x] P0.1: artefacto saneado versionado en GitHub; hash verificado `448A189FD7A4351DD2FBD2BDD1EE13458F501C30979CFDC0B25F93D8ABABDC61`.
- [ ] Render, Vercel y Supabase no están integrados públicamente: el push no actualizó Render/Vercel y no hay credenciales de Supabase en el entorno.

## Antes del 09/12: secuencia de cierre

- [x] **P0 Artefacto (completado en GitHub):** baseline saneado, código de reconstrucción con filtro seguro, pruebas y endpoint/frontend aditivos; commits `9fdb538` y `e0cb8a9`. El modelo legado sigue intacto.
- [ ] **P0 Datos (60–120 min con acceso):** comprobar tablas/RLS primero; aplicar esquema independiente solo si falta; probar upsert y reconciliar conteos de `contratos_madrid`.
- [x] **P0 API:** commit `e0cb8a9` desplegado manualmente en Render y verificado públicamente; se conserva `/predict` legado.
- [ ] **P0 Web (45–60 min):** verificar proyecto GitHub/root en Vercel y desplegar el formulario; la URL pública sigue conceptual pese al push.
- [ ] **P0 MCP (30–45 min):** probar 401 anónimo y llamada autenticada a una herramienta publicada sin revelar el token.
- [ ] **P1 E2E y demo (45–60 min):** probar errores/timeout, actualizar evidencias y ensayar el guion de cinco minutos.
- [ ] Confirmar si la rúbrica exige un modelo supervisado persistido: Ridge Madrid tiene métricas de evaluación, pero no artefacto guardado ni endpoint; no generarlo sin autorización expresa.

## PLACSP: antes de entrenar o integrar

- [ ] Ampliar el histórico con una estrategia de descarga alternativa; los intentos completos 2024 se interrumpieron y febrero 2025 devolvió una página de bloqueo. No repetirlos sin cambiar estrategia.
- [x] Definir «contrato español» como lugar de ejecución en España (`location_country_code=ES`).
- [x] Reconciliar la granularidad: 27.993 expedientes frente a 43.008 resultados y 30.446 entradas Atom. El recuento previo de 203 no es reproducible porque falta el script/snapshot.
- [x] Corregir el namespace del ID de lote y comparar con XML originales mult lote: 179/179 referencias coinciden con lotes declarados en su expediente.
- [ ] Resolver los 12 pares expediente-lote repetidos (60 resultados) y confirmar si el identificador de lote validado puede sustituir al `award_contract_id`; no cambiar el criterio vigente ni `decisiones.md` sin autorización.
- [ ] El entrenamiento sigue detenido con el criterio vigente: 0 registros tienen `award_contract_id`. Antes de considerar el subconjunto por lote, validar unidad de observación, duplicados, homogeneidad y evaluación temporal.
- [ ] Aplicar el esquema RLS aditivo y cargar solo con credenciales autorizadas; no hay credenciales disponibles actualmente.
- [ ] Inicializar el cursor después de la carga histórica y ejecutar `modelo/placsp_sync.py` con clave de servidor almacenada solo en entorno.
- [ ] Comparar el regresor con una referencia sencilla en una evaluación temporal; reportar MAE, RMSE y WAPE cuando sea adecuado. No reemplazar el modelo si no supera la referencia.
- [ ] Solo tras validar los datos y el modelo, adaptar `/predict`, web y MCP; probar Telegram sin enviar alertas reales.

## Contratos de Madrid: evaluación inicial (03/12/2026)

- [x] Descargar automáticamente los CSV oficiales 2023–2026 y verificar sus encabezados, fechas, importes, tipos, codificación y claves de registro.
- [x] Construir diccionario de datos por año y conservar en el informe la URL fuente, fecha de extracción y SHA-256 de cada CSV.
- [x] Deduplicar por número de registro; conservar separados servicios, suministros y obras. Excluir únicamente importes de adjudicación no positivos del entrenamiento y mantener documentados los extremos.
- [x] Comparar baseline de servicios, baseline de descripciones comparables, Ridge TF-IDF/OneHot y Random Forest con separación temporal y prueba independiente 2026.
- [ ] No presentar el baseline como herramienta operativa ni apta para adjudicación automática. Una demo experimental publicada debe conservar el modelo anterior, mostrar el error y superar las pruebas públicas E2E; el resultado actual no justifica uso decisorio.
- [ ] Antes de integrar una nueva fuente o añadir variables, comprobar su disponibilidad antes de adjudicar y definir un criterio de utilidad con datos nuevos; no incorporar adjudicatario, licitadores, importe de licitación ni fechas posteriores.
