# Taller Andino

Proyecto de muestra del curso **Building Cloud Business Applications** (PUCP, Diplomatura en Business Analytics). La empresa y los datos son ficticios.

**Portafolio:** https://alanferrandiz.github.io/taller-andino-pucp/

**Cómo entrar y usar la aplicación:** https://alanferrandiz.github.io/taller-andino-pucp/documentacion.html#uso

**Documentación detallada:** https://alanferrandiz.github.io/taller-andino-pucp/documentacion.html

**Guía técnica:** https://alanferrandiz.github.io/taller-andino-pucp/tecnica.html

**Guía de las 24 pantallas:** https://alanferrandiz.github.io/taller-andino-pucp/pantallas.html

**Microsoft Fabric, objeto por objeto:** https://alanferrandiz.github.io/taller-andino-pucp/fabric.html

**Correos automáticos, uno por uno:** https://alanferrandiz.github.io/taller-andino-pucp/correos.html

**Scripts SQL explicados:** https://alanferrandiz.github.io/taller-andino-pucp/scripts-sql.html

Un asesor registra la orden del cliente en la app, Azure SQL la guarda, Microsoft Fabric la lleva a un data warehouse y Power BI muestra si el taller llega a su meta de ticket promedio.

| Carpeta | Contenido |
|---|---|
| `app/` | Aplicación web en Python (Flask) y su guía de inicio |
| `app/sql/` | Tablas, datos de prueba y el indicador en T-SQL y DAX |
| `app/fabric/` | Procedimientos del warehouse, notebook de correos y código del informe |
| `app/logic_app/` | Esquema del disparador de Azure Logic Apps |
| `herramientas/` | `documentar.py`: escribe las páginas de Fabric, correos y SQL en el portafolio y en la app |
| `docs/` | Portafolio publicado en GitHub Pages |

Las claves van en `configuracion.env`, que no se sube al repositorio.
