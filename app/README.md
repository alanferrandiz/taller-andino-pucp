# Taller Andino: una app de negocio que sigue un diagrama de proceso

Aplicación de muestra del curso Building Cloud Business Applications. Sigue la estructura de los portafolios de grupos anteriores. La empresa y los datos son ficticios.

    Diagrama de proceso -> Aplicación web -> Base transaccional -> Dashboard

## Iniciar en su computadora

1. Descomprima el archivo `.zip` completo. No abra la app desde dentro del zip.
2. Instale Python desde https://www.python.org y marque "Add python.exe to PATH".
3. Haga doble clic en `iniciar.bat`. En otro sistema: `pip install flask` y `python app.py`.
4. Abra http://127.0.0.1:5000

La primera vez, la ventana negra muestra el correo y la contraseña del administrador. Para elegir usted la contraseña,
copie `configuracion.ejemplo.env` como `configuracion.env`, complete `ADMIN_CLAVE` y reinicie.

Sin configurar nada, la app usa la base local `taller.db`, con seis meses de datos.

## Roles

| Rol | Qué puede hacer |
|---|---|
| Administrador | Todo: proyecto, órdenes, tablas maestras, usuarios, automatizaciones y reportes |
| Cliente | Crear órdenes a su nombre y ver su cuenta con sus órdenes |

Un cliente nuevo se registra en "Crear una cuenta". A un cliente que ya existe, el administrador le crea su usuario en Usuarios.

## Qué mirar en el código

| Archivo | Qué contiene |
|---|---|
| `proceso.py` | El diagrama escrito como datos: estados, flechas permitidas y correos |
| `app.py` | Las pantallas. Una orden solo avanza por las flechas de `proceso.py` |
| `acceso.py` | El login y los permisos de cada rol |
| `maestras.py` | Crear, editar y eliminar en las tablas maestras y en usuarios |
| `correo.py` | Los dos caminos de correo: notebook de Fabric y Logic Apps |
| `db.py` | La conexión y los datos de muestra |
| `sql/` | Las tablas de Azure SQL y el KPI en T-SQL y DAX |
| `fabric/` | El notebook y los procedimientos que cargan la estrella |

## De dónde sale cada dato

La app lee y escribe en Azure SQL. El informe de Power BI lee el warehouse `TALLER_WH`. Las páginas abiertas se actualizan cada 5 segundos.

## Automatizaciones de correo

| Evento | Camino |
|---|---|
| Primera orden de un cliente: bienvenida | Notebook de Fabric |
| Orden generada: cotización | Azure Logic Apps |
| Auto listo | Azure Logic Apps |
| Pago recibido: comprobante | Notebook de Fabric |

El camino de cada uno se cambia en `CORREOS`, dentro de `proceso.py`. Sin configurar, quedan como "Simulado".

### A. Azure Logic Apps (flujo `taller-andino-correos`)

1. En el diseñador, elija el disparador "When a HTTP request is received" y pegue `logic_app/esquema_del_disparador.json` como esquema.
2. Agregue la acción "Send an email (V2)" de Outlook.com, Office 365 Outlook o Gmail, e inicie sesión.
3. En To ponga `para`, en Subject `asunto` y en Body `html`, desde el contenido dinámico.
4. Guarde, copie la HTTP URL del disparador en `LOGIC_APP_URL` y reinicie la app.

### B. Notebook de Fabric

1. En el workspace, elija Import, Notebook, y suba `fabric/NB_TALLER_CORREOS.ipynb`.
2. Ejecútelo. Pide la contraseña de Azure SQL, la URL de la Logic App y el correo de gerencia. No quedan guardados.
3. Envía los correos pendientes, trae el tipo de cambio y manda el reporte del KPI.

## Publicar en Azure App Service

1. Confirme la cuenta y la suscripción: `az login` y `az account show`.
2. Desde esta carpeta, cambie el nombre por uno único y ejecute:

       az webapp up --name taller-andino-XXXX --runtime "PYTHON:3.12" --sku F1 --location eastus

3. Use un solo proceso, porque la demo guarda sus datos en un archivo:

       az webapp config set --name taller-andino-XXXX --resource-group SU_GRUPO --startup-file "gunicorn --workers 1 --threads 4 --timeout 600 app:app"

4. En Settings, Environment variables, agregue `ADMIN_CORREO`, `ADMIN_CLAVE`, `SECRET_KEY` y la cadena de Azure SQL. No suba `configuracion.env`.

Sin Azure SQL, los datos vuelven a la muestra cuando la app se reinicia.

## Conectar Azure SQL

La app usa solo el esquema `taller`. No lee ni modifica los demás esquemas de la base.

1. Las 9 tablas ya están en `pucp`. Ejecute `sql/05_usuarios_azure.sql` para crear la tabla del login. En una base vacía, ejecute antes `sql/00_taller_completo.sql`.
2. Ponga una contraseña en `sql/03_usuario_de_la_app.sql` y ejecútelo.
3. Instale `pip install pyodbc` y el ODBC Driver 18 for SQL Server.
4. En `configuracion.env`, complete esta línea con su contraseña y reinicie la app:

       AZURE_SQL_CONNECTION_STRING=Driver={ODBC Driver 18 for SQL Server};Server=tcp:SU_SERVIDOR.database.windows.net,1433;Database=pucp;Uid=taller_app;Pwd=SU_CLAVE;Encrypt=yes;

   Arriba debe decir "Base conectada: Azure SQL".
5. En App Service, guarde la misma cadena en Settings, Environment variables. Nunca la suba a GitHub.

## Prompt para que cada grupo haga la suya

    Construye una aplicación web en Python (Flask) para el proceso de negocio [NOMBRE].
    Adjunto el diagrama de proceso y el script de mi base en Azure SQL.
    1. Antes de programar, lista los pasos, quién ejecuta cada uno, las decisiones,
       la tabla que escribe cada paso y dónde nace el indicador [KPI]. Espera mi visto bueno.
    2. Guarda los estados y las transiciones permitidas en un solo archivo.
       Ninguna pantalla debe permitir un salto que el diagrama no tenga.
    3. Crea las pantallas de registro, consulta, edición y eliminación de [TABLA TRANSACCIONAL].
    4. Guarda la fecha y el responsable de cada cambio de estado.
    5. Agrega un dashboard con [KPI] contra su meta de [VALOR].
    6. Lee la cadena de conexión de una variable de entorno. No la escribas en el código.
