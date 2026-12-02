-- =========================================================================
-- 01_crear_usuario_lectura.sql
-- Qué hace: crea un usuario de solo lectura (SELECT) para el Asistente SQL IA
--           sobre las 4 tablas de superstore_db.
-- Nota: reemplazar la contraseña antes de ejecutar en local.
-- =========================================================================

CREATE USER asistente_ia_ro WITH PASSWORD 'TU_CONTRASENA_SEGURA_AQUI';

GRANT CONNECT ON DATABASE superstore_db TO asistente_ia_ro;
GRANT USAGE ON SCHEMA public TO asistente_ia_ro;
GRANT SELECT ON TABLE customers, products, orders, order_details TO asistente_ia_ro;