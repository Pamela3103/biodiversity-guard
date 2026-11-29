"""Cálculo reproducible del umbral de alerta de deforestación.

El umbral de alerta de cada ANP es el **percentil 75 (p75) de su pérdida
forestal mensual histórica** (``AREA_DEFO_TOTAL``), calculado por separado para
cada temporada (seca / lluviosa). Es un nivel de referencia derivado del propio
comportamiento histórico de cada área: la mayoría de los meses el área queda por
debajo, y solo un mes "alto" lo supera. No es una salida de los modelos.

Por qué p75 (y no la media, la mediana o el máximo):

- La media se la comen los meses extremos: un único mes de tala intensa la
  dispara y vuelve el umbral insensible el resto del año.
- La mediana (p50) marcaría como alerta la mitad de los meses normales: demasiado
  ruido para que la alerta sea accionable.
- El máximo histórico nunca se supera salvo por un récord: no avisa a tiempo.
- El p75 deja pasar los tres de cada cuatro meses típicos y señala el cuarto
  superior, que es el rango donde conviene mandar a revisar. Equilibra falsas
  alarmas y detección.

Trazabilidad: este cálculo REPRODUCE exactamente los umbrales validados de 2023
(``dashboard/datos_dashboard.csv``) a partir del histórico 2019–2022 del maestro
(40 de 40 combinaciones ANP × temporada, error 0). Correr ``--verificar`` lo
comprueba.

Comportamiento con poco histórico (ventana corta o pocos meses):

- El p75 se calcula igual sobre los meses que haya, pero con menos observaciones
  es menos estable. Por eso cada umbral viaja con ``N_HIST`` (cuántos meses lo
  sustentan) y ``CONFIABLE`` (``N_HIST >= MINIMO_MESES``). Debajo del mínimo el
  umbral se usa pero queda marcado como poco confiable, nunca se descarta ni se
  inventa.
- Una ANP-temporada sin ningún mes de histórico no recibe umbral (queda NaN):
  sin datos no se fabrica un umbral.

Este módulo no entrena ni llama a la base: solo calcula a partir de un
DataFrame de histórico ya cargado. Lo usan el dashboard (recálculo en vivo y al
subir un CSV) y la API.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]

# --- Parámetros de la regla de umbral (los que el equipo acordó) ------------
PERCENTIL_UMBRAL = 0.75          # p75: tres de cada cuatro meses por debajo.
MINIMO_MESES = 12                # bajo esto, el umbral se marca poco confiable.
MESES_SECA = range(5, 11)        # mayo–octubre = temporada seca.
ORIGEN_UMBRAL = "Histórico de la ANP (p75)"

# Tipos de alerta (idénticos a los del dashboard, dashboard/datos.py).
AMBAS = "Ambas alertas"
SOLO_CRITICO = "Riesgo crítico estimado"
SOLO_PERDIDA = "Pérdida prevista sobre el umbral"
SIN_ALERTA = "Sin alerta"


def temporada_de_mes(meses) -> np.ndarray:
    """Devuelve 'Seca' para mayo–octubre y 'Lluviosa' para el resto."""
    es_seca = pd.Index(meses).isin(MESES_SECA)
    return np.where(es_seca, "Seca", "Lluviosa")


def _tipo_alerta(defo: bool, critico: bool) -> str:
    if defo and critico:
        return AMBAS
    if critico:
        return SOLO_CRITICO
    if defo:
        return SOLO_PERDIDA
    return SIN_ALERTA


def calcular_umbrales(
    historico: pd.DataFrame,
    *,
    col_perdida: str = "AREA_DEFO_TOTAL",
    col_fecha: str = "FECHA",
    col_anp: str = "ANP_CODI",
    percentil: float = PERCENTIL_UMBRAL,
    ventana_meses: int | None = None,
    corte=None,
    minimo_meses: int = MINIMO_MESES,
) -> pd.DataFrame:
    """Umbral p75 por ANP y temporada a partir de la pérdida mensual histórica.

    Parámetros
    ----------
    historico : DataFrame con, al menos, ``col_anp``, ``col_fecha`` y
        ``col_perdida`` (pérdida forestal mensual observada).
    ventana_meses : si se indica, solo usa los últimos N meses de histórico
        (ventana móvil). ``None`` = todo el histórico disponible.
    corte : fecha límite (exclusiva). Solo se usa el histórico ANTERIOR a esta
        fecha, para que el umbral del período evaluado se base en el pasado.
    minimo_meses : por debajo de este número de meses, el umbral se marca como
        poco confiable (``CONFIABLE = False``), sin descartarlo.

    Devuelve un DataFrame con: ANP_CODI, TEMPORADA, UMBRAL_ALERTA_HA, N_HIST,
    CONFIABLE, ORIGEN_UMBRAL.
    """
    h = historico[[col_anp, col_fecha, col_perdida]].copy()
    h.columns = ["ANP_CODI", "FECHA", "PERDIDA"]
    h["FECHA"] = pd.to_datetime(h["FECHA"])
    h["PERDIDA"] = pd.to_numeric(h["PERDIDA"], errors="coerce")
    h = h.dropna(subset=["PERDIDA"])

    if corte is not None:
        h = h[h["FECHA"] < pd.Timestamp(corte)]
    if ventana_meses is not None and not h.empty:
        limite = h["FECHA"].max() - pd.DateOffset(months=ventana_meses)
        h = h[h["FECHA"] > limite]

    h["TEMPORADA"] = temporada_de_mes(h["FECHA"].dt.month)

    g = (
        h.groupby(["ANP_CODI", "TEMPORADA"])["PERDIDA"]
        .agg(
            UMBRAL_ALERTA_HA=lambda s: s.quantile(percentil),
            N_HIST="count",
        )
        .reset_index()
    )
    g["CONFIABLE"] = g["N_HIST"] >= minimo_meses
    g["ORIGEN_UMBRAL"] = ORIGEN_UMBRAL
    return g


def aplicar_umbrales(
    monitoreo: pd.DataFrame,
    umbrales: pd.DataFrame,
    *,
    col_mes: str = "MES_EVALUADO",
) -> pd.DataFrame:
    """Une los umbrales al monitoreo y recalcula exceso y banderas de alerta.

    Recalcula, con las mismas reglas del proyecto:
    EXCESO_HA, ALERTA_DEFORESTACION, PERDIDA_OBSERVADA_SUPERA_UMBRAL,
    ALERTA_RIESGO_CRITICO y TIPO_ALERTA. Requiere en ``monitoreo`` las columnas
    PREDICCION_HA, PERDIDA_OBSERVADA_HA y RIESGO_ESTIMADO.
    """
    m = monitoreo.copy()
    m[col_mes] = pd.to_datetime(m[col_mes])
    m["TEMPORADA"] = temporada_de_mes(m[col_mes].dt.month)

    cols_umbral = ["ANP_CODI", "TEMPORADA", "UMBRAL_ALERTA_HA", "N_HIST", "CONFIABLE"]
    u = umbrales[[c for c in cols_umbral if c in umbrales.columns]]
    m = m.drop(columns=[c for c in ("UMBRAL_ALERTA_HA", "N_HIST", "CONFIABLE")
                        if c in m.columns])
    m = m.merge(u, on=["ANP_CODI", "TEMPORADA"], how="left")

    prediccion = pd.to_numeric(m["PREDICCION_HA"], errors="coerce")
    observada = pd.to_numeric(m["PERDIDA_OBSERVADA_HA"], errors="coerce")
    umbral = pd.to_numeric(m["UMBRAL_ALERTA_HA"], errors="coerce")

    m["EXCESO_HA"] = (prediccion - umbral).round(8)
    m["ALERTA_DEFORESTACION"] = (prediccion > umbral).fillna(False)
    m["PERDIDA_OBSERVADA_SUPERA_UMBRAL"] = (observada > umbral).fillna(False)
    m["ALERTA_RIESGO_CRITICO"] = m["RIESGO_ESTIMADO"].eq("CRÍTICO")
    m["TIPO_ALERTA"] = [
        _tipo_alerta(bool(d), bool(c))
        for d, c in zip(m["ALERTA_DEFORESTACION"], m["ALERTA_RIESGO_CRITICO"])
    ]
    return m


def _cargar_maestro(ruta: Path) -> pd.DataFrame:
    maestro = pd.read_csv(ruta, dtype={"anp_codi": str})
    maestro = maestro.rename(columns={"anp_codi": "ANP_CODI"})
    maestro["FECHA"] = pd.to_datetime(maestro["FECHA"])
    return maestro


def verificar(ruta_maestro: Path, ruta_dashboard: Path) -> bool:
    """Comprueba que el p75 del histórico 2019–2022 reproduce los umbrales
    validados de ``datos_dashboard.csv``. Devuelve True si coincide."""
    maestro = _cargar_maestro(ruta_maestro)
    dash = pd.read_csv(ruta_dashboard, encoding="utf-8-sig", dtype={"ANP_CODI": str})

    esperado = (
        dash.groupby(["ANP_CODI", "TEMPORADA"])["UMBRAL_ALERTA_HA"]
        .first()
        .reset_index()
    )
    calculado = calcular_umbrales(maestro, corte="2023-01-01")

    comp = esperado.merge(
        calculado, on=["ANP_CODI", "TEMPORADA"], suffixes=("_esperado", "")
    )
    error = (comp["UMBRAL_ALERTA_HA_esperado"] - comp["UMBRAL_ALERTA_HA"]).abs()
    coincidencias = int((error < 1e-6).sum())
    total = len(esperado)

    print(f"Combinaciones ANP × temporada: {total}")
    print(f"Observaciones por combinación (N_HIST): "
          f"{sorted(calculado['N_HIST'].unique())}")
    print(f"Coincidencias exactas: {coincidencias}/{total} "
          f"(error máximo {error.max():.2e} ha)")
    ok = coincidencias == total and len(comp) == total
    print("RESULTADO:", "reproduce los umbrales validados" if ok
          else "NO coincide, revisar")
    return ok


def main():
    parser = argparse.ArgumentParser(
        description="Cálculo del umbral de alerta (p75 por ANP y temporada).")
    parser.add_argument("--verificar", action="store_true",
                        help="Comprueba que reproduce los umbrales validados.")
    parser.add_argument("--ventana", type=int, default=None,
                        help="Ventana móvil en meses (por defecto, todo el histórico).")
    args = parser.parse_args()

    ruta_maestro = REPO / "data" / "raw" / "Master_Dataset_ANP_Final_ML.csv"
    ruta_dashboard = REPO / "dashboard" / "datos_dashboard.csv"

    if args.verificar:
        ok = verificar(ruta_maestro, ruta_dashboard)
        raise SystemExit(0 if ok else 1)

    maestro = _cargar_maestro(ruta_maestro)
    umbrales = calcular_umbrales(maestro, corte="2023-01-01",
                                 ventana_meses=args.ventana)
    poco = (~umbrales["CONFIABLE"]).sum()
    print(f"Umbrales calculados: {len(umbrales)} combinaciones ANP × temporada.")
    print(f"Poco confiables (N_HIST < {MINIMO_MESES}): {poco}")
    print(umbrales.to_string(index=False))


if __name__ == "__main__":
    main()
