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
