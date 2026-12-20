r_ = urllib.request.Request('https://api.github.com/repos/alanferrandiz/taller-andino-pucp/contents/app/fabric/crear_informe.py?ref=preguntas-powerbi', headers={'Accept': 'application/vnd.github.raw'})
codigo_ = urllib.request.urlopen(r_).read().decode()
for NOMBRE in globals().get('QUE', ['Taller Andino PRUEBA']):
    exec(codigo_)
