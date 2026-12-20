-- Modelo estrella de TALLER_WH. Los dos procedimientos se ejecutan a mano, en este orden, después del dataflow DF_TALLER.
-- Ya están creados en el warehouse; este archivo es para el repositorio.
-- DISTINCT evita duplicados si el dataflow (modo Append) corre dos veces con los mismos datos.
-- Si una orden cambió entre dos cargas quedan dos versiones: antes de automatizar, use el modo Replace.

CREATE PROCEDURE dbo.sp_cargar_dimensiones AS BEGIN 
  DROP TABLE IF EXISTS dbo.dim_asesor; 
  CREATE TABLE dbo.dim_asesor AS SELECT DISTINCT CAST(id AS int) AS asesor_id, nombre AS asesor
   FROM dbo.[taller asesores]; 
  DROP TABLE IF EXISTS dbo.dim_servicio; 
  CREATE TABLE dbo.dim_servicio AS SELECT DISTINCT CAST(id AS int) AS servicio_id, nombre AS servicio, precio AS precio_lista, CASE WHEN es_adicional = 1 THEN 'Adicional' ELSE 'Principal' END AS tipo
   FROM dbo.[taller servicios]; 
  DROP TABLE IF EXISTS dbo.dim_vehiculo; 
  CREATE TABLE dbo.dim_vehiculo AS SELECT DISTINCT CAST(v.id AS int) AS vehiculo_id, v.placa, v.marca, v.modelo, CAST(v.anio AS int) AS anio_auto, c.nombre AS cliente
   FROM dbo.[taller vehiculos] v
   JOIN dbo.[taller clientes] c ON c.id = v.cliente_id; 
  DROP TABLE IF EXISTS dbo.dim_fecha; 
  CREATE TABLE dbo.dim_fecha AS SELECT f.fecha, YEAR(f.fecha) AS anio, DATEPART(quarter, f.fecha) AS trimestre, CONVERT(varchar(7), f.fecha, 120) AS mes, CHOOSE((DATEDIFF(day, '2026-06-01', f.fecha) % 7) + 1, '1 Lun', '2 Mar', '3 Mie', '4 Jue', '5 Vie', '6 Sab', '7 Dom') AS dia_semana
   FROM (SELECT DISTINCT CAST(DATEADD(day, CAST(id AS int) - 1, '2026-06-01') AS date) AS fecha
   FROM dbo.[taller orden_eventos] WHERE id <= 400) f; 
  END
GO

CREATE PROCEDURE dbo.sp_cargar_hechos AS BEGIN 
  DROP TABLE IF EXISTS dbo.hecho_ordenes; 
  CREATE TABLE dbo.hecho_ordenes AS SELECT CAST(o.id AS int) AS orden_id, CAST(o.vehiculo_id AS int) AS vehiculo_id, CAST(o.asesor_id AS int) AS asesor_id, CAST(COALESCE(p.fecha, o.ingreso) AS date) AS fecha, o.estado, p.medio AS medio_pago, d.cotizado AS monto_cotizado, p.monto AS monto_pagado, CASE WHEN p.monto IS NULL THEN 0 ELSE 1 END AS pagada, CASE WHEN o.estado = 'COTIZADA' THEN 0 ELSE 1 END AS respondida, CASE WHEN o.estado IN ('COTIZADA', 'RECHAZADA') THEN 0 ELSE 1 END AS aprobada, d.con_adicional, CAST(DATEDIFF(minute, o.ingreso, o.entrega) / 60.0 AS decimal(10,2)) AS horas_ciclo
   FROM (SELECT DISTINCT id, vehiculo_id, asesor_id, estado, ingreso, entrega
   FROM dbo.[taller ordenes]) o
   LEFT
   JOIN (SELECT DISTINCT orden_id, monto, medio, fecha
   FROM dbo.[taller pagos]) p ON p.orden_id = o.id
   JOIN (SELECT x.orden_id, SUM(x.precio) AS cotizado, MAX(CASE WHEN s.tipo = 'Adicional' THEN 1 ELSE 0 END) AS con_adicional
   FROM (SELECT DISTINCT orden_id, servicio_id, precio
   FROM dbo.[taller orden_detalle]) x
   JOIN dbo.dim_servicio s ON s.servicio_id = x.servicio_id GROUP BY x.orden_id) d ON d.orden_id = o.id; 
  DROP TABLE IF EXISTS dbo.hecho_servicios; 
  CREATE TABLE dbo.hecho_servicios AS SELECT DISTINCT h.orden_id, CAST(x.servicio_id AS int) AS servicio_id, h.vehiculo_id, h.asesor_id, h.fecha, CASE WHEN h.pagada = 1 THEN x.precio ELSE 0 END AS ingreso
   FROM dbo.[taller orden_detalle] x
   JOIN dbo.hecho_ordenes h ON h.orden_id = x.orden_id; 
  END
GO
