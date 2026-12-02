
import streamlit as st
import pandas as pd
from io import BytesIO

from components.header import render_header
from services.api_client import (
    obtener_historico,
    cargar_archivo_csv,
    ejecutar_modelos,
    obtener_cargas
)
from services.data_service import ANP_MODELO


# ============================================================
# CONFIGURACIÓN
# ============================================================

COLUMNAS_CSV = [
    "anp_codi",
    "fecha",
    "area_defo_total",
    "num_eventos",
    "agricultura_ha",
    "infraestructura_ha",
    "mineria_ilegal_ha",
    "tala_ilegal_ha",
    "temp_media",
    "hr_media",
    "precipitacion_mensual",
    "poblacion_cercana",
    "cobertura_bosque_ha",
    "distancia_vias_acceso_km",
    "causa_predominante",
    "pct_bosque_restante",
    "densidad_poblacional_hab_km2",
    "distancia_centro_poblado_km"
]


# ============================================================
# FUNCIONES AUXILIARES
# ============================================================

def obtener_periodos():
    historico = obtener_historico()

    if not historico:
        return None, None

    df = pd.DataFrame(historico)

    if not {"fecha", "anp_codi"}.issubset(df.columns):
        return None, None

    df = df[df["anp_codi"].isin(ANP_MODELO)].copy()
    df["fecha"] = pd.to_datetime(
        df["fecha"],
        errors="coerce"
    )
    df = df.dropna(subset=["fecha"])

    if df.empty:
        return None, None

    ultimo = (
        df["fecha"]
        .dt.to_period("M")
        .max()
    )

    siguiente = ultimo + 1

    return (
        ultimo.to_timestamp(),
        siguiente.to_timestamp()
    )


def crear_plantilla():
    df = pd.DataFrame(columns=COLUMNAS_CSV)

    archivo = BytesIO()
    df.to_csv(
        archivo,
        index=False,
        encoding="utf-8-sig"
    )

    archivo.seek(0)
    return archivo


def mostrar_fecha(fecha):
    return fecha.strftime("%m/%Y")


# ============================================================
# ENCABEZADO
# ============================================================

render_header(
    "Datos y carga",
    "Gestión, incorporación y validación de información."
)


# ============================================================
# 1. ESTADO DE LOS DATOS
# ============================================================

st.subheader("Estado de los datos")

ultimo_periodo, siguiente_periodo = obtener_periodos()

if ultimo_periodo is not None:

    col1, col2 = st.columns(2)

    with col1:
        st.metric(
            "Último periodo registrado",
            mostrar_fecha(ultimo_periodo)
        )

    with col2:
        st.metric(
            "Siguiente periodo permitido",
            mostrar_fecha(siguiente_periodo)
        )

else:
    st.info(
        "No se encontraron registros históricos "
        "para las ANP utilizadas por los modelos."
    )


st.divider()


# ============================================================
# 2. PLANTILLA CSV
# ============================================================

st.subheader("Plantilla de datos")

st.write(
    "Descarga la plantilla y completa los datos "
    "correspondientes a las 20 ANP."
)

with st.expander("Instrucciones para preparar el archivo"):

    st.markdown("""
    - El archivo debe estar en formato CSV.
    - Debe contener las 20 ANP utilizadas por los modelos.
    - Cada ANP debe aparecer una sola vez.
    - Todas las filas deben corresponder al mismo periodo.
    - La fecha debe ser el primer día del mes.
    - Solo se permite cargar el mes siguiente al último periodo registrado.
    - Los nombres de las columnas deben mantenerse sin modificaciones.
    """)

st.download_button(
    label="Descargar plantilla CSV",
    data=crear_plantilla(),
    file_name="plantilla_datos_biodiversity_guard.csv",
    mime="text/csv"
)


st.divider()


# ============================================================
# 3. CARGA Y VALIDACIÓN
# ============================================================

st.subheader("Cargar información")

archivo = st.file_uploader(
    "Selecciona el archivo CSV",
    type=["csv"],
    help="Carga el archivo correspondiente al siguiente periodo."
)

if archivo is not None:

    try:
        df_archivo = pd.read_csv(
            archivo,
            encoding="utf-8-sig"
        )

        st.write("Vista previa del archivo")
        st.dataframe(
            df_archivo.head(10),
            use_container_width=True,
            hide_index=True
        )

        st.caption(
            f"{len(df_archivo)} filas · "
            f"{len(df_archivo.columns)} columnas"
        )

        if st.button(
            "Validar archivo",
            type="secondary",
            use_container_width=True
        ):

            with st.spinner("Validando archivo..."):

                resultado = cargar_archivo_csv(
                    archivo,
                    modo_prueba=True,
                    es_prueba=True
                )

            if resultado and resultado.get("estado") == "validado":

                st.session_state["validacion_csv"] = resultado
                st.session_state["archivo_validado"] = archivo.getvalue()
                st.session_state["nombre_archivo"] = archivo.name

                st.success("El archivo pasó todas las validaciones.")

            else:
                st.session_state.pop("validacion_csv", None)
                st.session_state.pop("archivo_validado", None)

    except Exception as e:
        st.error(f"No se pudo leer el archivo: {e}")


# ============================================================
# 4. RESULTADO DE VALIDACIÓN Y CONFIRMACIÓN
# ============================================================

resultado_validacion = st.session_state.get(
    "validacion_csv"
)

if resultado_validacion:

    st.success(
        resultado_validacion.get(
            "mensaje",
            "Archivo validado correctamente."
        )
    )

    resumen = resultado_validacion.get("resultado", {})

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Registros", resumen.get("filas", 0))

    with col2:
        st.metric("ANP únicas", resumen.get("anp_unicas", 0))

    with col3:
        st.metric("Periodo", resumen.get("fecha", "-"))

    st.write("Distribución de riesgo calculada")

    distribucion = resumen.get("distribucion_riesgo", {})

    if distribucion:
        df_riesgo = pd.DataFrame(
            list(distribucion.items()),
            columns=["Nivel de riesgo", "Cantidad de ANP"]
        )

        st.dataframe(
            df_riesgo,
            use_container_width=True,
            hide_index=True
        )

    st.warning(
        "La validación no ha insertado datos. "
        "Al confirmar, se registrarán los 20 registros "
        "y se ejecutarán los modelos."
    )

    confirmar = st.checkbox(
        "Confirmo que deseo registrar este periodo."
    )

    if st.button(
        "Confirmar carga de datos",
        type="primary",
        disabled=not confirmar,
        use_container_width=True
    ):

        archivo_bytes = st.session_state["archivo_validado"]
        nombre = st.session_state["nombre_archivo"]

        archivo_real = BytesIO(archivo_bytes)
        archivo_real.name = nombre

        with st.spinner(
            "Registrando datos y ejecutando los modelos..."
        ):

            resultado_carga = cargar_archivo_csv(
                archivo_real,
                modo_prueba=False,
                es_prueba=False
            )

            if resultado_carga and resultado_carga.get("estado") == "correcto":

                st.success(
                    resultado_carga.get(
                        "mensaje",
                        "Datos registrados correctamente."
                    )
                )

                carga_id = resultado_carga.get("carga_id")
                fecha = resultado_carga.get("resultado", {}).get("fecha")

                if carga_id and fecha:

                    resultado_modelos = ejecutar_modelos(
                        fecha,
                        carga_id
                    )

                    if resultado_modelos and resultado_modelos.get("estado") == "correcto":

                        st.success(
                            "Los modelos F1 y F2 se ejecutaron "
                            "y sus predicciones fueron guardadas."
                        )

                        st.json(resultado_modelos.get("resultado", {}))

                    else:
                        st.warning(
                            "Los datos se registraron, pero no se pudo "
                            "confirmar la ejecución de ambos modelos. "
                            "Revisa el detalle del error en la API."
                        )

                else:
                    st.warning(
                        "La carga se registró, pero la respuesta no "
                        "incluyó el identificador o la fecha necesarios "
                        "para ejecutar los modelos."
                    )

                st.session_state.pop("validacion_csv", None)
                st.session_state.pop("archivo_validado", None)
                st.session_state.pop("nombre_archivo", None)

                st.rerun()

            elif resultado_carga:
                st.error(
                    resultado_carga.get(
                        "mensaje",
                        "No se pudo completar la carga."
                    )
                )


st.divider()


# ============================================================
# 5. HISTORIAL DE CARGAS
# ============================================================

st.subheader("Historial de cargas")

cargas = obtener_cargas()

if cargas is None:
    st.warning("No se pudo recuperar el historial de cargas.")

elif not cargas:
    st.info("Todavía no existen cargas registradas.")

else:
    df_cargas = pd.DataFrame(cargas)

    df_cargas["fecha_periodo"] = pd.to_datetime(
        df_cargas["fecha_periodo"]
    ).dt.strftime("%m/%Y")

    df_cargas["es_prueba"] = df_cargas["es_prueba"].map({
        True: "Sí",
        False: "No"
    })

    df_cargas = df_cargas.rename(columns={
        "nombre_archivo": "Archivo",
        "fecha_periodo": "Periodo",
        "es_prueba": "Carga de prueba",
        "estado": "Estado",
        "cantidad_registros": "Registros"
    })

    st.dataframe(
        df_cargas[
            [
                "Archivo",
                "Periodo",
                "Carga de prueba",
                "Estado",
                "Registros"
            ]
        ],
        use_container_width=True,
        hide_index=True
    )
