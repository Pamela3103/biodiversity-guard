# Despliegue en Railway (optimizado para costo)

Railway aloja el proyecto **ya entrenado**: base de datos, API y (opcionalmente)
dashboard. **Railway no entrena ni recalcula nada** — eso se hace en local
(`src/`, `notebooks/`). En Railway solo se instalan dependencias de servir.

## Cómo factura Railway (y cómo lo minimizamos)

Railway cobra **uso real por minuto**: **RAM ≈ $10/GB/mes** y **CPU ≈
$20/vCPU/mes**. El plan Hobby ($5/mes) incluye los primeros $5 de uso. Lo caro es
tener servicios **encendidos 24/7**, aunque nadie los use.

Palancas aplicadas en este repositorio:

1. **Serverless (dormir al estar ocioso).** Actívalo en cada servicio web
   (*Settings → Serverless*). Duerme tras ~5–10 min sin tráfico y **no cobra
   cómputo mientras duerme**; despierta solo al recibir una petición (arranque en
   frío de pocos segundos, aceptable para una demo).
2. **API que sí puede dormir.** `api/main.py` usa `NullPool`: no deja conexiones
   a la BD abiertas entre peticiones. Una conexión abierta mantendría el servicio
   despierto (y facturando); con `NullPool` puede dormir de verdad.
3. **Servicios livianos.** La API usa `api/requirements.txt` (sin Streamlit ni
   scikit-learn) y el dashboard su `requirements.txt` propio. Menos RAM = menos
   factura y arranque más rápido.
4. **Right-size.** Deja los límites de recursos bajos; esta app usa datos
   pequeños. Revisa *Metrics* y ajusta.
5. **Límite de uso.** En *Project → Settings → Usage Limits* pon un tope (p. ej.
   $5) y una alerta, para no llevarte sorpresas.

> **Clave en este montaje (todo en Railway):** el dashboard (Streamlit + Plotly)
> es el servicio más pesado, y aquí también corre en Railway, así que **activar
> Serverless en el dashboard es lo que más baja la factura**. Dormido no cobra
> cómputo; despierta en segundos cuando alguien abre la demo. Con los tres
> servicios en serverless y datos pequeños, el uso real suele caber en el crédito
> de $5/mes del plan Hobby.

## 1. Base de datos (Railway)

1. En [railway.app](https://railway.app): **New Project**.
2. **+ New → Database → Add PostgreSQL**. Railway expone `DATABASE_URL`.
3. Carga el esquema y los datos **desde tu PC** (Railway no lo hace):
   ```bash
   export DATABASE_URL="postgresql://postgres:...@...rlwy.net:PUERTO/railway"
   psql "$DATABASE_URL" -f database/schema.sql
   psql "$DATABASE_URL" -f database/views.sql
   # database/policies.sql es SOLO para Supabase (RLS); en Railway NO se usa.
   python src/cargar_bd.py --dry-run   # valida el mapeo sin tocar la base
   python src/cargar_bd.py --reset     # carga de verdad
   ```

## 2. Servicio de la API (FastAPI) en Railway

1. **+ New → GitHub Repo** → este repositorio.
2. *Settings* del servicio:
   - **Root Directory:** `api`  (así instala solo `api/requirements.txt`).
   - **Start Command:** `uvicorn main:app --host 0.0.0.0 --port $PORT`
   - **Variables:** `DATABASE_URL` (referencia la del Postgres) y `CORS_ORIGINS`
     (la URL pública del dashboard, o `*` para pruebas).
   - **Serverless:** actívalo.
3. *Networking* → genera dominio público. Verifica en `/` que diga
   `"Conectada a Railway (PostgreSQL)"` y abre `/docs`.

## 3. Servicio del Dashboard (Streamlit) en Railway

- **+ New → GitHub Repo** (mismo repo, tercer servicio).
- *Settings*: **Root Directory:** *(vacío = raíz)* para que el dashboard vea
  `data/` y `models/`. Usa el `requirements.txt` de la raíz.
- **Start Command:**
  `streamlit run dashboard/app.py --server.port $PORT --server.address 0.0.0.0 --server.headless true`
- **Serverless:** **actívalo** (es el servicio más pesado; aquí está el mayor
  ahorro). Lee los CSV ya calculados; funciona aunque la BD esté vacía.
- *Networking* → genera dominio público. Esa URL es la que pones en
  `CORS_ORIGINS` del servicio de la API.

> **Alternativa para gastar $0 en el dashboard:** si algún día quieres sacarlo de
> la factura, se puede desplegar gratis en
> [Streamlit Community Cloud](https://share.streamlit.io) (*New app* → este repo,
> **Main file path:** `dashboard/app.py`) y dejar en Railway solo API + Postgres.
> No es necesario para este montaje; queda como opción.

## Notas

- Actualizar predicciones/modelos: se reentrena en local
  (`python src/entrenar_modelos_finales.py`), se regenera el CSV
  (`python src/generar_datos_dashboard.py`), se recarga la BD
  (`python src/cargar_bd.py --reset`) y se hace push; Railway redepliega solo.
- `DATABASE_URL` y credenciales van en variables de entorno, nunca en el repo.
