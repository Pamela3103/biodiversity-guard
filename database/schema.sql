-- ============================================================
-- BIODIVERSITY GUARD
-- Estructura de la base de datos PostgreSQL
-- Esquema: public
--
-- Este script crea las seis tablas principales y sus relaciones.
-- No inserta datos.
--
-- IMPORTANTE:
-- - Ejecutar en una base de datos vacía o revisar previamente
--   si los objetos ya existen.
-- - Los IDs usan SERIAL, equivalente al comportamiento observado
--   en Supabase: INTEGER + secuencia nextval(..._id_seq).
-- ============================================================

BEGIN;

CREATE TABLE public.anp (
    anp_codi VARCHAR NOT NULL,
    nombre VARCHAR NOT NULL,
    categoria VARCHAR NOT NULL,
    CONSTRAINT anp_pkey PRIMARY KEY (anp_codi)
);

CREATE TABLE public.datos_historicos (
    id SERIAL NOT NULL,
    anp_codi VARCHAR,
    fecha DATE NOT NULL,
    anio_reporte INTEGER,
    mes_imag INTEGER,
    area_defo_total DOUBLE PRECISION,
    num_eventos INTEGER,
    causa_predominante VARCHAR,
    agricultura_ha DOUBLE PRECISION,
    infraestructura_ha DOUBLE PRECISION,
    mineria_ilegal_ha DOUBLE PRECISION,
    tala_ilegal_ha DOUBLE PRECISION,
    temp_media DOUBLE PRECISION,
    hr_media DOUBLE PRECISION,
    precipitacion_mensual DOUBLE PRECISION,
    cobertura_bosque_ha DOUBLE PRECISION,
    pct_bosque_restante DOUBLE PRECISION,
    poblacion_cercana INTEGER,
    densidad_poblacional_hab_km2 DOUBLE PRECISION,
    distancia_vias_acceso_km DOUBLE PRECISION,
    distancia_centro_poblado_km DOUBLE PRECISION,
    nivel_riesgo VARCHAR,
    CONSTRAINT datos_historicos_pkey PRIMARY KEY (id),
    CONSTRAINT datos_historicos_anp_codi_fkey
        FOREIGN KEY (anp_codi) REFERENCES public.anp (anp_codi)
);

CREATE TABLE public.datos_frente1 (
    id SERIAL NOT NULL,
    anp_codi VARCHAR,
    fecha DATE NOT NULL,
    fecha_objetivo_f1 DATE NOT NULL,
    area_defo_total DOUBLE PRECISION,
    area_mes_anterior DOUBLE PRECISION,
    area_prom_3m DOUBLE PRECISION,
    ilegal_ha DOUBLE PRECISION,
    num_eventos INTEGER,
    temp_media DOUBLE PRECISION,
    hr_media DOUBLE PRECISION,
    precipitacion_mensual DOUBLE PRECISION,
    seca_mes_actual INTEGER,
    seca_mes_siguiente INTEGER,
    distancia_vias_acceso_km DOUBLE PRECISION,
    poblacion_cercana INTEGER,
    cobertura_bosque_ha DOUBLE PRECISION,
    categoria VARCHAR,
    area_defo_mes_siguiente DOUBLE PRECISION,
    CONSTRAINT datos_frente1_pkey PRIMARY KEY (id),
    CONSTRAINT datos_frente1_anp_codi_fkey
        FOREIGN KEY (anp_codi) REFERENCES public.anp (anp_codi)
);


CREATE TABLE public.datos_frente2 (
    id SERIAL NOT NULL,
    anp_codi VARCHAR,
    fecha DATE NOT NULL,
    area_mes_anterior DOUBLE PRECISION,
    ilegal_ha DOUBLE PRECISION,
    num_eventos INTEGER,
    temp_media DOUBLE PRECISION,
    hr_media DOUBLE PRECISION,
    precipitacion_mensual DOUBLE PRECISION,
    seca_mes_actual INTEGER,
    poblacion_cercana INTEGER,
    cobertura_bosque_ha DOUBLE PRECISION,
    categoria VARCHAR,
    nivel_riesgo VARCHAR,
    CONSTRAINT datos_frente2_pkey PRIMARY KEY (id),
    CONSTRAINT datos_frente2_anp_codi_fkey
        FOREIGN KEY (anp_codi) REFERENCES public.anp (anp_codi)
);

);

CREATE TABLE public.predicciones_frente1 (
    id SERIAL NOT NULL,
    anp_codi VARCHAR,
    fecha_ejecucion TIMESTAMP WITHOUT TIME ZONE
    DEFAULT CURRENT_TIMESTAMP,
    fecha_objetivo DATE NOT NULL,
    hectareas_estimadas DOUBLE PRECISION NOT NULL,
    modelo_utilizado VARCHAR,
    CONSTRAINT predicciones_frente1_pkey PRIMARY KEY (id),
    CONSTRAINT predicciones_frente1_anp_codi_fkey
        FOREIGN KEY (anp_codi) REFERENCES public.anp (anp_codi)
);

CREATE TABLE public.predicciones_frente2 (
    id SERIAL NOT NULL,
    anp_codi VARCHAR,
    fecha_ejecucion TIMESTAMP WITHOUT TIME ZONE
    DEFAULT CURRENT_TIMESTAMP,
    fecha_observacion DATE NOT NULL,
    nivel_riesgo_estimado VARCHAR NOT NULL,
    modelo_utilizado VARCHAR,
    CONSTRAINT predicciones_frente2_pkey PRIMARY KEY (id),
    CONSTRAINT predicciones_frente2_anp_codi_fkey
        FOREIGN KEY (anp_codi) REFERENCES public.anp (anp_codi)
);

COMMIT;

-- Nota: las columnas y restricciones NOT NULL, claves primarias,
-- claves foráneas y defaults de ID se basan en los resultados
-- de information_schema compartidos del proyecto.
