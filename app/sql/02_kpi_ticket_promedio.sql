-- KPI: ticket promedio mensual = monto pagado / órdenes pagadas (T-SQL)
SELECT FORMAT(p.fecha, 'yyyy-MM')            AS mes,
       COUNT(*)                              AS ordenes_pagadas,
       SUM(p.monto)                          AS monto_pagado,
       CAST(AVG(p.monto) AS DECIMAL(10,2))   AS ticket_promedio
FROM taller.pagos p
GROUP BY FORMAT(p.fecha, 'yyyy-MM')
ORDER BY mes;

-- Medida DAX equivalente en Power BI:
-- Ticket promedio = DIVIDE(SUM(pagos[monto]), COUNTROWS(pagos))
