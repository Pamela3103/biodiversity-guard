"""Tests del módulo ``src/calcular_umbrales.py``.

Cubren la clasificación de temporada, el cálculo del p75 por grupo, la ventana
móvil, el corte temporal, la bandera de confiabilidad, la tabla de verdad del
tipo de alerta, la reproducción de los umbrales validados y la integración
end-to-end con los CSV reales del repositorio.
"""
import numpy as np
import pandas as pd
import pytest

import calcular_umbrales as cu
import datos


# --- Constantes y temporada -------------------------------------------------

def test_constantes_del_modulo_tienen_los_valores_acordados():
    assert cu.PERCENTIL_UMBRAL == 0.75
    assert cu.MINIMO_MESES == 12
    assert list(cu.MESES_SECA) == [5, 6, 7, 8, 9, 10]
    assert cu.AMBAS == "Ambas alertas"
    assert cu.SOLO_CRITICO == "Riesgo crítico estimado"
    assert cu.SOLO_PERDIDA == "Pérdida prevista sobre el umbral"
    assert cu.SIN_ALERTA == "Sin alerta"


def test_temporada_de_mes_clasifica_seca_y_lluviosa():
    meses = list(range(1, 13))
    resultado = cu.temporada_de_mes(meses)
    assert isinstance(resultado, np.ndarray)
    esperado = ["Lluviosa", "Lluviosa", "Lluviosa", "Lluviosa",  # 1..4
                "Seca", "Seca", "Seca", "Seca", "Seca", "Seca",   # 5..10
                "Lluviosa", "Lluviosa"]                           # 11,12
    assert list(resultado) == esperado


def test_temporada_de_mes_meses_de_seca_son_cinco_a_diez():
    assert list(cu.temporada_de_mes([5, 6, 7, 8, 9, 10])) == ["Seca"] * 6


def test_temporada_de_mes_meses_restantes_son_lluviosa():
    assert list(cu.temporada_de_mes([1, 2, 3, 4, 11, 12])) == ["Lluviosa"] * 6


# --- Cálculo del p75 por grupo ----------------------------------------------

def _historico_sintetico(valores, anp="ANP1", anio_base=2019):
    """Un histórico de una sola ANP y una sola temporada (seca) con los
    ``valores`` dados, un valor por mes, repartidos en meses de seca de años
    sucesivos para que todos caigan en la misma temporada."""
    filas = []
    for i, v in enumerate(valores):
        # Meses de seca: 5..10. Se avanza de año cuando se agotan.
        mes = 5 + (i % 6)
        anio = anio_base + (i // 6)
        filas.append({"ANP_CODI": anp,
                      "FECHA": pd.Timestamp(year=anio, month=mes, day=1),
                      "AREA_DEFO_TOTAL": v})
    return pd.DataFrame(filas)


def test_umbral_es_el_p75_del_grupo_con_interpolacion_lineal():
    valores = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11]
    historico = _historico_sintetico(valores)
    umbrales = cu.calcular_umbrales(historico)

    assert len(umbrales) == 1
    fila = umbrales.iloc[0]
    assert fila["ANP_CODI"] == "ANP1"
    assert fila["TEMPORADA"] == "Seca"
    assert fila["UMBRAL_ALERTA_HA"] == pytest.approx(np.quantile(valores, 0.75))
    assert fila["N_HIST"] == len(valores)
    assert fila["ORIGEN_UMBRAL"] == cu.ORIGEN_UMBRAL


def test_n_hist_cuenta_los_meses_del_grupo():
    historico = _historico_sintetico([2, 4, 6, 8, 10])
    umbrales = cu.calcular_umbrales(historico)
    assert int(umbrales.iloc[0]["N_HIST"]) == 5


def test_separa_umbral_por_temporada():
    seca = pd.DataFrame({
        "ANP_CODI": ["A"] * 3,
        "FECHA": pd.to_datetime(["2019-06-01", "2019-07-01", "2019-08-01"]),
        "AREA_DEFO_TOTAL": [10, 20, 30],
    })
    lluviosa = pd.DataFrame({
        "ANP_CODI": ["A"] * 3,
        "FECHA": pd.to_datetime(["2019-01-01", "2019-02-01", "2019-12-01"]),
        "AREA_DEFO_TOTAL": [1, 2, 3],
    })
    umbrales = cu.calcular_umbrales(pd.concat([seca, lluviosa]))
    por_temporada = umbrales.set_index("TEMPORADA")["UMBRAL_ALERTA_HA"]
    assert por_temporada["Seca"] == pytest.approx(np.quantile([10, 20, 30], 0.75))
    assert por_temporada["Lluviosa"] == pytest.approx(np.quantile([1, 2, 3], 0.75))


# --- Ventana móvil ----------------------------------------------------------

def test_ventana_meses_recorta_a_los_ultimos_n_meses():
    # 40 meses consecutivos de una misma ANP.
    fechas = pd.date_range("2019-01-01", periods=40, freq="MS")
    historico = pd.DataFrame({
        "ANP_CODI": ["A"] * 40,
        "FECHA": fechas,
        "AREA_DEFO_TOTAL": range(40),
    })

    completo = cu.calcular_umbrales(historico, ventana_meses=None)
    recortado = cu.calcular_umbrales(historico, ventana_meses=12)

    n_completo = int(completo["N_HIST"].sum())
    n_recortado = int(recortado["N_HIST"].sum())
    assert n_completo == 40
    assert n_recortado < n_completo
    # La ventana es exclusiva por abajo: max_fecha - 12 meses, estricto.
    limite = fechas.max() - pd.DateOffset(months=12)
    esperado = int((fechas > limite).sum())
    assert n_recortado == esperado


# --- Corte temporal ---------------------------------------------------------

def test_corte_excluye_fechas_mayores_o_iguales():
    fechas = pd.date_range("2019-01-01", periods=60, freq="MS")  # 2019..2023
    historico = pd.DataFrame({
        "ANP_CODI": ["A"] * len(fechas),
        "FECHA": fechas,
        "AREA_DEFO_TOTAL": range(len(fechas)),
    })
    umbrales = cu.calcular_umbrales(historico, corte="2023-01-01")
    # Con corte, N_HIST total debe ser solo el histórico anterior a 2023.
    n_con_corte = int(umbrales["N_HIST"].sum())
    n_esperado = int((fechas < pd.Timestamp("2023-01-01")).sum())
    assert n_con_corte == n_esperado
    assert n_con_corte == 48  # 2019..2022 = 4 años x 12 meses


# --- Confiabilidad ----------------------------------------------------------

def test_confiable_false_con_pocos_meses():
    historico = _historico_sintetico([1, 2, 3])  # 3 meses
    umbrales = cu.calcular_umbrales(historico, minimo_meses=5)
    assert bool(umbrales.iloc[0]["CONFIABLE"]) is False
    assert int(umbrales.iloc[0]["N_HIST"]) == 3


def test_confiable_true_con_meses_suficientes():
    historico = _historico_sintetico([1, 2, 3, 4, 5, 6])  # 6 meses
    umbrales = cu.calcular_umbrales(historico, minimo_meses=5)
    assert bool(umbrales.iloc[0]["CONFIABLE"]) is True


# --- aplicar_umbrales: columnas y tabla de verdad ---------------------------

def _monitoreo_tabla_de_verdad():
    """Cuatro ANP, cada una fuerza uno de los cuatro tipos de alerta.

    Umbral fijado en 10 ha para todas (temporada seca, mes 6).
    - A: predicción 20 (>umbral) y riesgo CRÍTICO  -> AMBAS
    - B: predicción  5 (<=umbral) y riesgo CRÍTICO -> SOLO_CRITICO
    - C: predicción 20 (>umbral) y riesgo ALTO     -> SOLO_PERDIDA
    - D: predicción  5 (<=umbral) y riesgo ALTO    -> SIN_ALERTA
    """
    return pd.DataFrame({
        "ANP_CODI": ["A", "B", "C", "D"],
        "MES_EVALUADO": ["2023-06", "2023-06", "2023-06", "2023-06"],
        "PERDIDA_OBSERVADA_HA": [0, 0, 0, 0],
        "PREDICCION_HA": [20.0, 5.0, 20.0, 5.0],
        "RIESGO_ESTIMADO": ["CRÍTICO", "CRÍTICO", "ALTO", "ALTO"],
    })


def _umbrales_fijos(valor=10.0, anps=("A", "B", "C", "D"), temporada="Seca"):
    return pd.DataFrame({
        "ANP_CODI": list(anps),
        "TEMPORADA": [temporada] * len(anps),
        "UMBRAL_ALERTA_HA": [valor] * len(anps),
        "N_HIST": [24] * len(anps),
        "CONFIABLE": [True] * len(anps),
    })


def test_aplicar_umbrales_produce_todas_las_columnas_derivadas():
    res = cu.aplicar_umbrales(_monitoreo_tabla_de_verdad(), _umbrales_fijos())
    for columna in ["UMBRAL_ALERTA_HA", "N_HIST", "CONFIABLE", "EXCESO_HA",
                    "ALERTA_DEFORESTACION", "PERDIDA_OBSERVADA_SUPERA_UMBRAL",
                    "ALERTA_RIESGO_CRITICO", "TIPO_ALERTA", "TEMPORADA"]:
        assert columna in res.columns


def test_aplicar_umbrales_exceso_es_prediccion_menos_umbral():
    res = cu.aplicar_umbrales(_monitoreo_tabla_de_verdad(), _umbrales_fijos())
    res = res.set_index("ANP_CODI")
    assert res.loc["A", "EXCESO_HA"] == pytest.approx(20.0 - 10.0)
    assert res.loc["B", "EXCESO_HA"] == pytest.approx(5.0 - 10.0)


def test_aplicar_umbrales_alerta_deforestacion_cuando_prediccion_supera_umbral():
    res = cu.aplicar_umbrales(_monitoreo_tabla_de_verdad(), _umbrales_fijos())
    res = res.set_index("ANP_CODI")
    assert bool(res.loc["A", "ALERTA_DEFORESTACION"]) is True
    assert bool(res.loc["B", "ALERTA_DEFORESTACION"]) is False


def test_aplicar_umbrales_riesgo_critico_solo_para_nivel_critico():
    res = cu.aplicar_umbrales(_monitoreo_tabla_de_verdad(), _umbrales_fijos())
    res = res.set_index("ANP_CODI")
    assert bool(res.loc["A", "ALERTA_RIESGO_CRITICO"]) is True
    assert bool(res.loc["C", "ALERTA_RIESGO_CRITICO"]) is False


def test_aplicar_umbrales_tabla_de_verdad_tipo_alerta():
    res = cu.aplicar_umbrales(_monitoreo_tabla_de_verdad(), _umbrales_fijos())
    tipos = res.set_index("ANP_CODI")["TIPO_ALERTA"].to_dict()
    assert tipos["A"] == cu.AMBAS
    assert tipos["B"] == cu.SOLO_CRITICO
    assert tipos["C"] == cu.SOLO_PERDIDA
    assert tipos["D"] == cu.SIN_ALERTA


def test_aplicar_umbrales_acepta_mes_como_datetime():
    monitoreo = _monitoreo_tabla_de_verdad()
    monitoreo["MES_EVALUADO"] = pd.to_datetime(monitoreo["MES_EVALUADO"])
    res = cu.aplicar_umbrales(monitoreo, _umbrales_fijos())
    tipos = res.set_index("ANP_CODI")["TIPO_ALERTA"].to_dict()
    assert tipos == {"A": cu.AMBAS, "B": cu.SOLO_CRITICO,
                     "C": cu.SOLO_PERDIDA, "D": cu.SIN_ALERTA}


# --- Reproducción de los umbrales validados ---------------------------------

def test_verificar_reproduce_los_umbrales_validados(ruta_maestro, ruta_dashboard):
    assert cu.verificar(ruta_maestro, ruta_dashboard) is True


# --- Integración end-to-end -------------------------------------------------

def test_integracion_reproduce_exceso_y_tipo_alerta_del_csv_real(
        ruta_maestro, ruta_dashboard):
    # Maestro real: anp_codi como str, renombrado a ANP_CODI, FECHA a datetime.
    maestro = pd.read_csv(ruta_maestro, dtype={"anp_codi": str})
    maestro = maestro.rename(columns={"anp_codi": "ANP_CODI"})
    maestro["FECHA"] = pd.to_datetime(maestro["FECHA"])

    # Monitoreo real cargado por la lógica del dashboard.
    with open(ruta_dashboard, "rb") as fh:
        monitoreo = datos.cargar_monitoreo(fh.read())

    corte = monitoreo["MES_EVALUADO"].min()
    umbrales = cu.calcular_umbrales(maestro, corte=corte)
    resultado = cu.aplicar_umbrales(monitoreo, umbrales)

    # Valores originales del CSV validado, para comparar.
    original = pd.read_csv(ruta_dashboard, encoding="utf-8-sig",
                           dtype={"ANP_CODI": str})
    original["MES_EVALUADO"] = pd.to_datetime(original["MES_EVALUADO"],
                                              format="%Y-%m")

    comparado = resultado.merge(
        original[["ANP_CODI", "MES_EVALUADO", "EXCESO_HA", "TIPO_ALERTA"]],
        on=["ANP_CODI", "MES_EVALUADO"],
        suffixes=("", "_orig"),
    )

    assert len(comparado) == 240
    diferencia_exceso = (comparado["EXCESO_HA"] - comparado["EXCESO_HA_orig"]).abs()
    assert diferencia_exceso.max() < 1e-9
    assert (comparado["TIPO_ALERTA"] == comparado["TIPO_ALERTA_orig"]).all()
