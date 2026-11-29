-- ============================================================
-- BIODIVERSITY GUARD
-- Row Level Security (RLS)
--
-- SOLO SUPABASE. En Railway NO se ejecuta este archivo: la base
-- es privada y solo la consulta la API con su DATABASE_URL, por
-- lo que RLS no aporta. Se conserva como referencia histórica.
-- ============================================================

-- Estado observado en el proyecto Supabase:
-- RLS habilitado en las seis tablas.
-- La consulta a pg_policies no devolvió políticas para public.
--
-- Por tanto, este archivo reproduce el estado de RLS sin crear
-- políticas de acceso público.

ALTER TABLE public.anp ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.datos_historicos ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.datos_frente1 ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.datos_frente2 ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.predicciones_frente1 ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.predicciones_frente2 ENABLE ROW LEVEL SECURITY;

-- IMPORTANTE:
-- No se crean políticas para anon ni authenticated.
-- En consecuencia, esos roles no obtienen acceso mediante
-- políticas RLS a estas tablas.
--
-- La API actual se conecta directamente a PostgreSQL usando
-- DATABASE_URL. Verificar cuidadosamente el rol de conexión y
-- sus permisos antes de desplegar en otro entorno.
--
-- No agregar USING (true) ni WITH CHECK (true) sin una decisión
-- explícita de seguridad.
