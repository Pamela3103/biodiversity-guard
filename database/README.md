# Base de datos — Biodiversity Guard

## 1. Descripción

Biodiversity Guard utiliza PostgreSQL alojado en Railway para
almacenar información de las Áreas Naturales Protegidas (ANP),
datos históricos, variables preparadas para los modelos y
predicciones de los dos frentes de Machine Learning.

La API REST desarrollada con FastAPI consulta esta base de datos
mediante SQLAlchemy.

## 2. Estructura

La base contiene seis tablas principales:

| Tabla | Propósito |
|---|---|
| `anp` | Catálogo de Áreas Naturales Protegidas |
| `datos_historicos` | Información histórica de las ANP |
| `datos_frente1` | Variables y objetivo del frente de regresión |
| `datos_frente2` | Variables y etiqueta del frente de clasificación |
| `predicciones_frente1` | Predicciones de pérdida forestal |
| `predicciones_frente2` | Predicciones de nivel de riesgo |

Las tablas de datos y predicciones se relacionan con `anp`
mediante la columna `anp_codi`, que referencia a
`anp.anp_codi`.

Cada tabla, excepto `anp`, utiliza una columna `id` de tipo
INTEGER con secuencia para generar identificadores.

## 3. Vista consolidada

`vista_alertas_dashboard` combina las predicciones de ambos
frentes para una misma ANP y fecha.

Incluye:
- Código, nombre y categoría del ANP.
- Fecha evaluada.
- Hectáreas estimadas por el modelo de regresión.
- Nivel de riesgo estimado por el clasificador.
- Nombre de los modelos utilizados en ambos frentes.

La vista es consultada por el endpoint:

`GET /api/dashboard/alertas`

## 4. Archivos de esta carpeta

| Archivo | Contenido |
|---|---|
| `schema.sql` | Creación de tablas, columnas y relaciones |
| `views.sql` | Creación de `vista_alertas_dashboard` |
| `policies.sql` | Habilitación y documentación de RLS |

## 5. Orden de ejecución

En una base de datos nueva (Railway), ejecutar los scripts en este orden:

1. `schema.sql`
2. `views.sql`

`policies.sql` (RLS) es **específico de Supabase** y **no se usa en Railway**:
allí solo la API se conecta con credenciales plenas, sin roles `anon`.

Los scripts deben ejecutarse en una base PostgreSQL vacía o
después de revisar los objetos existentes. No ejecutar
`schema.sql` sobre la base de producción actual sin una copia
de seguridad y una revisión previa.

## 6. Seguridad y Row Level Security

`policies.sql` documenta el estado heredado de Supabase (RLS habilitado en las
seis tablas, sin políticas para `anon`/`authenticated`). **En Railway no se
aplica:** la base es privada y solo la consulta la API con su `DATABASE_URL`, por
lo que RLS no aporta y se omite.

La conexión de la API debe configurarse mediante una variable
de entorno `DATABASE_URL`. No publicar contraseñas, tokens,
`service_role keys` ni cadenas de conexión con credenciales.

Antes de desplegar en otro entorno, revisar los permisos del
rol de PostgreSQL utilizado por la API y definir las políticas
que correspondan a la arquitectura de seguridad.

## 7. Relación con otros componentes

- **Notebooks:** preparan los datos y generan las predicciones.
- **PostgreSQL en Railway:** almacena los datos históricos, features y predicciones.
- **FastAPI:** expone endpoints para consultar la información.
- **Dashboard:** consume los datos **en vivo** desde FastAPI
  (endpoints `/api/monitoreo` y `/api/maestro`), con respaldo en
  CSV local si la API no responde.
