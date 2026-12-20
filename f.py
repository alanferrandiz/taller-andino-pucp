r_ = urllib.request.Request('https://api.github.com/repos/alanferrandiz/taller-andino-pucp/contents/app/fabric/crear_informe.py?ref=preguntas-powerbi', headers={'Accept': 'application/vnd.github.raw'})
codigo_ = urllib.request.urlopen(r_).read().decode()
for NOMBRE in ['Taller Andino PRUEBA', 'Taller Andino']:
    exec(codigo_)
# Cuenta las filas del almacén para la documentación. Solo lee.
import com.microsoft.spark.fabric
for t_ in ['taller asesores', 'taller clientes', 'taller servicios', 'taller vehiculos', 'taller ordenes', 'taller orden_detalle', 'taller pagos', 'taller orden_eventos', 'dim_asesor', 'dim_servicio', 'dim_vehiculo', 'dim_fecha', 'hecho_ordenes', 'hecho_servicios']:
    try:
        d_ = spark.read.synapsesql(f'TALLER_WH.dbo.{t_}'); print('TABLA', t_, d_.count(), d_.dtypes)
    except Exception as e: print('TABLA', t_, type(e).__name__, str(e)[:200])
