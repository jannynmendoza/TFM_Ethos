# Evidencias de integración de Procurement Intelligence AI

**Fecha de comprobación:** 04/12/2026

**Estado global:** integración parcial. El baseline está versionado en GitHub y activo en Render; la aplicación pública de Vercel sigue sin actualizarse. Supabase y MCP remoto autenticado siguen pendientes.

## GitHub y preservación

- Repositorio de aplicación: [joanelablnc-lgtm/Sacha-Aponte](https://github.com/joanelablnc-lgtm/Sacha-Aponte).
- Rama publicada: `main`, commit actual `e0cb8a90a61fb7f4c360adbff4066126bd9b8aa2`.
- Commit `9fdb538`: baseline Madrid saneado, dependencias de ejecución/reconstrucción, pruebas y formulario; conserva `modelo.joblib` y la entrada `/predict` legado.
- Commit `e0cb8a9`: `/info` informa del SHA-256 del artefacto realmente cargado.
- Archivos staged en los commits: únicamente artefacto/código Madrid necesario, parser compartido, reporte de evaluación, pruebas, API y formulario. Los cambios de README, PLACSP y sincronización SQL no se incluyeron.
- Artefacto local: `modelo_madrid_baseline_v1.joblib`, 5.055.119 bytes, 6.809 registros.
- SHA-256: `448A189FD7A4351DD2FBD2BDD1EE13458F501C30979CFDC0B25F93D8ABABDC61`.
- Campos conservados: `description_normalised`, `award_amount_gross_eur`, `award_date`, `registration_id`, `object_description`, `source_url`. No aparecen `supplier_name`, `supplier_tax_id`, `invited_suppliers_raw` ni `bidder_count`.
- Se escanearon archivos de texto del repositorio buscando patrones comunes de claves/tokens; no hubo coincidencias. Es un escaneo acotado, no una certificación de ausencia de credenciales fuera de esos archivos.

## Modelo y pruebas locales

| Propiedad | Evidencia |
|---|---|
| Versión | `madrid-comparable-median-v1` |
| Datos | Contratos menores públicos del Ayuntamiento de Madrid; artefacto entrenado con 6.809 servicios de 2021–2024. |
| Variable de entrada | `OBJETO DEL CONTRATO`, normalizado y vectorizado con TF-IDF. |
| Objetivo | Importe de adjudicación con IVA, EUR. |
| Método | Vecinos por similitud coseno, hasta 10; similitud mínima 0,1; requiere al menos 3; mediana de importes comparables. |
| Test temporal independiente | 2026 parcial hasta 29/10/2026; MAE 4.130,55 €, RMSE 7.522,54 €, WAPE 54,38 %. |
| Cobertura | 2.159 consultas del test; 2.159 con comparables disponibles y cero fallback global. |
| Incertidumbre | Radio marginal de 10.453,50 €; cobertura empírica 90,55 % y anchura media 16.403,50 €. No es un intervalo individual condicionado al servicio. |

Pruebas ejecutadas en entorno temporal aislado, sin descargar datos ni entrenar:

```text
python -m unittest test_madrid_api test_madrid_baseline test_madrid_contracts test_madrid_evaluation
Ran 15 tests — OK
git diff --check — OK
```

La suite valida la API Madrid, el contrato legado, la serialización sin identificadores de proveedor, comparables/ausencia de comparables, parsing de contratos, evaluación temporal y flujo MCP local autenticado. El MCP local valida `tools/list` y `predecir_coste_madrid` con un token efímero; no acredita el endpoint público.

## Render

URL: [sacha-aponte-modelo.onrender.com](https://sacha-aponte-modelo.onrender.com).

Configuración verificada: repo `joanelablnc-lgtm/Sacha-Aponte`, rama `main`, raíz `modelo`, build `pip install -r requirements.txt`, start `uvicorn main:app --host 0.0.0.0 --port $PORT`. Auto-Deploy figura “On Commit” y los filtros están vacíos. El push no produjo un despliegue observable; no se encontró evidencia suficiente para atribuirlo a una configuración concreta. Se lanzó **Deploy latest commit** manualmente, sin limpiar caché. El despliegue `dep-dc9998eq1p3s73cteaig` figura **Deploy succeeded | Live**, disparado por Dashboard, sobre commit `e0cb8a90a61fb7f4c360adbff4066126bd9b8aa2`; el build figura exitoso.

| Prueba externa | Resultado | Interpretación |
|---|---|---|
| GET `/health` | HTTP 200; 154 ms | Servicio disponible. |
| GET `/info` | HTTP 200; 79 ms | Versión `madrid-comparable-median-v1`, SHA-256 `448A189FD7A4351DD2FBD2BDD1EE13458F501C30979CFDC0B25F93D8ABABDC61`; dataset de entrenamiento: 6.809 registros. |
| POST `/predict/madrid` con descripción nueva | HTTP 200; 117 ms; estimación 1.690,51 € IVA incluido; 10 comparables y referencias | Cálculo dinámico servido con la versión Madrid. La respuesta incluye métricas históricas, incertidumbre y la limitación de uso experimental. |
| POST `/predict/madrid` con descripción demasiado corta | HTTP 422; 58 ms | Validación rechaza la entrada. |
| POST `/predict/madrid` sin comparables suficientes | HTTP 200; 250 ms; `estimacion_disponible=false`, cero comparables e importe nulo | No se devuelve una estimación inventada. |
| POST `/predict` con payload legado válido | HTTP 200; 129 ms; 3.559,50 € y MAE declarado 1.207,30 € | El endpoint legado continúa funcionando sin cambios. |
| GET `/mcp` sin token | HTTP 401 (prueba previa) | Rechazo anónimo confirmado; no se probó la llamada autenticada remota en esta tarea. |

No se modificaron variables de entorno ni servicios de Supabase, Vercel o MCP. La respuesta Madrid no incluyó claves `supplier_name` ni `supplier_tax_id`.

## Vercel

URL: [web-omega-six-v7c2vgocas.vercel.app](https://web-omega-six-v7c2vgocas.vercel.app/).

La página pública responde HTTP 200, pero después de los pushes continúa mostrando una pantalla conceptual. No hay formulario, inicio de sesión, petición visible a Render, ni consulta real a Supabase. El proyecto, repositorio conectado y directorio raíz de Vercel no se pudieron verificar desde el panel; no se afirma que el formulario local esté publicado.

## Supabase y autenticación/RLS

- Proyecto documentado: `https://ikedmkwmkqwkgsnthvre.supabase.co`.
- No había variables `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_KEY` ni `SUPABASE_SERVICE_ROLE_KEY` en el entorno.
- No se ejecutó SQL, no se consultaron tablas y no se escribieron datos.
- Existencia de `contratos_madrid`, conteo, duplicados, importación, RLS y políticas: **no verificables**.
- La web pública no presenta login. No se comprobó autenticación de usuario ni acceso autorizado a datos.
- Las tablas `compras` y `favoritos_compras` no se modificaron.

## Matriz de cumplimiento actual

| Requisito | Estado | Evidencia | Bloqueo/acción |
|---|---|---|---|
| Aplicación web pública con estimación real | NO IMPLEMENTADO EN PRODUCCIÓN | Vercel responde 200 con página conceptual. | Confirmar proyecto y raíz en Vercel; desplegar el frontend actualizado tras Render. |
| Inicio de sesión, consulta Supabase y RLS | NO VERIFICABLE | Sin credenciales ni sesión; no se hicieron consultas/escrituras. | Acceso autorizado del propietario; auditar primero tablas y políticas, luego aprobar cambios aditivos. |
| Modelo experimental entrenado/evaluado | FUNCIONAL CON LIMITACIONES | Artefacto local versionado, hash comprobado, métricas temporales reproducibles. | No usar para adjudicación automática; Ridge no tiene artefacto Madrid separado. |
| API Madrid en Render | FUNCIONAL CON LIMITACIONES | Despliegue `e0cb8a9` Live; versión/hash confirmados; predicción pública, validación, ausencia de comparables y ruta legado probados. | Mantener la etiqueta experimental; completar la integración web y pruebas E2E. |
| Endpoint legado | FUNCIONAL Y VERIFICADO | POST `/predict` con payload anterior devuelve HTTP 200. | Mantenerlo sin cambios en el despliegue Madrid. |
| MCP autenticado remoto | PARCIALMENTE IMPLEMENTADO | Remoto anónimo 401; suite local autenticada pasa. | Configurar token en el gestor de secretos y ejecutar `tools/list` y la herramienta Madrid remotamente. |
| Documentación y pruebas reproducibles | FUNCIONAL CON LIMITACIONES | Commits, hash, pruebas y este informe están versionados/preparados. | Actualizar la referencia del submódulo académico y mantener estados remotos pendientes. |
| Demostración integrada de cinco minutos | PENDIENTE | No hay E2E público ni login. | Ensayar únicamente flujos realmente activos; no presentar local como público. |

## Autorización necesaria para continuar

1. Render P0.4 está completada. En Vercel, identificar el proyecto de la URL pública, confirmar su repositorio/branch y raíz, y desplegar el frontend de `web/` usando el endpoint Madrid ya verificado. Mantener `MCP_TOKEN` únicamente en el gestor de secretos.
2. En Supabase, el propietario debe habilitar acceso autorizado de lectura para revisar tablas/RLS. Después de verificar el estado, solicitar aprobación antes de ejecutar la migración aditiva o importar registros. No enviar claves ni tokens por chat.
3. Tras la configuración, probar MCP autenticado mediante el cliente autorizado sin registrar ni revelar el token.

## Guion de cinco minutos (solo con la versión que se haya verificado)

| Tiempo | Contenido |
|---|---|
| 00:00–00:40 | Problema, fuente oficial de Madrid y alcance experimental. |
| 00:40–01:20 | `/info` del entorno que efectivamente se va a demostrar: versión, hash, período y variables; explicar que la salida de Render corresponde al baseline Madrid experimental. |
| 01:20–02:40 | Describir un servicio nuevo, mostrar estimación, contratos comparables y oferta opcional; el endpoint Madrid ya está desplegado, pero la demostración pública desde Vercel sigue pendiente. |
| 02:40–03:30 | Mostrar MAE/RMSE/WAPE e incertidumbre; explicar que el texto no prueba equivalencia técnica. |
| 03:30–04:20 | Mostrar respuesta sin estimación cuando faltan comparables; no introducir importes de respaldo. |
| 04:20–05:00 | Estado real de Supabase/MCP, limitaciones y siguientes pasos. Si siguen sin acceso, declarar esas piezas pendientes, no simular login ni herramienta remota. |

**Advertencia visible requerida:** MODELO EXPERIMENTAL — NO APTO PARA ADJUDICACIÓN AUTOMÁTICA.
