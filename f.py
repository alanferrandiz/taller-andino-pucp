r_ = urllib.request.Request('https://api.github.com/repos/alanferrandiz/taller-andino-pucp/contents/app/fabric/crear_informe.py?ref=preguntas-powerbi', headers={'Accept': 'application/vnd.github.raw'})
codigo_ = urllib.request.urlopen(r_).read().decode()
for NOMBRE in ['Taller Andino PRUEBA']:
    exec(codigo_)
# Inventario para la documentación. Solo lee.
import re
print('ELEMENTOS')
for x in c.get(f'/v1/workspaces/{ws}/items').json()['value']: print(' ', x['type'], '|', x['displayName'], '|', x.get('description', ''))
d = c.post(ruta + '/getDefinition', lro_wait=True).json()['definition']
for p_ in d['parts']:
    t = base64.b64decode(p_['payload']).decode('utf-8-sig')
    if p_['path'].endswith('hecho_ordenes.tmdl'): print('\n'.join(l for l in t.split('\n') if re.match(r'\t(measure|column)|\t\t(formatString|dataType|lineageTag)', l) and 'lineageTag' not in l and not re.search(r"'(Color|Valor|Ganador|Respuesta) \d", l)))
    elif 'relationships' in p_['path'] or p_['path'].endswith('model.tmdl') or p_['path'].endswith('expressions.tmdl'): print(p_['path'], t)
for tipo, nombre in [('DataPipeline', 'PL_REFRESH_TABLAS'), ('Dataflow', 'DF_TALLER')]:
    try:
        i_ = [x['id'] for x in c.get(f'/v1/workspaces/{ws}/items').json()['value'] if x['displayName'] == nombre][0]
        for p_ in c.post(f'/v1/workspaces/{ws}/items/{i_}/getDefinition', lro_wait=True).json()['definition']['parts']: print('##', nombre, p_['path'], '\n', base64.b64decode(p_['payload']).decode('utf-8-sig')[:9000])
        print('## horarios', c.get(f'/v1/workspaces/{ws}/items/{i_}/jobs/' + ('Pipeline' if tipo == 'DataPipeline' else 'Refresh') + '/schedules').text[:1500])
        print('## ejecuciones', c.get(f'/v1/workspaces/{ws}/items/{i_}/jobs/instances').text[:1500])
    except Exception as e: print(nombre, type(e).__name__, str(e)[:500])
try:
    import notebookutils
    w_ = notebookutils.data.connect_to_artifact('TALLER_WH')
    t_ = w_.query("SELECT TABLE_SCHEMA s, TABLE_NAME t, TABLE_TYPE y FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_SCHEMA NOT IN ('sys','queryinsights','INFORMATION_SCHEMA') ORDER BY 1,2")
    for f_ in t_.itertuples():
        n_ = w_.query(f'SELECT COUNT(*) n FROM [{f_.s}].[{f_.t}]')['n'][0]
        k_ = w_.query(f"SELECT COLUMN_NAME n, DATA_TYPE d FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_SCHEMA='{f_.s}' AND TABLE_NAME='{f_.t}' ORDER BY ORDINAL_POSITION")
        print('TABLA', f_.s, f_.t, f_.y, n_, ', '.join(k_['n'] + ' ' + k_['d']))
    print(w_.query("SELECT ROUTINE_NAME n, ROUTINE_TYPE t FROM INFORMATION_SCHEMA.ROUTINES WHERE ROUTINE_SCHEMA = 'dbo'").to_string())
except Exception as e: print('WH', type(e).__name__, str(e)[:500])
