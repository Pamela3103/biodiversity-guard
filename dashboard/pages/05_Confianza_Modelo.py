
import json
from pathlib import Path

import streamlit as st
import plotly.graph_objects as go

from components.header import render_header


# ============================================================
# CONFIGURACIÓN GENERAL
# ============================================================

VERDE_OSCURO = "#174638"
VERDE = "#26734D"
VERDE_CLARO = "#8CB99A"
VERDE_SUAVE = "#DCEBE1"
COLOR_TEXTO = "#34443B"

# Ruta al archivo de métricas oficiales.
# Estructura esperada:
# biodiversity-guard/
# ├── models/final/metricas_finales.json
# └── dashboard/pages/05_Confianza_Modelo.py

RUTA_PROYECTO = Path(__file__).resolve().parents[2]
RUTA_METRICAS = RUTA_PROYECTO / "models" / "final" / "metricas_finales.json"


# ============================================================
# CARGA DE MÉTRICAS OFICIALES
# ============================================================

@st.cache_data
def cargar_metricas():
    with open(RUTA_METRICAS, "r", encoding="utf-8") as archivo:
        return json.load(archivo)


try:
    metricas = cargar_metricas()
    metricas_disponibles = True

except (FileNotFoundError, json.JSONDecodeError, OSError):
    metricas = {}
    metricas_disponibles = False


# ============================================================
# ENCABEZADO
# ============================================================

render_header(
    "Confianza y desempeño de los modelos",
    "Conoce cómo fueron evaluados los modelos de predicción de pérdida "
    "forestal y clasificación del nivel de riesgo, así como sus "
    "principales resultados y limitaciones."
)

st.info(
    "**Evaluación oficial de los modelos:** los resultados presentados "
    "corresponden al conjunto de prueba de 2023, un periodo que no fue "
    "utilizado durante el entrenamiento. Estas métricas son fijas y no "
    "cambian al cargar nuevos archivos para generar predicciones."
)


# ============================================================
# 01. FRENTE 1 - REGRESIÓN (RANDOM FOREST)
# ============================================================

st.subheader("Frente 1 · Regresión (Random Forest)")

st.caption(
    "Estima la cantidad de hectáreas de pérdida de bosque para el "
    "siguiente mes. Su desempeño se evalúa mediante el error de las "
    "predicciones y la capacidad de explicar la variabilidad "
    "de los valores observados."
)

f1m = metricas.get("F1_regresion", {})

if not f1m:
    st.warning(
        "No se pudieron cargar las métricas de Random Forest. "
        "Verifica la ruta del archivo metricas_finales.json."
    )

else:
    c1, c2, c3 = st.columns(3)

    c1.metric(
        "MAE",
        f"{f1m['MAE']:.2f} ha",
        help=(
            "Error Absoluto Medio: representa cuánto se desvía "
            "en promedio la predicción respecto al valor real. "
            "Un valor menor indica menor error."
        )
    )

    c2.metric(
        "RMSE",
        f"{f1m['RMSE']:.2f} ha",
        help=(
            "Raíz del Error Cuadrático Medio: mide el error de "
            "predicción y penaliza más los errores de mayor magnitud. "
            "Un valor menor es mejor."
        )
    )

    c3.metric(
        "R²",
        f"{f1m['R2']:.2f}",
        help=(
            "Coeficiente de determinación: indica qué proporción "
            "de la variabilidad de los valores observados explica "
            "el modelo en el conjunto de prueba."
        )
    )

st.info(
    "**Interpretación:** Random Forest obtuvo un MAE de aproximadamente "
    "4.16 hectáreas. Sin embargo, el R² de 0.56 indica que todavía existe "
    "variabilidad que el modelo no logra explicar."
)


# ============================================================
# 02. FRENTE 2 - CLASIFICACIÓN (CATBOOST)
# ============================================================

st.divider()

st.subheader("Frente 2 · Clasificación (CatBoost)")

st.caption(
    "Clasifica el nivel de riesgo de incursión ilegal en cuatro "
    "categorías: BAJO, MODERADO, ALTO y CRÍTICO."
)

f2m = metricas.get("F2_clasificacion", {})

if not f2m:
    st.warning(
        "No se pudieron cargar las métricas de CatBoost. "
        "Verifica la ruta del archivo metricas_finales.json."
    )

else:
    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Accuracy",
        f"{f2m['Accuracy']:.1%}",
        help=(
            "Proporción de clasificaciones correctas respecto "
            "al total de observaciones evaluadas."
        )
    )

    c2.metric(
        "Exactitud balanceada",
        f"{f2m['Balanced_Accuracy']:.1%}",
        help=(
            "Promedio del recall de las cuatro clases. Permite "
            "evaluar el desempeño considerando también las "
            "categorías con menos observaciones."
        )
    )

    c3.metric(
        "F1 macro",
        f"{f2m['F1_Macro']:.1%}",
        help=(
            "Promedio del F1-score de cada clase, otorgando "
            "el mismo peso a BAJO, MODERADO, ALTO y CRÍTICO."
        )
    )

st.info(
    "**Interpretación:** CatBoost obtuvo un desempeño general favorable "
    "y destacó en la identificación de los casos de mayor riesgo, "
    "especialmente la categoría CRÍTICO."
)


# ============================================================
# 03. MATRIZ DE CONFUSIÓN - PRUEBA 2023
# ============================================================

st.divider()

st.subheader("Matriz de confusión")

st.caption(
    "Permite examinar los aciertos y errores de CatBoost al clasificar "
    "los niveles de riesgo en el conjunto de prueba independiente de 2023."
)

# Valores obtenidos de las pruebas realizadas en Colab.
# Corresponden a las 240 observaciones del conjunto de prueba.

matriz = [
    [6, 1, 0, 0],
    [10, 76, 2, 0],
    [0, 3, 67, 1],
    [0, 0, 0, 74]
]

niveles = [
    "BAJO",
    "MODERADO",
    "ALTO",
    "CRÍTICO"
]

fig = go.Figure(
    data=go.Heatmap(
        z=matriz,
        x=niveles,
        y=niveles,
        colorscale=[
            [0.0, "#F1F6F2"],
            [0.25, "#DCEBE1"],
            [0.50, "#A8CDB5"],
            [0.75, "#55916D"],
            [1.0, "#174638"]
        ],
        showscale=True,
        colorbar=dict(
            title="Registros"
        ),
        hovertemplate=(
            "Riesgo real: %{y}<br>"
            "Riesgo estimado: %{x}<br>"
            "Registros: %{z}"
            "<extra></extra>"
        )
    )
)

# Mostrar los valores dentro de cada celda.

valor_maximo = max(max(fila) for fila in matriz)

for i, nivel_real in enumerate(niveles):

    for j, nivel_estimado in enumerate(niveles):

        valor = matriz[i][j]

        fig.add_annotation(
            x=nivel_estimado,
            y=nivel_real,
            text=str(valor),
            showarrow=False,
            font=dict(
                color=(
                    "white"
                    if valor > valor_maximo * 0.55
                    else "#173D32"
                ),
                size=13
            )
        )

fig.update_layout(
    height=440,
    margin=dict(
        l=20,
        r=20,
        t=20,
        b=20
    ),
    plot_bgcolor="white",
    paper_bgcolor="white",
    font=dict(
        color=COLOR_TEXTO
    ),
    xaxis=dict(
        title="Riesgo estimado",
        side="bottom"
    ),
    yaxis=dict(
        title="Riesgo real",
        autorange="reversed"
    )
)

st.plotly_chart(
    fig,
    use_container_width=True
)

st.caption(
    "La matriz corresponde a las 240 observaciones del conjunto de "
    "prueba de 2023. Los valores de la diagonal representan "
    "clasificaciones correctas; los valores fuera de ella "
    "corresponden a errores."
)

st.info(
    "**Interpretación:** CatBoost identificó correctamente los 74 "
    "registros CRÍTICOS, alcanzando un recall del 100 % para esta "
    "categoría. También clasificó correctamente 67 de los 71 registros "
    "ALTO y 76 de los 88 MODERADO. Las principales confusiones "
    "se presentan entre MODERADO y BAJO."
)


# ============================================================
# 04. EXPLICACIÓN DE LOS MODELOS
# ============================================================

st.divider()

with st.expander("¿Cómo funcionan los modelos?"):

    st.markdown(
        """
        **Frente 1 - Random Forest**

        Utiliza un conjunto de árboles de decisión para estimar
        las hectáreas de pérdida forestal del siguiente mes.
        Considera la deforestación reciente, la estacionalidad
        y las variables del entorno.

        **Frente 2 - CatBoost**

        Es un algoritmo de clasificación basado en árboles
        de decisión que estima el nivel de riesgo de cada
        registro. Se utilizó SMOTENC durante el entrenamiento
        para abordar el desbalance de las clases.

        **Validación temporal**

        Los datos de 2019 a 2022 se utilizaron para el desarrollo
        y ajuste de los modelos, mientras que 2023 se reservó
        como conjunto de prueba final, con 240 observaciones.
        Esto permite evaluar su comportamiento en un periodo
        posterior al utilizado durante el entrenamiento.
        """
    )


# ============================================================
# 05. LIMITACIONES Y CONSIDERACIONES
# ============================================================

with st.expander("Limitaciones y consideraciones"):

    st.markdown(
        """
        **Random Forest - Frente 1**

        - Presenta dificultades para estimar pérdidas forestales
          elevadas, especialmente durante la temporada seca.
        - En el análisis de 32 casos de pérdida elevada durante
          la temporada seca, el modelo subestimó los valores
          observados.
        - Por ello, una predicción baja no debe interpretarse
          como evidencia de que un área esté libre de amenazas.

        **CatBoost - Frente 2**

        - La clase BAJO cuenta con pocos registros en el conjunto
          de prueba, por lo que sus resultados deben interpretarse
          con cautela.
        - Aunque identifica correctamente los casos CRÍTICOS,
          todavía existen confusiones entre las categorías
          MODERADO y BAJO.
        - Los resultados también dependen de las variables
          disponibles y de la distribución de las clases.

        **Consideraciones generales**

        - Los resultados corresponden a una evaluación
          experimental con datos históricos.
        - Las predicciones son herramientas de apoyo para
          priorizar el monitoreo y no reemplazan la verificación
          en campo.
        - Se requiere evaluar los modelos con periodos
          posteriores para comprobar su capacidad de generalización.
        """
    )
