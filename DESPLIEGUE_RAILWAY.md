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

> **Lo más barato (recomendado):** mueve el **dashboard a Streamlit Community
> Cloud (gratis)** y deja en Railway solo **API + PostgreSQL**. El dashboard es
> el servicio más pesado (Streamlit + Plotly); sacarlo de Railway es el mayor
> ahorro. Con la API en serverless y una BD pequeña, lo de Railway suele caber en
> el crédito de $5. Ver "Opción B".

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

## 3. Dashboard

### Opción A — Dashboard también en Railway
- **+ New → GitHub Repo** (mismo repo, segundo servicio).
- *Settings*: **Root Directory:** *(vacío = raíz)* para que el dashboard vea
  `data/` y `models/`. Usa el `requirements.txt` de la raíz.
- **Start Command:**
  `streamlit run dashboard/app.py --server.port $PORT --server.address 0.0.0.0 --server.headless true`
- **Serverless:** actívalo. Lee los CSV ya calculados; funciona aunque la BD esté
  vacía.

### Opción B — Dashboard en Streamlit Community Cloud (gratis, recomendado)
- En [share.streamlit.io](https://share.streamlit.io): *New app* → este repo,
  rama, **Main file path:** `dashboard/app.py`. Usa el `requirements.txt` de la
  raíz. Es gratis; Railway queda solo con API + Postgres (mínima factura).

## Notas

- Actualizar predicciones/modelos: se reentrena en local
  (`python src/entrenar_modelos_finales.py`), se regenera el CSV
  (`python src/generar_datos_dashboard.py`), se recarga la BD
  (`python src/cargar_bd.py --reset`) y se hace push; Railway redepliega solo.
- `DATABASE_URL` y credenciales van en variables de entorno, nunca en el repo.
