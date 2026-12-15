-- Usuario propio para la app. Solo ve y modifica el esquema taller, no los datos de los grupos.
-- Cambie la contraseña antes de ejecutar y no guarde este archivo con la contraseña real.
CREATE USER taller_app WITH PASSWORD = 'CAMBIAR_ESTA_CLAVE';
GRANT SELECT, INSERT, UPDATE, DELETE ON SCHEMA::taller TO taller_app;
