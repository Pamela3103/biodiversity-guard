# Despliegue en Railway (optimizado para costo)

Railway aloja el proyecto **ya entrenado**: base de datos, API y (opcionalmente)
dashboard. **Railway no entrena ni recalcula nada** — eso se hace en local
(`src/`, `notebooks/`). En Railway solo se instalan dependencias de servir.

## Cómo factura Railway (y cómo lo minimizamos)

Railway cobra **uso real por minuto**: **RAM ≈ $10/GB/mes** y **CPU ≈
$20/vCPU/mes**. El plan Hobby ($5/mes) incluye los primeros $5 de uso. Lo caro es
tener servicios **encendidos 24/7**, aunque nadie los use.

Palancas aplicadas en este repositorio:

1. **Serverless (dormir al estar ocioso).** Útil en la **API** (*Settings →
   Serverless*): duerme sin tráfico y **no cobra cómputo mientras duerme**;
   despierta en segundos al recibir una petición. **En el dashboard se deja
   DESACTIVADO a propósito:** el arranque en frío hacía que el primer ingreso
   saliera en blanco, y la UX manda. Siempre caliente cuesta un poco más, pero
   carga al instante.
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

> **Compromiso UX vs. costo:** el dashboard (Streamlit + Plotly) es el servicio
> más pesado. Priorizamos UX y lo dejamos **siempre encendido** (carga al instante,
> sin pantalla en blanco). Si en algún momento se quiere el **máximo ahorro**, se
> puede activar app-sleep en el dashboard asumiendo un arranque en frío de unos
> segundos en el primer ingreso. La API sí queda en serverless. Con datos pequeños,
> el uso suele caber en el crédito de $5/mes del plan Hobby.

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

## 2. Despliegue de los servicios (vía `railway up`)

El repo es **privado y de Pamela**, y el GitHub App de Railway (cuenta de Robert)
no tiene acceso, así que el **auto-deploy por `git push` no está disponible**. Se
despliega subiendo el código local con el CLI:

```bash
railway link                     # una vez: enlaza esta carpeta al proyecto
railway up --service api
railway up --service dashboard
```

> Para habilitar auto-deploy por push, **Pamela** (dueña del repo) debe instalar el
> Railway GitHub App en su repo y dar acceso. Mientras tanto se usa `railway up`.

La configuración de cada servicio (start command, healthcheck, app-sleep) vive en
Infrastructure-as-Code: `.railway/railway.ts` (local; requiere `npm install railway`
y se aplica con `railway config apply`).

### API (FastAPI)
- **Root Directory:** `api` (instala solo `api/requirements.txt`).
- **Start Command:** `uvicorn main:app --host 0.0.0.0 --port $PORT`
- **Healthcheck:** `/`
- **Variables:** `DATABASE_URL = ${{Postgres.DATABASE_URL}}` (URL **interna**, red
  privada, sin egress) y `CORS_ORIGINS` (dominio público del dashboard).
- Verifica en `/` que diga `"Conectada a Railway (PostgreSQL)"` y abre `/docs`.

### Dashboard (Streamlit)
- **Root Directory:** *(raíz)* para ver `data/` y los CSV ya calculados. Usa el
  `requirements.txt` de la raíz (versiones fijas).
- **Start Command** (los flags son necesarios detrás del proxy de Railway):
  ```
  streamlit run dashboard/app.py --server.port $PORT --server.address 0.0.0.0 \
    --server.headless true --server.enableCORS false \
    --server.enableXsrfProtection false --server.fileWatcherType none \
    --browser.gatherUsageStats false
  ```
- **Healthcheck:** `/_stcore/health` **(imprescindible)**. Sin él, Railway enruta
  tráfico antes de que Streamlit esté listo y el primer ingreso sale **en blanco**
  hasta recargar.
- **App-sleep (serverless): DESACTIVADO** en el dashboard, para que esté siempre
  caliente y cargue al instante (sin arranque en frío). La API sí puede dormir.
- **Networking:** genera dominio público; esa URL va en `CORS_ORIGINS` de la API.

> **Alternativa para gastar $0 en el dashboard:** se puede desplegar gratis en
> [Streamlit Community Cloud](https://share.streamlit.io) (*New app* → este repo,
> **Main file path:** `dashboard/app.py`) y dejar en Railway solo API + Postgres.
> Queda como opción.

## Notas

- Actualizar predicciones/modelos: se reentrena en local
  (`python src/entrenar_modelos_finales.py`), se regenera el CSV
  (`python src/generar_datos_dashboard.py`), se recarga la BD
  (`python src/cargar_bd.py --reset`) y se redepliega con
  `railway up --service dashboard` (y/o `api`).
- `DATABASE_URL` y credenciales van en variables de entorno, nunca en el repo.
