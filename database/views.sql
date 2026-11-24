-- ============================================================
-- BIODIVERSITY GUARD
-- Vistas de consulta
-- ============================================================

CREATE OR REPLACE VIEW public.vista_alertas_dashboard AS
SELECT DISTINCT ON (p1.anp_codi, p1.fecha_objetivo)
    a.anp_codi,
    a.nombre AS anp_nombre,
    a.categoria,
    p1.fecha_objetivo AS fecha_evaluada,
    ROUND(p1.hectareas_estimadas::numeric, 2)
        AS hectareas_estimadas,
    p2.nivel_riesgo_estimado,
    p1.modelo_utilizado AS modelo_regresion,
    p2.modelo_utilizado AS modelo_clasificacion
FROM (
    SELECT DISTINCT
        anp.anp_codi,
        anp.nombre,
        anp.categoria
    FROM public.anp
) a
JOIN public.predicciones_frente1 p1
    ON a.anp_codi::text = p1.anp_codi::text
JOIN public.predicciones_frente2 p2
    ON p1.anp_codi::text = p2.anp_codi::text
    AND p1.fecha_objetivo = p2.fecha_observacion
ORDER BY
    p1.anp_codi,
    p1.fecha_objetivo DESC;

-- La vista empareja las predicciones de ambos frentes para la
-- misma ANP y fecha. El endpoint /api/dashboard/alertas la consulta.
