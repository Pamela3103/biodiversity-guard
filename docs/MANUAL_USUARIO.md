# Manual de usuario — Biodiversity Guard

Monitoreo y predicción de deforestación en Áreas Naturales Protegidas (ANP) del Perú.

Este manual está dirigido a usuarios no programadores (por ejemplo analistas,
docentes o personal de gestión). Explica qué hace el dashboard, cómo recorrer
cada una de sus secciones, cómo interpretar las alertas y cómo subir tus propios
datos y descargar reportes.

---

## 1. Qué es Biodiversity Guard y para qué sirve

Biodiversity Guard es un tablero web que reúne, en un solo lugar, el monitoreo y
la predicción de la deforestación en un conjunto de Áreas Naturales Protegidas
(ANP) del Perú. A partir del histórico de pérdida forestal y de dos modelos de
Machine Learning, el tablero estima cuántas hectáreas se prevé perder cada mes en
cada ANP y clasifica su nivel de riesgo, para que quien gestiona el territorio
pueda identificar rápidamente qué áreas requieren atención y actuar a tiempo.

---

## 2. Cómo acceder y requisitos

- **Dashboard (producción):** https://dashboard-production-98aa0e6e.up.railway.app
- **API (documentación interactiva):** https://api-production-21512ca8.up.railway.app/docs

El único requisito es un navegador web (computadora, tablet o teléfono). No hace
falta instalar nada, ni crear una cuenta, ni tener conocimientos técnicos. Al
abrir el enlace del dashboard verás a la izquierda una **barra lateral** con la
fuente de datos y la navegación entre secciones, y a la derecha el contenido de
la sección activa.

### Cómo están organizados los datos y el sistema

El dashboard forma parte de una arquitectura de tres piezas conectadas:

```
Dashboard (Streamlit)  ->  API (FastAPI)  ->  Base de datos (PostgreSQL)
```

Todo está desplegado en la plataforma Railway. El dashboard lee los datos **en
vivo** desde la API; si en algún momento la API no responde, el tablero recurre
automáticamente a un CSV local de respaldo, de modo que nunca se queda sin
mostrar información.

Los datos que verás por defecto corresponden a:

- **Monitoreo:** 20 ANP a lo largo de los 12 meses de 2023 (240 registros).
- **Histórico maestro:** series mensuales de 2019 a 2023 (deforestación,
  actividades ilegales y variables ambientales), usadas para los indicadores y
  para recalcular los umbrales de alerta.

---

## 3. Recorrido por cada sección del dashboard

La navegación está en la barra lateral, bajo el título "Secciones". El tablero
tiene nueve secciones:

### 01 · Inicio

Panorama general del tablero. Muestra cuatro indicadores de cabecera: cuántas ANP
se están monitoreando (sobre el total del histórico), la deforestación histórica
acumulada en todo el periodo disponible, la pérdida prevista para el último mes
evaluado y cuántas ANP requieren atención (tienen alguna alerta). Debajo incluye
un gráfico con la distribución de niveles de riesgo estimado del último mes y
otro con la deforestación mensual total a lo largo del histórico.

### 02 · Mapa y monitoreo

Mapa del Perú con cada ANP ubicada en su centroide. El **color** de cada punto
indica su nivel de riesgo en el último mes evaluado y el **tamaño** refleja la
deforestación reciente. Las ANP sin monitoreo 2023 aparecen en gris. Al pasar el
cursor sobre un punto se ven sus datos (código, coordenadas, deforestación y
confianza de la coordenada). Más abajo puedes **seleccionar una ANP** para ver su
historial mensual: pérdida observada, pérdida prevista y umbral de alerta, con los
meses de alerta marcados con un rombo.

### 03 · ¿Qué hacer?

Prioridades de atención para el último mes evaluado. Muestra cuántas ANP están en
riesgo crítico, cuántas presentan a la vez riesgo crítico y pérdida sobre su
umbral (doble señal), y la pérdida prevista total del mes. A continuación entrega
una lista priorizada de **orientaciones de seguimiento** (una recomendación de
acción por cada ANP con alerta) y un **ranking de pérdida prevista**, donde cada
barra se compara contra el umbral de alerta de su ANP.

### 04 · Indicadores

Exploración del histórico 2019–2023. Un filtro permite acotar a una o varias ANP.
La sección se organiza en cuatro pestañas:

- **Evolución de deforestación:** hectáreas deforestadas por mes y número de
  eventos detectados.
- **Actividades ilegales:** hectáreas afectadas por tipo de actividad
  (agricultura, infraestructura, minería ilegal, tala ilegal) a lo largo del
  tiempo.
- **Variables ambientales:** promedio mensual de temperatura, humedad relativa o
  precipitación.
- **Comparación entre ANP:** ranking de las ANP según deforestación, actividad
  ilegal o número de eventos.

### 05 · Confianza del modelo

Qué tan fiables son las predicciones. Presenta las métricas de los dos modelos,
evaluadas sobre 2023 (año que el modelo no vio al entrenar):

- **Frente 1 · Regresión (Random Forest):** estima las hectáreas de pérdida. Se
  mide con MAE (error absoluto medio), RMSE y R².
- **Frente 2 · Clasificación (CatBoost):** clasifica el nivel de riesgo. Se mide
  con accuracy, exactitud balanceada, F1 macro y el recall de la clase CRÍTICO.

Incluye además una matriz de confusión (riesgo real frente a riesgo estimado) y
dos paneles desplegables que explican cómo funcionan los modelos y cuáles son sus
limitaciones.

### 06 · Datos y carga

Indica de dónde provienen los datos que estás viendo (fuente activa, número de
registros y de ANP) y permite **subir tu propio CSV de monitoreo** desde la barra
lateral. Explica cómo se recalcula el umbral de alerta en vivo, qué validaciones
aplica el sistema a cualquier archivo, muestra una vista previa de las primeras
filas y lleva un historial de las cargas realizadas durante la sesión. (Ver el
apartado 5 de este manual para el detalle de la carga de CSV.)

### 07 · Reportes

Descarga de información en formato CSV. (Ver el apartado 6 de este manual.)

### 08 · Ayuda y detalle técnico

Guía de uso rápida, glosario de términos, descripción de la arquitectura y las
fuentes de datos, y una tabla con las versiones de los modelos y su métrica
principal. Cada bloque se abre como panel desplegable.

### 09 · Estado del sistema

Verificación **en vivo** de la infraestructura. Comprueba en tiempo real la
conexión con la API y la base de datos, el inventario de tablas (número de filas
por tabla y vista), la integridad de los datos de monitoreo en uso, que los
modelos estén cargados y que las coordenadas de las ANP sean válidas. Cada
chequeo se muestra como una tarjeta en verde ("OK") o en rojo ("REVISAR"), y al
final aparece un resumen global con cuántas verificaciones resultaron correctas.

---

## 4. Cómo interpretar las alertas y el umbral

### El umbral de alerta

Para cada ANP, el **umbral de alerta** representa cuánta pérdida forestal mensual
es "normal" según su propia historia. Se calcula por ANP y por **temporada**:

- **Temporada seca:** meses de mayo a octubre.
- **Temporada lluviosa:** el resto del año.

El umbral es el **percentil 75** de la pérdida forestal mensual histórica de esa
ANP en esa temporada. Dicho en palabras simples: es un nivel de pérdida alto
dentro de lo que esa ANP suele registrar; superarlo indica que lo previsto se
sale de su patrón habitual. El umbral **se recalcula en vivo** cada vez que se
cargan datos; no es un número fijo del archivo.

Si una combinación de ANP y temporada tiene **poco histórico** (menos de 12
meses), su umbral se calcula igual pero queda marcado como **"poco confiable"**,
porque se apoya en pocos datos. El detalle metodológico completo está en
[`docs/UMBRAL_ALERTA.md`](UMBRAL_ALERTA.md).

### Las dos señales de alerta

Una fila (una ANP en un mes) puede disparar dos tipos de señal:

- **Alerta de deforestación:** la pérdida prevista por el modelo **supera el
  umbral** de esa ANP y temporada.
- **Riesgo crítico:** el modelo de clasificación califica la ANP como **CRÍTICO**.

El campo **TIPO_ALERTA** combina ambas señales en cuatro posibles valores:

| Tipo de alerta | Qué significa |
|---|---|
| Ambas alertas | Riesgo crítico **y** pérdida prevista sobre el umbral. Máxima prioridad. |
| Riesgo crítico estimado | El modelo clasifica la ANP como CRÍTICO, aunque la pérdida prevista no supere el umbral. |
| Pérdida prevista sobre el umbral | La pérdida prevista supera el umbral, sin clasificación de riesgo crítico. |
| Sin alerta | Ninguna de las dos señales se activa. |

### Los niveles de riesgo

El modelo de clasificación asigna a cada ANP uno de cuatro niveles:

| Nivel de riesgo | Interpretación |
|---|---|
| BAJO | Situación estable; sin señales de preocupación. |
| MODERADO | Requiere seguimiento de rutina. |
| ALTO | Amerita vigilancia reforzada. |
| CRÍTICO | Máxima atención; posible alerta de riesgo crítico. |

> Una alerta orienta la revisión, no la reemplaza. Su ausencia no descarta por sí
> sola una pérdida inusual: conviene siempre contrastar con el trabajo de campo.

---

## 5. Cómo subir tu propio CSV

Puedes reemplazar los datos de ejemplo por tus propios datos de monitoreo. En la
**barra lateral**, bajo "Fuente de datos", usa el control **"Subir un CSV de
monitoreo"** y selecciona tu archivo. Si no subes nada, el tablero usa los datos
de ejemplo de 2023 (o los datos en vivo de la API).

### Columnas mínimas obligatorias

El archivo debe incluir, como mínimo, estas columnas:

| Columna | Qué contiene |
|---|---|
| `ANP_CODI` | Código identificador de la ANP. |
| `ANP` | Nombre de la ANP. |
| `MES_EVALUADO` | Mes evaluado, en formato `YYYY-MM` (por ejemplo `2023-07`). |
| `PERDIDA_OBSERVADA_HA` | Hectáreas de pérdida realmente observadas. |
| `PREDICCION_HA` | Hectáreas de pérdida previstas por el modelo. |
| `RIESGO_ESTIMADO` | Nivel de riesgo estimado por el modelo: `BAJO`, `MODERADO`, `ALTO` o `CRÍTICO`. |
| `NIVEL_RIESGO` | Nivel de riesgo real/de referencia, con los mismos valores. |

### Qué se recalcula solo (columnas no obligatorias)

Las columnas de **umbral** (`UMBRAL_ALERTA_HA`), **exceso** (`EXCESO_HA`) y
**tipo de alerta** (`TIPO_ALERTA`) **no son obligatorias**. El sistema las
recalcula solo, en vivo, a partir del histórico. Si tu archivo las incluye, se
validan y se aprovechan; si no, no pasa nada: el tablero las genera. Así puedes
subir datos crudos sin tener que precalcular nada.

En la barra lateral puedes además elegir la **ventana de histórico** con la que
se recalcula el umbral:

- **Todo el histórico (recomendado):** reproduce los umbrales validados del
  proyecto. Es la opción por defecto.
- **Últimos 36 meses** y **Últimos 24 meses:** ventanas móviles que hacen que el
  umbral se adapte a lo más reciente.

### Validaciones y errores comunes

Antes de usar el archivo, el sistema aplica estos chequeos automáticos:

- Que estén todas las columnas obligatorias.
- Que las fechas y los valores numéricos tengan el formato correcto.
- Que no haya filas vacías ni registros duplicados (misma ANP y mismo mes).
- Que los niveles de riesgo y los tipos de alerta estén dentro del catálogo
  permitido.

Si algo falla, el tablero muestra un mensaje de error y no usa el archivo. Los
mensajes más frecuentes y su significado:

| Mensaje | Qué significa y cómo resolverlo |
|---|---|
| "Faltan columnas obligatorias: ..." | El CSV no trae una o más de las columnas mínimas. Revisa los encabezados (nombres exactos). |
| "El CSV está vacío." | El archivo no tiene filas de datos. |
| "Faltan datos en columnas obligatorias." | Hay celdas vacías en columnas que deben estar completas. |
| "Hay registros duplicados para una misma ANP y mes." | Dos filas repiten la misma combinación de ANP y mes. Deja una sola. |
| "Hay niveles de riesgo desconocidos en ..." | Un valor de riesgo no es `BAJO`, `MODERADO`, `ALTO` ni `CRÍTICO` (cuidado con mayúsculas y la tilde de CRÍTICO). |
| "El CSV contiene tipos de alerta desconocidos." | La columna `TIPO_ALERTA` (si la incluiste) trae un valor que no está en el catálogo. |
| "No se pudo cargar el monitoreo: ..." | El archivo no pudo leerse; revisa su formato o retíralo para volver a los datos de ejemplo. |

Un detalle útil: el histórico de cargas que verás en la sección "Datos y carga"
es **por sesión** (se borra al cerrar el navegador). El guardado permanente
requeriría escribir en la base de datos, y hoy el dashboard solo la lee.

---

## 6. Cómo descargar reportes

En la sección **07 · Reportes** puedes descargar la información en CSV:

- **Informe por ANP:** elige una ANP y descarga su tabla mes a mes (pérdida
  observada y prevista, umbral, exceso, riesgo y tipo de alerta).
- **Resumen general:** una fila por ANP con totales (meses cubiertos, pérdida
  prevista acumulada, meses con alerta y meses en riesgo crítico).
- **Predicciones de los modelos finales:** los archivos crudos de cada modelo,
  tal como salieron del entrenamiento:
  - **Frente 1** — Random Forest de regresión de hectáreas.
  - **Frente 2** — CatBoost de clasificación de riesgo.

Los archivos se descargan con codificación compatible con Excel. Pulsa el botón
de descarga correspondiente y el archivo se guardará en tu equipo.

---

## 7. Preguntas frecuentes

**¿Los datos están en vivo?**
Sí. El dashboard lee los datos en tiempo real desde la API (FastAPI) conectada a
la base de datos PostgreSQL en Railway. Si la API no responde en un momento dado,
el tablero usa automáticamente un CSV local de respaldo para no interrumpir el
servicio. La sección "Estado del sistema" indica cuál es la fuente activa en ese
instante.

**¿Qué pasa si subo pocos datos?**
El tablero los usa igual, pero el umbral de alerta de cada ANP y temporada que no
alcance 12 meses de histórico se marca como "poco confiable". Con poco histórico,
los umbrales son menos estables; se recomienda interpretar esas alertas con
cautela.

**¿Puedo cambiar el umbral?**
No se fija un número a mano, pero sí puedes elegir la **ventana de histórico** con
la que se recalcula, desde la barra lateral: "Todo el histórico" (recomendado,
reproduce los valores validados), "Últimos 36 meses" o "Últimos 24 meses". Las
ventanas móviles hacen que el umbral se adapte a los meses más recientes.

**¿Qué hago si una sección sale en rojo (en "Estado del sistema")?**
Cada tarjeta en rojo indica dónde revisar. Primero recarga la página: la
verificación se ejecuta en vivo cada vez que abres o recargas la sección, y un
fallo puntual (por ejemplo, la API despertando de reposo) suele resolverse solo.
Si persiste, el mensaje de cada tarjeta señala el componente afectado (API, base
de datos, integridad de datos, modelos o coordenadas) para orientar la revisión.
Aun si la API está caída, el dashboard sigue funcionando con el CSV de respaldo.

**¿Necesito instalar algo o crear una cuenta?**
No. Basta con abrir el enlace del dashboard en un navegador. No se requiere
instalación ni registro.
