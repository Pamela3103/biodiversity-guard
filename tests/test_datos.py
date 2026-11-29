"""Tests de la lógica de datos del dashboard (``dashboard/datos.py``).

Cubren la carga y validación de un CSV de monitoreo con columnas base, con el
CSV completo original, los errores esperados (columnas faltantes, duplicados,
niveles de riesgo desconocidos) y el mapeo de prioridad de alerta.
"""
from io import BytesIO

import pandas as pd
import pytest

import datos


def _csv_bytes(df):
    """Convierte un DataFrame en bytes CSV con BOM utf-8-sig, como los que
    recibe ``cargar_monitoreo``."""
    buffer = BytesIO()
    df.to_csv(buffer, index=False, encoding="utf-8-sig")
    return buffer.getvalue()


def _df_dashboard(ruta_dashboard):
    return pd.read_csv(ruta_dashboard, encoding="utf-8-sig", dtype={"ANP_CODI": str})


# --- Columnas base ----------------------------------------------------------

def test_carga_csv_solo_con_columnas_base(ruta_dashboard):
    completo = _df_dashboard(ruta_dashboard)
    base = completo.loc[:, sorted(datos.COLUMNAS_BASE)].copy()
    resultado = datos.cargar_monitoreo(_csv_bytes(base))

    # Carga correctamente y NO agrega columnas derivadas.
    assert not resultado.empty
    assert datos.COLUMNAS_BASE.issubset(set(resultado.columns))
    for derivada in datos.COLUMNAS_DERIVADAS:
        assert derivada not in resultado.columns
    assert "PRIORIDAD" not in resultado.columns


def test_mes_evaluado_queda_como_datetime(ruta_dashboard):
    base = _df_dashboard(ruta_dashboard).loc[:, sorted(datos.COLUMNAS_BASE)]
    resultado = datos.cargar_monitoreo(_csv_bytes(base))
    assert pd.api.types.is_datetime64_any_dtype(resultado["MES_EVALUADO"])


# --- CSV completo original --------------------------------------------------

def test_carga_csv_completo_agrega_prioridad(ruta_dashboard):
    with open(ruta_dashboard, "rb") as fh:
        resultado = datos.cargar_monitoreo(fh.read())
    assert "PRIORIDAD" in resultado.columns
    assert "TIPO_ALERTA" in resultado.columns
    assert "UMBRAL_ALERTA_HA" in resultado.columns
    assert len(resultado) == 240


# --- Validaciones de error --------------------------------------------------

def test_error_si_falta_columna_base(ruta_dashboard):
    base = _df_dashboard(ruta_dashboard).loc[:, sorted(datos.COLUMNAS_BASE)]
    sin_prediccion = base.drop(columns=["PREDICCION_HA"])
    with pytest.raises(ValueError, match="Faltan columnas obligatorias"):
        datos.cargar_monitoreo(_csv_bytes(sin_prediccion))


def test_error_si_hay_duplicados_anp_mes(ruta_dashboard):
    base = _df_dashboard(ruta_dashboard).loc[:, sorted(datos.COLUMNAS_BASE)]
    # Duplica la primera fila (misma ANP_CODI y MES_EVALUADO).
    duplicado = pd.concat([base, base.iloc[[0]]], ignore_index=True)
    with pytest.raises(ValueError, match="duplicados"):
        datos.cargar_monitoreo(_csv_bytes(duplicado))


def test_error_si_nivel_riesgo_fuera_de_orden(ruta_dashboard):
    base = _df_dashboard(ruta_dashboard).loc[:, sorted(datos.COLUMNAS_BASE)].copy()
    base.loc[base.index[0], "NIVEL_RIESGO"] = "INEXISTENTE"
    with pytest.raises(ValueError, match="niveles de riesgo desconocidos"):
        datos.cargar_monitoreo(_csv_bytes(base))


def test_error_si_riesgo_estimado_fuera_de_orden(ruta_dashboard):
    base = _df_dashboard(ruta_dashboard).loc[:, sorted(datos.COLUMNAS_BASE)].copy()
    base.loc[base.index[0], "RIESGO_ESTIMADO"] = "DESCONOCIDO"
    with pytest.raises(ValueError, match="niveles de riesgo desconocidos"):
        datos.cargar_monitoreo(_csv_bytes(base))


# --- prioridad_alerta -------------------------------------------------------

def test_prioridad_alerta_mapea_tipos_a_enteros():
    serie = pd.Series([datos.AMBAS, datos.CRITICO, datos.PERDIDA, datos.SIN_ALERTA])
    prioridad = datos.prioridad_alerta(serie)
    assert list(prioridad) == [0, 1, 2, 3]


def test_prioridad_ambas_es_la_mas_urgente_y_sin_alerta_la_mayor():
    serie = pd.Series([datos.AMBAS, datos.CRITICO, datos.PERDIDA, datos.SIN_ALERTA])
    prioridad = datos.prioridad_alerta(serie)
    assert prioridad.iloc[0] == 0            # AMBAS: más urgente.
    assert prioridad.iloc[-1] == prioridad.max()  # SIN_ALERTA: el mayor.
