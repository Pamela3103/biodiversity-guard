
import streamlit as st
from components.header import render_header

render_header(
    "Confianza del modelo",
    "Evaluación del rendimiento, precisión y limitaciones de los modelos."
)

st.info("Aquí mostraremos las métricas y visualizaciones de evaluación de F1 y F2.")
