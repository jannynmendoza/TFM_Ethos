# Arquitectura · Procurement Intelligence AI

## Estado

Documento inicial basado en el esquema y los agregados revisados de `public.compras`. La predicción queda fuera de la primera versión hasta resolver las limitaciones descritas en `brief.md`.

## Aplicación

- Aplicación web estática en un único `web/index.html`, con HTML, CSS y JavaScript.
- Cliente Supabase JS v2 desde `https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2/+esm`.
- Publicación web en Vercel.
- El código de la app vive en su repositorio, enlazado como submódulo en `apps/Sacha-Aponte/`.
- La URL de Supabase y la URL de Vercel son distintas. Las claves secretas no van en el cliente ni en el cuaderno.

## Datos y acceso

- Tabla de compras: `public.compras`.
- Clave primaria: `uuid`, tipo `text`.
- La tabla tiene 28 columnas; la app consultará solo las columnas necesarias para la interfaz.
- No mostrar `CIF` ni `Comprador` en la interfaz por defecto. El uso de `Proveedor` también debe limitarse a lo necesario para el caso.
- RLS está activada. El acceso anónimo se bloqueó y se verificó que una consulta anónima devuelve HTTP 401.
- Falta definir qué usuarios están autorizados y crear una política de lectura para ellos. No habilitar lectura para todos los usuarios autenticados si el registro público sigue abierto.

## Funcionalidades de la primera versión

- Listado paginado o limitado a 50 compras.
- Filtros por `Cod_categoria`/`Descripcion_categoria`, `Tipo_pedido` y `Cod_centro`/`Centro`.
- Registro, inicio y cierre de sesión con Supabase Auth.
- Favoritos guardados en `public.favoritos_compras`, con `user_id` asociado a `auth.uid()` y `compra_uuid` de tipo `text` referenciado a `compras.uuid`.
- RLS en favoritos para que cada usuario autenticado pueda leer, insertar y eliminar solo sus propios registros.
- Pie con fuente y licencia, pendientes de confirmar.

## Predicción

No implementar ni mostrar una estimación del coste en esta fase. Antes se necesita confirmar moneda y unidad de `Importe`, ampliar el periodo histórico, tratar importes negativos y definir cómo se compara cada nueva cotización con registros históricos comparables.

## Fuente pública PLACSP (preparación)

- Fuente oficial del Ministerio de Hacienda: [página de datos abiertos](https://www.hacienda.gob.es/es-ES/GobiernoAbierto/Datos%20Abiertos/paginas/licitaciones_plataforma_contratacion.aspx).
- El conector local `apps/Sacha-Aponte/modelo/placsp_connector.py` consulta feeds Atom/XML, normaliza adjudicaciones y permite leer ZIP históricos. Los feeds usan paginación `rel="next"` y pueden incluir tombstones.
- Se han añadido CPV candidatos de publicidad/marketing (`7934xxxx`) y relaciones públicas (`79416xxx`); la categoría homogénea todavía no está validada.
- El esquema aditivo propuesto está en `apps/Sacha-Aponte/modelo/placsp_schema.sql`. Habilita RLS, lectura autenticada de contratos y ninguna escritura desde clientes. No se ha aplicado.
- El análisis anterior de enero de 2025 halló 203 candidatos básicos `7934xxxx`, pero el filtro no exigía ID de contrato ni adjudicatario; no se ha confirmado el número de adjudicaciones válidas. Las descargas completas de otros meses fallaron por cortes/reinicios de conexión.
- Se acordó usar únicamente `7934xxxx` para el primer modelo y analizar `79416xxx` aparte. «Contrato español» significa lugar de ejecución `ES`. La homogeneidad de `7934xxxx` debe comprobarse en varios años; estos conteos no equivalen a datos ya usados para entrenar.
- `apps/Sacha-Aponte/modelo/placsp_sync.py` prepara upsert incremental, avance de cursor y tombstones. Requiere una clave de servidor en entorno y un cursor previamente inicializado; ninguna variable de Supabase está disponible y no se ejecutó.
- No se importaron datos ni se entrenó un modelo PLACSP. El modelo actual se conserva como respaldo.
- La Vercel publicada sigue siendo conceptual, sin consulta Supabase. `/predict` en Render respondió HTTP 200; `/health` y `/info` agotaron el tiempo de espera en la comprobación actual. MCP sin token devuelve 401; no se verificó la sesión autenticada publicada ni las herramientas nuevas.
- La API, la interfaz y el MCP existentes no se han adaptado ni desplegado como parte de esta preparación.
