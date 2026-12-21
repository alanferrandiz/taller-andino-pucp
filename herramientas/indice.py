"""Pone el mismo índice lateral en todas las páginas del portafolio (docs/).

Uso: python herramientas/indice.py
Se puede ejecutar varias veces: reemplaza el índice anterior. documentar.py lo llama al terminar.
Los nombres de las secciones salen de los títulos de cada página; los de NOMBRES se escriben aquí.
"""
import html, re
from pathlib import Path
from PIL import Image

DOCS = Path(__file__).resolve().parent.parent / "docs"
APP = "https://taller-andino-pucp-ckfxamefctbsggh2.westus3-01.azurewebsites.net/"
# (archivo, nombre en el índice, qué contiene)
PAGINAS = [
    ("index", "Resumen del proyecto", "La empresa, el caso de negocio, la arquitectura y las cinco capas."),
    ("pantallas", "Pantallas de la aplicación", "Cada pantalla, con sus campos y botones explicados."),
    ("documentacion", "Documentación detallada", "Cómo usar la app, los diagramas, las tablas y las medidas."),
    ("fabric", "Microsoft Fabric", "Dataflow, pipeline, data warehouse, modelo y notebooks."),
    ("correos", "Correos automáticos", "Qué dispara cada correo y cómo se envía."),
    ("scripts-sql", "Scripts SQL", "Crear la base, llenarla y validarla."),
    ("operacion", "Conexión y costos", "Conexión a Azure SQL, tareas programadas y gasto mensual."),
    ("tecnica", "Guía técnica", "Código, rutas, publicación y problemas frecuentes."),
]
# Páginas cuyo índice no sale directo de sus títulos: (id, nombre) sección, (id, nombre, 1) subsección, (None, nombre) grupo
NOMBRES = {
    "index": [("empresa", "La empresa"), ("caso", "Caso de negocio"), ("proceso", "Proceso del negocio"), ("arquitectura", "Arquitectura"),
              (None, "Las cinco capas"), ("capa1", "1. Datos"), ("capa2", "2. ETL y automatización"), ("capa3", "3. Data warehouse"),
              ("capa4", "4. Presentación en Power BI"), ("indicador", "Indicadores", 1), ("tablero", "Dashboard", 1), ("historia", "Reporte con storytelling", 1),
              ("preguntas", "Diez preguntas de negocio", 1), ("reporte", "Páginas de detalle", 1), ("capa5", "5. Aplicación"),
              (None, "Cierre"), ("hallazgos", "Hallazgos"), ("conclusiones", "Conclusiones"), ("enlaces", "Enlaces")],
    "pantallas": [("lista", "Lista de pantallas"),
                  (None, "Acceso"), ("ingreso", "Ingreso"), ("mi-usuario", "Mi usuario"), ("clave", "Clave de seguridad"), ("sin-acceso", "Aviso de acceso restringido"), ("vista-asesor", "Vista de asesor"),
                  (None, "El proyecto"), ("caso", "Caso de negocio"), ("arquitectura", "Arquitectura"), ("modelo", "Modelo de datos"), ("hallazgos", "Hallazgos"),
                  (None, "Operación"), ("inicio", "Inicio"), ("proceso", "Diagrama de proceso"), ("clientes", "Clientes"), ("nueva", "Nueva orden"), ("ordenes", "Órdenes"), ("detalle", "Detalle de la orden"),
                  ("maestras", "Tablas maestras"), ("automatizaciones", "Automatizaciones"), ("correo", "Vista del correo"), ("usuarios", "Usuarios"), ("datos", "Base de datos"),
                  (None, "Reportes y dashboards"), ("indicador", "Fichas de indicadores"), ("dashboard", "Dashboard"), ("graficos", "Gráficos"), ("preguntas", "Preguntas de negocio"), ("reporte", "Reporte de órdenes"), ("powerbi", "Reporte Power BI")],
}
TITULO = re.compile(r'<section[^>]*\bid="([\w-]+)"[^>]*><h2[^>]*>(.*?)</h2>|<h3 id="([\w-]+)"[^>]*>(.*?)</h3>', re.S)

def secciones(pagina, texto):
    if pagina in NOMBRES: lista = NOMBRES[pagina]
    else: lista = [(a, re.sub("<.*?>", "", b)) if a else (c, re.sub("<.*?>", "", d), 1) for a, b, c, d in TITULO.findall(texto)]
    for s in lista: assert s[0] is None or f'id="{s[0]}"' in texto, f"{pagina}.html no tiene la sección {s[0]}"
    return lista

def lateral(actual, todas):
    r = ['<!--indice--><button id="ver-indice" type="button" aria-expanded="false" aria-controls="indice">Índice</button>'
         '<div id="indice" role="navigation" aria-label="Índice del portafolio"><div class="tope"><a class="casa" href="index.html">Taller Andino</a>'
         f'<p class="ya"><a href="{APP}">Abrir la aplicación</a><a href="{"" if actual == "documentacion" else "documentacion.html"}#uso">Cómo entrar</a></p>'
         '<label for="filtro">Buscar una sección</label><input id="filtro" type="search" placeholder="Ej.: costos, clientes, pipeline" autocomplete="off"></div><div class="arbol">']
    for p, nombre, _ in PAGINAS:
        base = "" if p == actual else f"{p}.html"
        r.append(f'<details{" open" if p == actual else ""}{" class=aqui" if p == actual else ""}><summary>{nombre}</summary><div>')
        r.append(f'<a class="todo" href="{base or "#"}">Inicio de esta página</a>')
        for s in todas[p]:
            t = s[1] if "&" in s[1] else html.escape(s[1])
            r.append(f"<span>{t}</span>" if s[0] is None else f'<a{" class=sub" if len(s) > 2 else ""} href="{base}#{s[0]}">{t}</a>')
        r.append("</div></details>")
    return "".join(r) + '<p id="nada" hidden>Ninguna sección coincide. Pruebe con otra palabra.</p></div></div><!--/indice-->'

def medidas(t):
    """Escribe el tamaño de cada imagen: sin él, la página se mueve al cargar y el índice cae en otro lugar."""
    def pone(m):
        if " width=" in m[0]: return m[0]
        f = DOCS / m[1]
        if not f.exists(): return m[0]
        w, h = Image.open(f).size
        return m[0][:-1] + f' width="{w}" height="{h}">'
    return re.sub(r'<img [^>]*?src="([^"]+)"[^>]*>', pone, t)

def main():
    textos = {p: (DOCS / f"{p}.html").read_text(encoding="utf-8") for p, *_ in PAGINAS}
    todas = {p: secciones(p, t) for p, t in textos.items()}
    for p, t in textos.items():
        t = re.sub(r"<!--indice-->.*?<!--/indice-->", "", t, flags=re.S)
        t = re.sub(r'<nav aria-label="(?:Secciones|Pantallas)">.*?</nav>', "", t, flags=re.S)       # índice anterior
        t = re.sub(r'<p style="margin:0;font-size:17px">.*?</p>(?=</header>)', "", t, flags=re.S)    # enlaces repetidos de la portada
        t = re.sub(r'<script>document\.querySelectorAll\("\.ir a"\).*?</script>', "", t, flags=re.S)
        t = t.replace('<link rel="stylesheet" href="indice.css">', "").replace('<script src="indice.js"></script>', "")
        t = t.replace("</head>", '<link rel="stylesheet" href="indice.css"></head>', 1).replace("<body>", "<body>" + lateral(p, todas), 1)
        t = t.replace("</body>", '<script src="indice.js"></script></body>', 1)
        if p == "index":
            filas = "".join(f'<li><a href="{q}.html">{n}</a><span>{d}</span></li>' for q, n, d in PAGINAS[1:])
            t = re.sub(r"<!--guia-->.*?<!--/guia-->", "", t, flags=re.S)
            t = t.replace("<main>", f'<main><!--guia--><section id="paginas"><h2>¿Qué quiere revisar?</h2><ul class="paginas">{filas}</ul></section><!--/guia-->', 1)
        (DOCS / f"{p}.html").write_text(medidas(t), encoding="utf-8")
    print("índice:", sum(len([s for s in x if s[0]]) for x in todas.values()), "secciones en", len(PAGINAS), "páginas")

if __name__ == "__main__": main()
