# Despliegue en Railway

Railway aloja el proyecto **ya entrenado**: la base de datos, la API y el
dashboard. **Railway no entrena ni recalcula nada** — el entrenamiento y la
preparación de datos se hacen en local (ver `src/` y `notebooks/`). En Railway
solo se instalan las dependencias de `requirements.txt` (servir), nunca las de
entrenamiento (`src/requirements.txt`).

Arquitectura en Railway (3 servicios en un mismo proyecto):

```
PostgreSQL (plugin de Railway)  ──  DATABASE_URL
        │
        ├── Servicio "api"        FastAPI  (consulta la base)
        └── Servicio "dashboard"  Streamlit (lee los CSV ya calculados)
```

## 1. Crear el proyecto y la base de datos

1. En [railway.app](https://railway.app) crea un **New Project**.
2. **+ New → Database → Add PostgreSQL**. Railway crea la base y expone la
   variable `DATABASE_URL` dentro del proyecto.

## 2. Cargar el esquema y los datos (desde tu PC)

La base nace vacía. Se llena **en local** apuntando a Railway:

1. Copia la `DATABASE_URL` pública del servicio Postgres (pestaña *Variables* o
   *Connect* del plugin; usa la URL con host `...rlwy.net`).
2. Crea las tablas y la vista (con `psql` o cualquier cliente SQL):
   ```bash
   psql "$DATABASE_URL" -f database/schema.sql
   psql "$DATABASE_URL" -f database/views.sql
   # database/policies.sql es SOLO para Supabase (RLS); en Railway NO se usa.
   ```
3. Carga los datos ya generados:
   ```bash
   export DATABASE_URL="postgresql://postgres:...@...rlwy.net:PUERTO/railway"
   python src/cargar_bd.py --dry-run   # valida el mapeo sin tocar la base
   python src/cargar_bd.py --reset     # carga de verdad (vacía y rellena)
   ```

## 3. Servicio de la API (FastAPI)

1. **+ New → GitHub Repo** → este repositorio.
2. En *Settings* del servicio:
   - **Start Command:**
     ```
     uvicorn main:app --app-dir api --host 0.0.0.0 --port $PORT
     ```
   - **Variables:**
     - `DATABASE_URL` → referencia la del Postgres (*Add Reference*).
     - `CORS_ORIGINS` → la URL pública del dashboard (o `*` para pruebas).
3. En *Settings → Networking* genera un dominio público.
4. Verifica: `https://<api>.up.railway.app/` debe responder
   `"base_de_datos": "Conectada a Railway (PostgreSQL)"`, y `/docs` abre la
   documentación interactiva.

## 4. Servicio del dashboard (Streamlit)

1. **+ New → GitHub Repo** → el mismo repositorio (segundo servicio).
2. En *Settings* del servicio:
   - **Start Command:**
     ```
     streamlit run dashboard/app.py --server.port $PORT --server.address 0.0.0.0 --server.headless true
     ```
3. Genera un dominio público. El dashboard lee los CSV ya calculados
   (`dashboard/datos_dashboard.csv`, el dataset maestro y las predicciones del
   repositorio), así que funciona aunque la base aún no esté cargada.

## Notas

- Ambos servicios usan el mismo `requirements.txt` de la raíz (solo servir) y
  `.python-version` (3.12). No se instala `catboost` ni `scikit-learn` para
  entrenar: el dashboard usa `scikit-learn` solo para calcular métricas de
  gráficos, no para entrenar.
- Para actualizar predicciones o modelos: se reentrena en local
  (`python src/entrenar_modelos_finales.py`), se regenera el CSV del dashboard
  (`python src/generar_datos_dashboard.py`), se recargan los datos
  (`python src/cargar_bd.py --reset`) y se hace push; Railway redepliega solo.
- `DATABASE_URL` y cualquier credencial van en variables de entorno de Railway,
  nunca en el repositorio.
