# Plan de cierre de Procurement Intelligence AI

**Fecha:** 04/12/2026
**Meta:** llegar a una demostración académica defendible antes del 09/12/2026 sin sustituir el baseline experimental, sin exponer secretos y sin hacer cambios correctivos durante esta auditoría.

## Principios de ejecución

1. Preservar el `/predict` legado y mantener el baseline Madrid como contrato aditivo, no como sustitución silenciosa.
2. No afirmar que existen datos en Supabase hasta verificar recuento, identificadores y origen con acceso autorizado.
3. La predicción pública debe proceder del artefacto Madrid y mostrar versión, procedencia, incertidumbre y limitaciones.
4. No volver a entrenar ni desplegar automáticamente. Si la rúbrica exige Ridge supervisado como artefacto separado, solicitar autorización y conservar también el baseline.
5. No poner claves en archivos, frontend, informes, capturas ni argumentos guardados; configurar credenciales únicamente en los gestores de secretos correspondientes.
6. No alterar `compras` ni `favoritos_compras`; cualquier cambio de esquema debe ser aditivo y comprobar primero el estado remoto.
7. El MAE alto no se oculta: la aplicación debe etiquetarse como experimental y no apta para adjudicación automática.

## Prioridad P0 — Bloqueos de requisitos obligatorios

| ID / tarea | Objetivo | Archivos o servicios | Dependencias | Pasos de implementación | Criterio de aceptación | Evidencia | Esfuerzo |
|---|---|---|---|---|---|---|---:|
| P0.1 Versionar y preservar el artefacto Madrid | Hacer recuperable el baseline que hoy solo está local, sin sustituir el modelo anterior. | `apps/Sacha-Aponte/modelo/modelo_madrid_baseline_v1.joblib`, `main.py`, pruebas y repositorio de la app. | Revisión del diff local; confirmar que el artefacto no contiene datos privados. | Revisar los cambios existentes; verificar hash y metadatos; añadir solo archivos necesarios; conservar `modelo.joblib` y la ruta legado; mostrar el diff antes de cualquier commit. | Artefacto reproducible/localizado y versionado; hash coincide con metadatos; el contrato legado sigue cubierto por prueba. | Hash, listado de archivos versionados, resultado de pruebas y diff revisado. | 30–45 min |
| P0.2 Comprobar Supabase antes de escribir | Determinar el estado real de tablas, datos y políticas sin asumir que una respuesta anónima 401 equivale a tabla inexistente. | Proyecto Supabase existente; `contratos_madrid_schema.sql`; `sync_contratos_madrid.py`. | Acceso autorizado del propietario; decidir método de lectura seguro. | Inspeccionar tablas y RLS; contar filas e IDs; verificar duplicados y origen; confirmar que las tablas existentes no se modifican; aplicar esquema independiente solo si falta y tras aprobación. | Recuento y estado RLS quedan documentados; `compras` y `favoritos_compras` permanecen sin cambios; migración idempotente o no necesaria. | Salida de consultas de solo lectura; resultado de políticas sin credenciales impresas; diff del esquema aplicado. | 30–45 min |
| P0.3 Importar los contratos de Madrid | Hacer disponible una tabla histórica independiente para lectura de la aplicación, si la comprobación anterior confirma que no está cargada. | `contratos_madrid`, `sync_contratos_madrid.py`, Supabase. | P0.2 completada; confirmar datos fuente y permisos. | Ejecutar upsert de prueba pequeño; verificar IDs y conteos; ejecutar carga completa; volver a contar y revisar duplicados/importes. No cargar secretos en el repositorio. | La tabla contiene los registros validados, IDs únicos y campos de procedencia/extracción; los conteos de origen y destino se reconcilian. | Conteo antes/después, muestra de IDs anonimizados si corresponde, registro de sincronización y política RLS. | 45–75 min |
| P0.4 Publicar API Madrid sin romper el legado | Exponer el modelo experimental y conservar compatibilidad con los clientes del modelo anterior. | `apps/Sacha-Aponte/modelo/main.py`, artefacto, Render. | P0.1; credenciales de despliegue autorizadas; endpoint y CORS aprobados. | Publicar una ruta Madrid aditiva; mantener el esquema legado; completar `/health` y `/info`; comprobar versión/hash del artefacto y probar `POST` con descripción nueva y con caso sin comparables. | `/health` y `/info` 200; la ruta Madrid devuelve importe únicamente con comparables suficientes; el `/predict` legado sigue pasando sus pruebas. | Respuestas JSON sin secretos, códigos HTTP, tiempos, versión/hash y pruebas de regresión. | 45–75 min |
| P0.5 Publicar la web conectada | Reemplazar la pantalla conceptual por el formulario experimental ya probado en local. | `apps/Sacha-Aponte/web/index.html`, Vercel, API Render. | P0.4; origen Vercel autorizado en CORS; acceso al proyecto de despliegue. | Publicar la interfaz; introducir una descripción nueva; mostrar importe IVA incluido, comparables, referencias, métricas, incertidumbre y advertencia; verificar campo de oferta opcional y estados de error. | El formulario público hace una petición real al endpoint Madrid tras recargar; no muestra valores ficticios; el error de API o falta de comparables no produce estimación inventada. | URL, captura revisada, petición/respuesta de red sin secretos y prueba posterior a recarga. | 45–60 min |
| P0.6 Autenticación y lectura protegida | Cubrir el requisito de autenticación/RLS si aplica a la rúbrica y evitar acceso de escritura desde el cliente web. | Web, Supabase Auth, políticas RLS existentes o aditivas. | P0.2; confirmar el alcance de autenticación exigido por el curso. | Configurar inicio de sesión; definir política de lectura mínima; impedir que el navegador use claves privilegiadas; probar anónimo, usuario autenticado y operación de escritura no autorizada. | El usuario autorizado puede consultar solo los datos permitidos; anónimo y escrituras no autorizadas se rechazan; no hay claves privadas en el navegador. | Pruebas de permisos con perfiles de prueba y configuración documentada sin valores secretos. | 45–75 min |
| P0.7 Verificar MCP publicado | Demostrar una herramienta MCP real con autenticación remota. | `/mcp` en Render, configuración de cliente/agente y herramienta de consulta/estimación. | P0.4; token suministrado/configurado de forma segura por el propietario; servicio despierto. | Confirmar 401 anónimo; autenticar; ejecutar `tools/list`; invocar una herramienta Madrid; revisar que su salida refiere contratos del artefacto/tabla real y no secretos. | Anónimo rechazado y llamada autenticada exitosa con respuesta real; no incluir credencial en logs, archivos ni informe. | Códigos, nombre de herramienta, solicitud saneada y respuesta saneada. | 30–45 min |
| P0.8 Cerrar requisito de ML supervisado si la rúbrica lo exige | Resolver explícitamente la brecha entre el baseline de comparables y el requisito de un modelo supervisado. | Evaluador Madrid, artefacto Ridge separado, API e informe. | Confirmación del requisito; autorización explícita para generar el artefacto; P0.1 como protección del baseline. | Si es obligatorio, reproducir Ridge con partición temporal ya fijada, comparar con baseline, guardar metadatos y exponerlo solo como variante identificada. No seleccionar por complejidad ni reemplazar el baseline sin evidencia. | Artefacto Ridge separado, métricas de test reproducibles y endpoint/etiqueta que identifica exactamente qué modelo responde. | Artefacto, hash, ejecución reproducible, métricas y pruebas de que el baseline sigue intacto. | 60–90 min; no ejecutar sin autorización |

## Prioridad P1 — Funcionamiento y estabilidad

| ID / tarea | Objetivo y pasos | Dependencias | Criterio de aceptación / evidencia | Esfuerzo |
|---|---|---|---|---:|
| P1.1 Prueba E2E pública | Ejecutar login (si aplica), consulta permitida, estimación, referencias, oferta, error por descripción inválida, falta de comparables, timeout y retorno después de recargar. | P0.2–P0.7 según funciones exigidas. | Checklist con códigos HTTP, tiempos, resultados reales saneados y fallos observados; sin flujos simulados. | 30–45 min |
| P1.2 Revisar arranque en frío | Medir Render desde inactivo; confirmar que la web no presenta timeout como resultado correcto y que permite reintentar sin duplicar operaciones. | P0.4–P0.5. | Arranque y primera solicitud completan dentro del límite elegido o muestran un error explícito; no se añade fallback con importes fijos. | 20–30 min |
| P1.3 Confirmar métricas visibles | Comparar `/info`, interfaz e informe para versión, período, MAE, RMSE, WAPE e intervalo marginal. | P0.4–P0.5. | Los valores visibles pertenecen al modelo que realmente responde y se etiquetan como métricas históricas. | 20–30 min |
| P1.4 Revisión final de secretos y permisos | Buscar claves en archivos/capturas; confirmar variables solo en gestores de secretos; comprobar CORS y respuestas anónimas. | P0.2, P0.4–P0.7. | Sin secretos expuestos; política de origen limitada; pruebas de 401/403 cuando proceda. | 20–30 min |

## Prioridad P2 — Documentación y presentación

| ID / tarea | Objetivo y pasos | Dependencias | Criterio de aceptación / evidencia | Esfuerzo |
|---|---|---|---|---:|
| P2.1 Alinear cuaderno con despliegue verificado | Actualizar `idea.md`, `brief.md`, `arquitectura.md`, `datos.md`, `estado.yaml`, `todo.md` y `urls.md` con evidencia final. No modificar `decisiones.md` sin autorización. | P0 y P1; no documentar como terminada una fase pendiente. | Documentos coherentes con endpoints/modelo/dataset/estado Supabase; cada afirmación enlaza evidencia; secretos ausentes. | 30–45 min |
| P2.2 Ensayar demo de cinco minutos | Practicar con la URL pública, una entrada preparada y plan alternativo ante cold start; explicar que la estimación es orientativa. | P1.1; idealmente todos los P0. | Ensayo cronometrado ≤5:00; sin afirmar que Supabase/MCP funcionan si no se verificaron. | 20–30 min |
| P2.3 Preparar evidencia para evaluación | Guardar salidas saneadas de health/info/predict, consulta Supabase, llamada MCP y pruebas de error en el repositorio/carpeta académica autorizada. | P1.1; aprobación de dónde guardar evidencias. | Evidencias legibles y reproducibles, sin secretos ni datos personales innecesarios. | 20–30 min |

## Prioridad P3 — Evoluciones futuras

| Tarea | Por qué se pospone |
|---|---|
| Mejorar la precisión por familia | Los grupos actuales son expresiones exploratorias, no categorías técnicas validadas; la evidencia no justifica un nuevo predictor específico todavía. |
| Añadir unidades, horas, jornadas o duración | No se encontraron esas variables en los CSV actuales. Solo incorporarlas si una fuente fiable las provee antes de adjudicar. |
| Ampliar a PLACSP u otras fuentes | Requiere validar granularidad, identificadores, adjudicación y cobertura antes de mezclar datasets. No cambiar de fuente en el cierre de esta demo. |
| Automatización de carga, agente avanzado y Telegram | No bloquean la demostración mínima y aumentan superficie operativa. |

## Secuencia más corta y segura

1. **Bloque de acceso y protección:** resolver acceso autorizado a Supabase/Render/Vercel/MCP sin compartir secretos; revisar estado de tablas, repositorios y cambios locales.
2. **Preservación del modelo:** versionar de forma revisada el artefacto Madrid y mantener intactos el artefacto y contrato legado.
3. **Datos:** comprobar primero Supabase; aplicar solo esquema aditivo si falta; importar y reconciliar IDs/conteos bajo RLS.
4. **API:** publicar ruta Madrid compatible y probarla, además de volver a comprobar `/predict` legado y los endpoints básicos.
5. **Interfaz:** desplegar el formulario local revisado; validar llamada real, oferta opcional, referencias, incertidumbre y errores.
6. **MCP:** verificar 401 anónimo y llamada autenticada remota.
7. **Cierre académico:** actualizar documentación, recopilar evidencias y ensayar cinco minutos.

Si no hay tiempo o acceso a servicios, no sustituir la evidencia pendiente por capturas locales: presentar la demo local como local y declarar Vercel/Supabase/MCP remotos como pendientes/no verificables.

## Guion propuesto de cinco minutos

| Tiempo | Demostración |
|---|---|
| 00:00–00:40 | Objetivo, fuente oficial y límites del dataset. |
| 00:40–01:20 | Inicio de sesión y consulta de datos, solo si se verifica el requisito y la integración. |
| 01:20–02:10 | `/health` y `/info`: versión y procedencia del modelo activo. |
| 02:10–03:35 | Describir un servicio, estimar, revisar comparables y comparar una oferta. |
| 03:35–04:20 | Llamada MCP autenticada y explicación de la respuesta, solo si fue verificada remotamente. |
| 04:20–05:00 | Métricas, incertidumbre, limitaciones y estado de los requisitos pendientes. |

## Checklist previo a presentar

- [ ] Rama y repositorios identificados; cambios revisados antes de cualquier commit.
- [ ] Artefacto activo y versión visibles; modelo anterior recuperable.
- [ ] Fuente, período de entrenamiento y métrica corresponden al predictor que responde.
- [ ] Supabase y RLS verificados con permisos autorizados; no se infiere su estado desde un 401 anónimo.
- [ ] Aplicación pública recargada y formulario probado contra el API público.
- [ ] MCP anónimo rechazado y herramienta autenticada ejecutada si se anuncia como funcional.
- [ ] Mensaje visible: **MODELO EXPERIMENTAL — NO APTO PARA ADJUDICACIÓN AUTOMÁTICA**.
- [ ] Sin importes fijos, resultados ficticios, tokens en archivos ni credenciales en capturas.
- [ ] Ensayo de cinco minutos completado y alternativa preparada para arranque en frío.

## Estado de ejecución verificado (04/12/2026)

- **P0.1 — completada en GitHub:** commits `9fdb538` y `e0cb8a9` publicados en `joanelablnc-lgtm/Sacha-Aponte`, rama `main`. El artefacto saneado mide 5.055.119 bytes, contiene 6.809 registros y su SHA-256 es `448A189FD7A4351DD2FBD2BDD1EE13458F501C30979CFDC0B25F93D8ABABDC61`. `build_catalog` conserva solo campos de predicción y referencias públicas. El `/predict` legado sigue pasando la regresión local.
- **Pruebas locales:** 15/15 pasan en un entorno temporal aislado. No se volvió a entrenar el baseline ni Ridge.
- **P0.4 — completada y verificada:** servicio `sacha-aponte-modelo`, repo `joanelablnc-lgtm/Sacha-Aponte`, rama `main`, raíz `modelo`. El despliegue manual `dep-dc9998eq1p3s73cteaig` está Live sobre `e0cb8a9`; `/health`, `/info` y `/predict/madrid` válido responden 200; `/info` confirma versión y SHA-256 del artefacto; entrada inválida 422, ausencia de comparables sin estimación y `/predict` legado 200. Auto-Deploy figura “On Commit”, pero no se encontró evidencia que explique por qué el push no inició un despliegue; no se atribuye a una configuración concreta.
- **P0.5 — no desplegada:** la URL Vercel sigue en HTTP 200 con la página conceptual. No muestra el formulario ni login. La conexión del proyecto, repositorio y directorio raíz no se pudo verificar desde el panel.
- **P0.2/P0.3/P0.6 — bloqueadas:** las variables de acceso a Supabase no están configuradas; no se consultó ni modificó la base y no se ejecutó SQL. Tablas, importación y RLS siguen no verificables.
- **P0.7 — parcial:** `/mcp` remoto sin token devuelve 401; `tools/list` y `predecir_coste_madrid` pasan en pruebas locales autenticadas, pero no se dispone de autorización para una llamada remota.
- **Acción del propietario para continuar:** iniciar sesión directamente en los paneles de Render y Vercel para verificar conexión/raíz y desplegar el commit publicado; configurar las credenciales necesarias en los gestores de secretos de cada servicio, sin enviarlas por chat. Para Supabase, conceder acceso autorizado de solo lectura para auditar primero el estado y aprobación separada antes de cualquier escritura.
