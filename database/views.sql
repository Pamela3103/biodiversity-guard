
-- ============================================================
-- BIODIVERSITY GUARD
-- Vistas de consulta
-- ============================================================

-- ============================================================
-- VISTA: ALERTAS DEL DASHBOARD
-- ============================================================

CREATE OR REPLACE VIEW public.vista_alertas_dashboard AS

SELECT DISTINCT ON (p1.anp_codi, p1.fecha_objetivo)

    -- Información del Área Natural Protegida
    a.anp_codi,
    a.nombre AS anp_nombre,
    a.categoria,

    -- Periodo evaluado: corresponde a F2
    p2.fecha_observacion AS fecha_evaluada,

    -- Pronóstico del siguiente mes: corresponde a F1
    ROUND(p1.hectareas_estimadas::numeric, 2)
        AS hectareas_estimadas,

    -- Nivel de riesgo estimado por F2
    p2.nivel_riesgo_estimado,

    -- Modelos utilizados
    p1.modelo_utilizado AS modelo_regresion,
    p2.modelo_utilizado AS modelo_clasificacion,

    -- Umbral P75 correspondiente al mes pronosticado por F1
    ROUND(u.umbral_p75_ha::numeric, 2)
        AS umbral_p75_ha,

    -- Validación de superación del umbral P75
    CASE
        WHEN u.umbral_p75_ha IS NULL THEN NULL
        ELSE p1.hectareas_estimadas > u.umbral_p75_ha
    END AS supera_umbral_p75,

    -- Configuración activa de umbrales
    c.id AS configuracion_umbral_id,
    c.periodo_seleccionado AS periodo_umbral,

    -- Prioridad operativa combinada
    CASE
        WHEN u.umbral_p75_ha IS NULL
            THEN 'SIN_UMBRAL'

        WHEN p2.nivel_riesgo_estimado = 'CRÍTICO'
            OR p1.hectareas_estimadas >=
               (u.umbral_p75_ha * 1.50)
            THEN 'URGENTE'

        WHEN p2.nivel_riesgo_estimado = 'ALTO'
            OR p1.hectareas_estimadas > u.umbral_p75_ha
            THEN 'ATENCION'

        ELSE 'NORMAL'
    END AS prioridad_operativa,

    -- Nueva columna al final para conservar el orden original
    -- de las columnas de la vista
    p1.fecha_objetivo AS fecha_objetivo

FROM public.anp a

-- Relación con las predicciones del Frente 1
JOIN public.predicciones_frente1 p1
    ON a.anp_codi::text = p1.anp_codi::text

-- Relación temporal entre ambos frentes:
-- F2 evalúa un mes y F1 pronostica el siguiente
JOIN public.predicciones_frente2 p2
    ON p1.anp_codi::text = p2.anp_codi::text
    AND p1.fecha_objetivo =
        (p2.fecha_observacion + INTERVAL '1 month')::date

-- Obtener la configuración activa de umbrales
LEFT JOIN public.configuraciones_umbrales_f1 c
    ON c.estado = 'ACTIVO'

-- Obtener el umbral P75 del ANP y mes pronosticado
LEFT JOIN public.umbrales_f1 u
    ON u.configuracion_id = c.id
    AND u.anp_codi::text = p1.anp_codi::text
    AND u.mes = EXTRACT(
        MONTH FROM p1.fecha_objetivo
    )::integer

ORDER BY
    p1.anp_codi,
    p1.fecha_objetivo DESC;
