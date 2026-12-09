# Decisiones

Una entrada por decisión, la más reciente arriba. Apunta lo que costaría deshacer y lo que te preguntarán en la presentación.

## 03/12/2026: se detiene el entrenamiento hasta verificar adjudicaciones reales

- **Preservación:** confirmé `main` en el cuaderno y submódulo. Dejé todos los cambios locales existentes intactos; no hice commit, push ni despliegue. No hay CSV privado, `.env` o credenciales entre los cambios reportados.
- **Calidad:** el anterior recuento de 203 de enero de 2025 solo exigía CPV, tipo servicio, ejecución ES, fecha y monto neto positivo EUR. No verificaba ID de contrato ni adjudicatario; por ello no lo trato como número definitivo de adjudicaciones. El filtro actualizado requiere ambos.
- **Histórico ampliado:** se comprobó que archivos de meses 2024/2025 responden a GET parcial; la transferencia completa de junio 2024 fue incompleta y diciembre 2024 tuvo reinicios. No se procesaron meses nuevos.
- **Supabase:** no hay credenciales en variables de entorno/archivos locales; la API REST sin credencial devuelve 401. El SQL aditivo y el script incremental están preparados, no ejecutados. Sync requiere cursor inicializado y clave de servidor en el entorno.
- **Entrenamiento:** no se ejecutó. No hay conjunto multitemporal verificado para baseline, Ridge, árboles, MAE, RMSE o error relativo.
- **Integración:** Vercel continúa conceptual; Render `/predict` respondió 200, `/health` y `/info` dieron timeout; MCP sin token devolvió 401. Localmente pasan health/info/predict y rechazo MCP sin token con `MCP_TOKEN` temporal, y MCP lista las herramientas existentes `buscar_compras` y `predecir_importe`.
- **Siguiente paso:** obtener transferencias completas de los archivos históricos (o proveerlos localmente) y auditar cada TenderResult por ID, ganador, fecha, CPV y monto antes de fijar el tamaño del dataset.

## 03/12/2026: PLACSP como fuente pública en evaluación; modelo actual intacto

- **Qué comprobé:** los tres feeds oficiales Atom/XML respondieron. La primera página de cada uno contiene, respectivamente, 215, 9 y 227 entradas; antes de exigir país `ES`, 7 tenían CPV candidato, fecha válida, importe neto positivo y EUR (1 de perfiles y 6 de menores). Hay más páginas.
- **Muestra:** `CON21-2026/0199`, CPV `79341000`, adjudicado el 30/11/2026 por 11.232 EUR netos, duración declarada de 2 años; el enlace original está en `datos.md`.
- **Histórico reprocesado:** el ZIP de enero de 2025 dejó 203 candidatos básicos `7934xxxx` y 5 `79416xxx`; el conjunto combinado contiene 207, de los que 206 tienen ubicación `ES` y uno `UY`. Los conteos excluyen revisiones supersedidas/tombstones, pero todavía no validan lotes ni calidad predictiva.
- **Alcance CPV acordado para el primer modelo:** solo `7934xxxx`; analizar `79416xxx` aparte, sin mezclarlo. La homogeneidad del grupo `7934xxxx` sigue pendiente de validación multianual.
- **Criterio geográfico acordado:** «contrato español» significa lugar de ejecución `ES`; el filtro está aplicado en el conector.
- **Qué no hice:** no apliqué SQL ni escribí en Supabase; no entrené ni sustituí el modelo, ni adapté `main.py`, la web, las herramientas MCP ni los despliegues. La propuesta de esquema está en `apps/Sacha-Aponte/modelo/placsp_schema.sql`.
- **Siguiente criterio:** ampliar el histórico, comprobar duplicados/lotes y vigencia, comparar una validación temporal contra una referencia simple y solo promover el modelo si supera esa referencia.

## 26/11/2026: Evidencia real de la auditoría publicada

- **Qué confirmé:** `/health` y `/predict` responden HTTP 200 en Render; `/predict` devuelve 3559,50 EUR en el ejemplo probado. `/mcp` rechaza sin token con 401.
- **Qué no confirmé:** Una llamada MCP autenticada publicada. `/mcp/` devuelve 500 y el log muestra que el task group del servidor MCP no está inicializado. La prueba local sí lista `buscar_compras` y `predecir_importe` y ejecuta la predicción.
- **Vercel:** La URL publicada continúa mostrando una propuesta conceptual sin formulario ni llamada `fetch` a la API. No declararé consumida la API en Vercel.
- **Supabase:** La lectura pública de `compras` devolvió 401 sin sesión y una prueba MCP con clave publicable quedó limitada por RLS/esquema. No se configuró ni probó una lectura autenticada.
- **Seguridad:** No se encontraron claves secretas ni CSV en el repositorio. Las claves MCP y Supabase permanecieron fuera del código.

## 26/11/2026: Auditoría publicada del modelo, API y MCP

- **Por qué:** Verificar la API pública antes de presentarla evita atribuirle funciones que todavía no funcionan.
- **Qué comprobé:** `/health` y `/info` responden HTTP 200; `/predict` responde HTTP 200 con un ejemplo y devuelve 3559,50 EUR; `/mcp` rechaza una petición sin token con HTTP 401.
- **Qué falta:** Una consulta MCP con Bearer válido, la configuración de una clave publicable de Supabase en Render y una lectura encadenada con RLS. La lectura pública de Supabase devolvió 401 sin sesión.
- **Qué corregí:** La web ahora tiene un formulario que llama a `/predict`; `buscar_compras` aplica mínimo y máximo de importe y rechaza claves secretas. No se han publicado claves ni archivos `.env`.

## 26/11/2026: Predigo el importe de una compra con proveedor, categoría, cantidad y estado

- **Por qué:** Es una regresión útil para estimar `importe_eur` en euros a partir de datos conocidos antes del importe. El modelo sencillo elegido fue Ridge dentro de un Pipeline; el preprocesado incluye imputación y codificación One-Hot.
- **Qué descarté:** Clasificar el estado o el importe por tramos, y usar el UUID o la fecha como pista directa.
- **Resultado:** La predicción ingenua de la media del conjunto de aprendizaje tiene un MAE de 962,96 EUR. Ridge obtiene 1207,30 EUR en el mismo examen aleatorio de 20 %, por lo que no mejora al listón y es una base que no conviene publicar como estimación fiable.
- **Cómo queda:** Modelo guardado en `apps/modelo/modelo.joblib`, cifras en `metricas.json`, API local probada y MCP protegido preparado. Falta desplegar en Render y conectar la URL de la app.

## DD/MM/AAAA: [la decisión en una frase]

- **Por qué:** [...]
- **Qué descarté:** [...]
