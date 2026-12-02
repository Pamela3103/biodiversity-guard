
import streamlit as st

from components.header import render_header


# ============================================================
# PALETA INSTITUCIONAL
# ============================================================

VERDE_OSCURO = "#174638"
VERDE = "#26734D"
VERDE_CLARO = "#8CB99A"
FONDO_VERDE = "#EEF4F0"
GRIS = "#64736B"


# ============================================================
# ESTILOS
# ============================================================

st.markdown(
    f"""
    <style>
    .help-intro {{
        color: {GRIS};
        font-size: 0.92rem;
        line-height: 1.6;
        margin-bottom: 1.2rem;
    }}

    .help-section {{
        background: {FONDO_VERDE};
        border-left: 4px solid {VERDE};
        border-radius: 8px;
        padding: 13px 16px;
        margin: 12px 0;
    }}

    .help-section strong {{
        color: {VERDE_OSCURO};
    }}

    .architecture-card {{
        background: {FONDO_VERDE};
        border: 1px solid #DCE8DF;
        border-radius: 10px;
        padding: 15px;
        height: 100%;
    }}

    .architecture-card h4 {{
        color: {VERDE_OSCURO};
        font-size: 1rem;
        margin: 0 0 7px 0;
    }}

    .architecture-card p {{
        color: #52645A;
        font-size: 0.85rem;
        margin: 0;
        line-height: 1.5;
    }}

    .architecture-arrow {{
        text-align: center;
        color: {VERDE};
        font-size: 1.4rem;
        font-weight: bold;
        margin: 5px 0;
    }}

    .model-card {{
        border: 1px solid #DCE8DF;
        border-radius: 10px;
        padding: 16px;
        height: 100%;
    }}

    .model-tag {{
        display: inline-block;
        background: {FONDO_VERDE};
        color: {VERDE_OSCURO};
        padding: 4px 9px;
        border-radius: 5px;
        font-size: 0.75rem;
        font-weight: 600;
        margin-bottom: 9px;
    }}

    .model-card h4 {{
        color: {VERDE_OSCURO};
        margin: 4px 0 9px 0;
    }}

    .model-card p {{
        color: #52645A;
        font-size: 0.87rem;
        line-height: 1.55;
    }}

    .model-result {{
        background: {FONDO_VERDE};
        border-radius: 7px;
        padding: 10px;
        color: {VERDE_OSCURO};
        font-size: 0.85rem;
        margin-top: 10px;
    }}

    .glossary-term {{
        color: {VERDE_OSCURO};
        font-weight: 650;
    }}
    </style>
    """,
    unsafe_allow_html=True
)


# ============================================================
# ENCABEZADO
# ============================================================

render_header(
    "Ayuda y detalle técnico",
    "Conoce cómo utilizar Biodiversity Guard, cómo funciona y qué tecnologías lo hacen posible."
)


st.markdown(
    """
    <p class="help-intro">
        En esta sección encontrarás una guía de las funcionalidades,
        los principales conceptos del monitoreo y una explicación
        de la arquitectura y los modelos predictivos del sistema.
    </p>
    """,
    unsafe_allow_html=True
)


# ============================================================
# 01. GUÍA DE USO
# ============================================================

with st.expander("01. Guía de uso", expanded=True):

    st.markdown(
        """
        **Biodiversity Guard** permite consultar el monitoreo de
        deforestación, identificar situaciones de riesgo y revisar
        los resultados de los modelos predictivos.

        ### Navegación del dashboard

        | Sección | Funcionalidad |
        |---|---|
        | **Inicio** | Presenta una visión general del monitoreo y sus principales resultados. |
        | **Mapa y monitoreo** | Permite localizar las ANP y consultar su situación de riesgo. |
        | **¿Qué hacer?** | Presenta prioridades operativas y orientaciones de seguimiento. |
        | **Indicadores** | Explora la evolución de la deforestación y las variables ambientales. |
        | **Confianza del modelo** | Consulta las métricas de evaluación y las limitaciones de los modelos. |
        | **Datos y carga** | Valida e incorpora nuevos registros mediante archivos CSV. |
        | **Reportes** | Consulta información por ANP y descarga datos históricos y predicciones. |
        | **Ayuda y detalle técnico** | Explica el funcionamiento y los componentes del sistema. |

        ### Recomendaciones de uso

        - Selecciona el ANP que deseas consultar cuando la sección lo permita.
        - Considera el periodo de los datos antes de interpretar los resultados.
        - Revisa tanto la deforestación estimada como el nivel de riesgo.
        - Utiliza las prioridades operativas como apoyo para orientar el seguimiento.
        - Verifica los resultados de validación antes de confirmar una nueva carga de datos.
        """
    )


# ============================================================
# 02. GLOSARIO
# ============================================================

with st.expander("02. Glosario"):

    st.markdown(
        """
        ### Conceptos ambientales

        - **ANP:** Área Natural Protegida.
        - **Deforestación observada:** superficie de pérdida de cobertura forestal registrada en un periodo.
        - **Deforestación estimada:** superficie de deforestación calculada por el modelo predictivo.
        - **Actividades ilegales:** actividades como minería o tala ilegal que pueden estar asociadas a la pérdida de cobertura forestal.

        ### Conceptos estadísticos

        - **Umbral P75:** percentil 75 de la distribución histórica utilizada como referencia para identificar valores elevados de deforestación.
        - **Supera umbral:** indica si la estimación supera el umbral de referencia establecido.
        - **Variable ambiental:** característica del entorno utilizada para describir o analizar las condiciones de una ANP.

        ### Conceptos de Machine Learning

        - **Modelo predictivo:** algoritmo entrenado con datos históricos para estimar resultados a partir de nuevas observaciones.
        - **Regresión:** tarea que permite predecir valores numéricos, como hectáreas de deforestación.
        - **Clasificación:** tarea que asigna una categoría, como un nivel de riesgo.
        - **Variable de entrada:** característica utilizada por el modelo para generar una predicción.
        - **Variable objetivo:** valor o categoría que el modelo busca predecir.
        """
    )


# ============================================================
# 03. ARQUITECTURA Y FUENTES DE DATOS
# ============================================================

with st.expander("03. Arquitectura y fuentes de datos", expanded=True):

    st.markdown(
        """
        **Biodiversity Guard utiliza una arquitectura cliente-servidor**
        que separa la interfaz de visualización, la lógica de procesamiento
        y el almacenamiento de información.

        Esto permite gestionar los datos, ejecutar los modelos predictivos
        y presentar los resultados desde una plataforma centralizada.
        """
    )

    st.markdown("### Arquitectura general")

    # Primera capa

    st.markdown(
        """
        <div class="architecture-card">
            <h4>01. Fuentes de datos</h4>
            <p>
                Información histórica de deforestación, actividades asociadas
                y variables ambientales de las Áreas Naturales Protegidas.
                Los nuevos registros pueden incorporarse mediante archivos CSV.
            </p>
        </div>
        <div class="architecture-arrow">↓</div>
        <div class="architecture-card">
            <h4>02. Backend — FastAPI</h4>
            <p>
                Recibe las solicitudes del dashboard, valida los archivos
                ingresados, procesa la información y coordina la ejecución
                de los modelos predictivos.
            </p>
        </div>
        <div class="architecture-arrow">↓</div>
        """,
        unsafe_allow_html=True
    )

    # Capa de modelos

    col1, col2 = st.columns(2)

    with col1:

        st.markdown(
            """
            <div class="architecture-card">
                <h4>03. Frente 1 — Random Forest</h4>
                <p>
                    Procesa las variables de entrada y genera
                    estimaciones de hectáreas de deforestación.
                </p>
            </div>
            """,
            unsafe_allow_html=True
        )

    with col2:

        st.markdown(
            """
            <div class="architecture-card">
                <h4>03. Frente 2 — CatBoost</h4>
                <p>
                    Procesa las variables de entrada y genera
                    clasificaciones del nivel de riesgo.
                </p>
            </div>
            """,
            unsafe_allow_html=True
        )

    st.markdown(
        """
        <div class="architecture-arrow">↓</div>
        <div class="architecture-card">
            <h4>04. Base de datos — PostgreSQL / Supabase</h4>
            <p>
                Almacena los registros históricos, la información de las cargas
                y los resultados generados por los modelos. Permite conservar
                el historial de información y consultar los resultados de
                diferentes periodos.
            </p>
        </div>
        <div class="architecture-arrow">↓</div>
        <div class="architecture-card">
            <h4>05. Dashboard — Streamlit</h4>
            <p>
                Consume los servicios de la API y presenta la información
                mediante indicadores, mapas, alertas, tablas y reportes
                para facilitar la interpretación de los resultados.
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.markdown("### ¿Cómo fluye la información?")

    st.markdown(
        """
        1. **Ingreso:** se reciben los registros históricos o un nuevo archivo CSV.
        2. **Validación:** el backend verifica la estructura y consistencia de los datos.
        3. **Almacenamiento:** los registros validados se incorporan a PostgreSQL.
        4. **Predicción:** el backend obtiene las variables necesarias y ejecuta Random Forest y CatBoost.
        5. **Persistencia:** los resultados de los modelos se almacenan para su consulta posterior.
        6. **Visualización:** Streamlit solicita la información a FastAPI y presenta los resultados al usuario.
        """
    )

    st.markdown("### Tecnologías utilizadas")

    tecnologias = [
        ("Streamlit", "Construcción de la interfaz interactiva."),
        ("FastAPI", "Desarrollo de servicios y comunicación entre componentes."),
        ("Python", "Procesamiento de datos y ejecución de modelos."),
        ("PostgreSQL / Supabase", "Almacenamiento y consulta de información."),
        ("Pandas", "Manipulación y transformación de datos."),
        ("Plotly", "Visualización interactiva de resultados."),
        ("Scikit-learn", "Implementación y procesamiento asociado a modelos de Machine Learning."),
        ("CatBoost", "Algoritmo de Gradient Boosting utilizado en el Frente 2.")
    ]

    col_tec1, col_tec2 = st.columns(2)

    for i, (nombre, descripcion) in enumerate(tecnologias):

        columna = col_tec1 if i % 2 == 0 else col_tec2

        with columna:

            st.markdown(
                f"""
                <div class="help-section">
                    <strong>{nombre}</strong><br>
                    <span style="font-size:0.84rem;color:#52645A">
                        {descripcion}
                    </span>
                </div>
                """,
                unsafe_allow_html=True
            )

    st.markdown("### Fuentes de datos")

    st.markdown(
        """
        El sistema trabaja con información histórica mensual de las ANP,
        que incluye variables relacionadas con:

        - Deforestación y pérdida de cobertura forestal.
        - Número de eventos registrados.
        - Actividades asociadas, como agricultura, infraestructura,
          minería ilegal y tala ilegal.
        - Condiciones ambientales, como temperatura, humedad y precipitación.
        - Variables de contexto, como población y distancia a vías de acceso.

        Esta información constituye la base para el análisis y la generación
        de predicciones.
        """
    )


# ============================================================
# 04. MODELOS PREDICTIVOS
# ============================================================

with st.expander("04. Modelos predictivos", expanded=True):

    st.markdown(
        """
        Biodiversity Guard utiliza dos modelos de Machine Learning
        complementarios. Cada uno aborda una tarea diferente para
        proporcionar una perspectiva más completa del monitoreo.
        """
    )

    col_modelo1, col_modelo2 = st.columns(2)

    with col_modelo1:

        st.markdown(
            """
            <div class="model-card">
                <span class="model-tag">FRENTE 1 · REGRESIÓN</span>
                <h4>Random Forest</h4>
                <p>
                    Es un algoritmo basado en múltiples árboles de decisión.
                    Cada árbol genera una estimación y el modelo combina
                    sus resultados para obtener una predicción final.
                </p>
                <p>
                    <strong>¿Por qué se utiliza?</strong><br>
                    Permite modelar relaciones entre distintas variables
                    ambientales y de deforestación, combinando múltiples
                    estimaciones.
                </p>
                <div class="model-result">
                    <strong>¿Qué aporta?</strong><br>
                    Estima la cantidad de hectáreas de deforestación
                    para el periodo objetivo.
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

    with col_modelo2:

        st.markdown(
            """
            <div class="model-card">
                <span class="model-tag">FRENTE 2 · CLASIFICACIÓN</span>
                <h4>CatBoost</h4>
                <p>
                    Es un algoritmo de Gradient Boosting que construye
                    árboles de decisión secuencialmente. Cada nuevo árbol
                    busca corregir los errores de los anteriores.
                </p>
                <p>
                    <strong>¿Por qué se utiliza?</strong><br>
                    Permite construir un modelo de clasificación que
                    identifica patrones en las variables de entrada
                    para asignar categorías de riesgo.
                </p>
                <div class="model-result">
                    <strong>¿Qué aporta?</strong><br>
                    Clasifica las ANP según el nivel de riesgo estimado:
                    bajo, moderado, alto o crítico.
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

    st.markdown("### ¿Cómo se complementan?")

    st.markdown(
        """
        Los dos modelos ofrecen perspectivas diferentes del mismo problema:

        - **Random Forest responde:** ¿cuántas hectáreas de deforestación se estiman?
        - **CatBoost responde:** ¿qué nivel de riesgo presenta la ANP?

        Al integrar ambos resultados, Biodiversity Guard proporciona
        información cuantitativa y una clasificación de riesgo que
        contribuyen a identificar las áreas que requieren mayor atención.
        """
    )


# ============================================================
# NOTA FINAL
# ============================================================

st.divider()

st.caption(
    "Biodiversity Guard es una herramienta de apoyo al monitoreo "
    "ambiental. Las estimaciones y clasificaciones de los modelos "
    "no reemplazan la verificación de campo ni el criterio de los "
    "especialistas."
)
