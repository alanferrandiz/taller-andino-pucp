# Taller Andino: una app de negocio que sigue un diagrama de proceso

Aplicación de muestra del curso Building Cloud Business Applications. Sigue la estructura de los portafolios de grupos anteriores. La empresa y los datos son ficticios.

    Diagrama de proceso -> Aplicación web -> Base transaccional -> Dashboard

## Iniciar en su computadora

1. Descomprima el archivo `.zip` completo. No abra la app desde dentro del zip.
2. Instale Python desde https://www.python.org y marque "Add python.exe to PATH".
3. Haga doble clic en `iniciar.bat`. En otro sistema: `pip install flask` y `python app.py`.
4. Abra http://localhost:5000

### Ingreso con Microsoft

El botón "Ingresar con Microsoft" aparece cuando `MS_CLIENT_ID` tiene el identificador de la app registrada en Microsoft Entra ID. No usa secretos.
En su computadora, abra `http://localhost:5000`, no `127.0.0.1`, porque esa es la dirección registrada.

En su computadora, la app deja elegir entre el administrador y el asesor de muestra. Publicada en Azure, solo se entra con Microsoft.

Sin configurar nada, la app usa la base local `taller.db`, con seis meses de datos.

## Roles

| Rol | Qué puede hacer |
|---|---|
| Administrador | Todo: proyecto, órdenes, tablas maestras, usuarios, automatizaciones y reportes. También puede ver la app como un asesor |
| Asesor | Buscar o registrar clientes, crear órdenes y avanzarlas por el proceso |

El cliente no entra a la app. Como indica el diagrama, siempre lo registra un asesor, y sigue su orden por correo.
### Clave de seguridad

1. En Azure, agregue la variable `CLAVE_ADMIN` con una clave larga, de 16 caracteres o más. No la suba a GitHub.
2. Para entrar, la persona ingresa con Microsoft y después escribe la clave. Sin la clave no se abre ninguna pantalla ni se crea el usuario.
3. Quien la escribe entra como administrador, con cualquier cuenta. Desde ahí puede ver la app como un asesor.
4. Tras 5 errores hay que esperar 15 minutos. Si cambia la clave, todas las sesiones se cierran.

Sin `CLAVE_ADMIN`, entra cualquier cuenta y manda el rol de la tabla `usuarios`. Para limitar el ingreso a ciertas organizaciones, use `ORGANIZACIONES`.

### Ver la app como asesor

En Inicio o en Mi usuario, el administrador elige a un asesor y pulsa "Ver como asesor". Desde ahí ve el mismo menú y tiene los mismos permisos que ese asesor. Un aviso amarillo lo recuerda en cada pantalla, con el botón "Volver a administrador".

No es una simulación: las órdenes que registre se guardan a nombre del asesor y envían sus correos. La elección vive en la sesión del navegador y no cambia la tabla `usuarios`.

## Qué mirar en el código

| Archivo | Qué contiene |
|---|---|
| `proceso.py` | El diagrama escrito como datos: estados, flechas permitidas y correos |
| `app.py` | Las pantallas. Una orden solo avanza por las flechas de `proceso.py` |
| `acceso.py` | El login y los permisos de cada rol |
| `microsoft.py` | El ingreso con Microsoft (OAuth 2.0) |
| `maestras.py` | Crear, editar y eliminar en las tablas maestras y en usuarios |
| `plantillas.py` | Los cuatro correos: bienvenida, cotización, auto listo y comprobante |
| `correo.py` | Los dos caminos de correo: notebook de Fabric y Logic Apps |
| `db.py` | La conexión y los datos de muestra |
| `sql/` | Las tablas de Azure SQL y el KPI en T-SQL y DAX |
| `pruebas/` | Pruebas automáticas: `python -m pytest pruebas` |
| `fabric/` | El notebook y los procedimientos que cargan la estrella |

## De dónde sale cada dato

La app lee y escribe en Azure SQL. El informe de Power BI lee el warehouse `TALLER_WH`. Las páginas abiertas se actualizan cada 5 segundos.

## Automatizaciones de correo

Cada correo está explicado en la app, en Documentación, Correos automáticos.

| Evento | Camino |
|---|---|
| Primera orden de un cliente: bienvenida | Notebook de Fabric |
| Orden generada: cotización | Azure Logic Apps |
| Auto listo | Azure Logic Apps |
| Pago recibido: comprobante | Notebook de Fabric |

El camino de cada uno se cambia en `CORREOS`, dentro de `proceso.py`. Sin configurar, quedan como "Simulado".

### A. Azure Logic Apps (flujo `taller-andino-correos`)

`logic_app/flujo.json` define el disparador HTTP y la acción HTTP que envía el correo con Azure Communication Services, desde el remitente del taller. El flujo entra con su identidad administrada: no guarda contraseñas.

1. En Cloud Shell, desde la raíz del repositorio, ejecute `python3 app/logic_app/crear_remitente.py`. Crea el remitente, actualiza el flujo y le da permiso.
2. Abra la Logic App y copie la HTTP URL del disparador.
3. Pegue esa URL en `LOGIC_APP_URL` y reinicie la app. La URL es una clave: no la comparta ni la suba a GitHub.

### B. Notebook de Fabric

1. En el workspace, elija Import, Notebook, y suba `fabric/NB_TALLER_CORREOS.ipynb`.
2. Ejecute la celda 2, escriba en los tres campos la contraseña de Azure SQL, la URL de la Logic App y el correo de gerencia, y ejecute el resto. Las claves no quedan guardadas.
3. Envía los correos pendientes, trae el tipo de cambio y manda el reporte del KPI.

## Publicar en Azure App Service

1. Confirme la cuenta y la suscripción: `az login` y `az account show`.
2. Desde esta carpeta, cambie el nombre por uno único y ejecute:

       az webapp up --name taller-andino-XXXX --runtime "PYTHON:3.12" --sku F1 --location eastus

3. Use un solo proceso, porque la demo guarda sus datos en un archivo:

       az webapp config set --name taller-andino-XXXX --resource-group SU_GRUPO --startup-file "gunicorn --workers 1 --threads 4 --timeout 600 app:app"

4. En Settings, Environment variables, agregue `CLAVE_ADMIN`, `ADMIN_CORREO`, `MS_CLIENT_ID`, `SECRET_KEY` y la cadena de Azure SQL. No suba `configuracion.env`.

Sin Azure SQL, los datos vuelven a la muestra cuando la app se reinicia.

## Conectar Azure SQL

La app usa solo el esquema `taller`. No lee ni modifica los demás esquemas de la base.

1. Las 9 tablas ya están en `pucp`. Ejecute `sql/05_usuarios_azure.sql` para crear la tabla del login. En una base vacía, ejecute antes `sql/00_taller_completo.sql`.
2. Elija cómo entra la app a la base.

### En Azure App Service: sin contraseña (recomendado)

La app usa su identidad administrada. Azure la maneja y no hay ninguna clave que guardar. Necesita una cuenta que sea administradora de Microsoft Entra en el servidor SQL.

1. Active la identidad y copie el `principalId` que devuelve:

       az webapp identity assign --name SU_APP --resource-group SU_GRUPO --query principalId -o tsv

2. En la base `pucp`, cree su usuario con permiso solo sobre el esquema `taller`:

       CREATE USER [SU_APP] FROM EXTERNAL PROVIDER WITH OBJECT_ID = 'SU_PRINCIPAL_ID';
       GRANT SELECT, INSERT, UPDATE, DELETE ON SCHEMA::taller TO [SU_APP];

3. En Settings, Environment variables, agregue `AZURE_SQL_CONNECTION_STRING`:

       Driver={ODBC Driver 18 for SQL Server};Server=tcp:SU_SERVIDOR.database.windows.net,1433;Database=pucp;Authentication=ActiveDirectoryMsi;Encrypt=yes;

4. La app se reinicia. Arriba debe decir "Base conectada: Azure SQL".

### En su computadora: con usuario y contraseña

1. Ponga una contraseña en `sql/03_usuario_de_la_app.sql` y ejecútelo.
2. Instale `pip install pyodbc` y el ODBC Driver 18 for SQL Server.
3. En `configuracion.env`, complete esta línea con su contraseña y reinicie la app:

       AZURE_SQL_CONNECTION_STRING=Driver={ODBC Driver 18 for SQL Server};Server=tcp:SU_SERVIDOR.database.windows.net,1433;Database=pucp;Uid=taller_app;Pwd=SU_CLAVE;Encrypt=yes;

   Arriba debe decir "Base conectada: Azure SQL".

Nunca suba `configuracion.env` a GitHub.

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
