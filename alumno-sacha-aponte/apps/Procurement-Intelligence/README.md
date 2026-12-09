# Sacha-Aponte

## API del modelo

- Servicio gratuito en Render: https://sacha-aponte-modelo.onrender.com
- Salud: https://sacha-aponte-modelo.onrender.com/health
- Información: https://sacha-aponte-modelo.onrender.com/info
- Documentación: https://sacha-aponte-modelo.onrender.com/docs
- MCP protegido: https://sacha-aponte-modelo.onrender.com/mcp

La app Python está en `modelo/`. El modelo y las métricas se incluyen en el repositorio; el CSV privado y el entorno virtual no se publican.

## Evidencia de auditoría

- En la revisión publicada del 03/12/2026, `/predict` respondió HTTP 200; `/health` y `/info` agotaron el tiempo de espera. `/mcp` sin token devolvió HTTP 401, pero no se verificó una sesión remota autenticada.
- La prueba local `modelo/test_api.py`, con `MCP_TOKEN` efímero en el proceso, verificó `/health`, `/info`, `/predict` y el rechazo sin token de `/mcp`.
- `buscar_compras` usa la clave publicable de Supabase y respeta RLS; no acepta claves `service_role` ni `sb_secret_`.
- Prueba MCP local: ambas herramientas aparecen; en esta comprobación autenticada el servidor local listó `buscar_compras` y `predecir_importe`. El MCP remoto no se pudo verificar autenticado.

## Fuente pública PLACSP

- `modelo/placsp_connector.py` consulta y normaliza feeds Atom oficiales de perfiles, plataformas agregadas y contratos menores.
- El filtro inicial de entrenamiento usa servicios CPV `7934xxxx` con país de ejecución `ES`; `79416xxx` queda para un análisis separado. La homogeneidad debe validarse con más años; el modelo actual no se ha sustituido ni reentrenado.
- Los 203 registros de enero de 2025 son candidatos preliminares. La auditoría anterior no exigía identificador de contrato ni adjudicatario; no hay un conteo confirmado de adjudicaciones utilizables y no se entrenará hasta reprocesar los datos.
- `modelo/placsp_schema.sql` es una propuesta aditiva para revisar. No se ha aplicado a Supabase ni se han escrito datos.
- El conector lee ZIP de archivos Atom, sigue la paginación `next`, deduplica por clave de adjudicación y evita colapsar resultados sin ID de contrato.
- `modelo/placsp_sync.py` prepara upsert incremental, tombstones y avance de cursor. Requiere una carga histórica previa, cursor inicializado y `SUPABASE_URL` más una clave administrativa en variables de entorno; no se ejecutó porque no hay credenciales configuradas.
- `modelo/placsp_schema.sql` habilita RLS, permite lectura solo a `authenticated` y no crea políticas de escritura para clientes. La clave administrativa de sincronización nunca debe usarse en la web.
- Para preparar la primera sincronización, importa primero el histórico completo; consulta `next_url` y `feed_updated_at` del feed oficial y registra esos valores en `placsp_sync_state`. Después, configura las variables solo en el entorno confiable y ejecuta `python modelo/placsp_sync.py --dataset perfiles`. El script rechaza iniciar una carga parcial si no hay cursor.
- Ejecución de solo lectura: `python modelo/placsp_connector.py --dataset perfiles`.
- Procesamiento de archivo descargado desde PLACSP: `python modelo/placsp_connector.py --dataset perfiles --archive archivo.zip`.
- Pruebas del conector: `python modelo/test_placsp_connector.py`.
- Pruebas de sincronización: `python -m unittest modelo.test_placsp_sync`.

## Estado de validación (03/12/2026)

- 15 pruebas locales de conector y sincronización pasan; `py_compile` y `git diff --check` pasan.
- La descarga completa de históricos adicionales de 2024/2025 se interrumpió por transferencia incompleta/reinicio de conexión; no se procesaron meses nuevos.
- No hay configuración Supabase en el entorno: SQL no aplicado, cero filas importadas. API REST sin credenciales responde HTTP 401.
- API local: health/info/predict pasan; MCP local autenticado lista `buscar_compras` y `predecir_importe`.
- Render: `/predict` respondió HTTP 200; `/health` y `/info` dieron timeout en esta comprobación. MCP sin token responde HTTP 401; no se verificó autenticación remota.
- La web local (`web/index.html`) muestra el bloqueo real de las estimaciones y permite comprobar `/health` en Render. No llama a `/predict` mientras no haya filas PLACSP aptas ni un modelo validado.
- Vercel sigue publicando una vista conceptual. `urls.md` no identifica el repositorio de despliegue, por lo que no se ha publicado esta reparación.

## Baseline experimental Madrid (validación local)

- Se conserva el modelo anterior. El artefacto `modelo/modelo_madrid_baseline_v1.joblib` usa 6.809 contratos de servicios con adjudicación entre 2021 y 2024; representa cada objeto con TF-IDF y devuelve la mediana de hasta diez vecinos por similitud coseno, con mínimo tres vecinos y similitud mínima 0,1.
- El test temporal independiente de 2026 parcial ya documentado se mantiene: MAE 4.130,55 €, RMSE 7.522,54 € y WAPE 54,38 %. El intervalo marginal calibrado en 2025 tiene radio 10.453,50 €; no es un intervalo individual por servicio.
- `/predict` acepta tanto el contrato histórico como `descripcion_servicio` y `oferta_eur`; `/predict/madrid` también expone el nuevo contrato. Una solicitud sin tres comparables no devuelve importe.
- La web local muestra estimación, métricas, referencias, oferta y desviación. La prueba desde navegador local obtuvo 706,86 € para una descripción histórica de reparación de bomba de piscina, con diez referencias; el resultado confirma el flujo técnico, no la calidad semántica de cada vecino.
- MCP local rechazó una petición sin token con HTTP 401 y, con un token efímero solo de prueba, listó y ejecutó `predecir_coste_madrid`.
- `sync_contratos_madrid.py --dry-run` validó 19.936 filas sin IDs duplicados, de las cuales 11.895 son servicios elegibles. La tabla y RLS están preparadas, pero no se aplicó SQL ni se importaron filas.
- Las pruebas locales `test_madrid_api`, `test_madrid_contracts` y `test_madrid_evaluation` pasan (14 pruebas), igual que el smoke test legacy `test_api.py`. No se desplegó en Render/Vercel, no se verificó Supabase y no se hizo commit/push; faltan credenciales de despliegue/sincronización y el repositorio de despliegue de Vercel no está identificado.