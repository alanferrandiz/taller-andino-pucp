"""Acceso a datos. Sin configurar nada usa SQLite (taller.db).
Si existe AZURE_SQL_CONNECTION_STRING, usa Azure SQL con las mismas consultas.
"""
import os, random, re, sqlite3
from collections import deque
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

AQUI = Path(__file__).parent
CONFIG = AQUI / "configuracion.env"
if CONFIG.exists():      # claves locales; las variables ya definidas en el sistema mandan
    for linea in CONFIG.read_text(encoding="utf-8-sig").splitlines():
        k, igual, v = linea.partition("=")
        if igual and v.strip() and not k.strip().startswith("#"): os.environ.setdefault(k.strip(), v.strip())
CADENA = os.environ.get("AZURE_SQL_CONNECTION_STRING")
ES_AZURE = bool(CADENA)
ARCHIVO = Path(os.environ.get("TALLER_DB", AQUI / "taller.db"))
SCRIPT = AQUI / "sql" / "01_tablas_azure_sql.sql"
USUARIOS = AQUI / "sql" / "04_usuarios.sql"
TABLAS = ["clientes", "vehiculos", "asesores", "servicios", "ordenes",
          "orden_detalle", "pagos", "orden_eventos", "notificaciones"]
ESQUEMA = "taller"   # en Azure SQL todo vive en este esquema, separado del resto de la base
_TABLA = re.compile(r"\b(FROM|JOIN|INTO|UPDATE|TABLE|REFERENCES)\s+(" + "|".join(TABLAS + ["usuarios"]) + r")\b")


def con_esquema(sql):
    return _TABLA.sub(rf"\1 {ESQUEMA}.\2", sql) if ES_AZURE else sql


BITACORA = deque(maxlen=14)   # últimas escrituras, para mostrarlas en clase


def ahora():
    return datetime.now(timezone(timedelta(hours=-5))).replace(tzinfo=None, microsecond=0)


def txt(f):
    return f.strftime("%Y-%m-%d %H:%M:%S")


def _normal(v):
    if isinstance(v, Decimal): return float(v)
    if isinstance(v, (datetime, date)): return str(v)[:19]
    return v


class Base:
    def __init__(self, registrar=True):
        self.registrar = registrar
        self.pendientes = []
        if ES_AZURE:
            import pyodbc
            self.con = pyodbc.connect(CADENA, timeout=30)
        else:
            self.con = sqlite3.connect(ARCHIVO, timeout=15)
            self.con.execute("PRAGMA foreign_keys = ON")

    def filas(self, sql, *p, maximo=None):
        c = self.con.cursor(); c.execute(con_esquema(sql), p)
        cols = [d[0] for d in c.description]
        datos = c.fetchmany(maximo) if maximo else c.fetchall()
        return [{k: _normal(v) for k, v in zip(cols, f)} for f in datos]

    def una(self, sql, *p):
        r = self.filas(sql, *p, maximo=1)
        return r[0] if r else None

    def _anota(self, sql, p):
        if self.registrar:
            partes = iter(p)
            visible = re.sub(r"\?", lambda _: "NULL" if (x := next(partes)) is None else repr(x), sql)
            self.pendientes.append((ahora().strftime("%H:%M:%S"), visible))

    def ejecutar(self, sql, *p):
        sql = con_esquema(sql)
        c = self.con.cursor(); c.execute(sql, p); self._anota(sql, p)
        return c.rowcount

    def insertar(self, tabla, **d):
        cols, marcas = ", ".join(d), ", ".join("?" * len(d))
        base = con_esquema(f"INSERT INTO {tabla} ({cols})")
        c = self.con.cursor(); v = tuple(d.values())
        if ES_AZURE:
            c.execute(f"{base} OUTPUT INSERTED.id VALUES ({marcas})", v); nuevo = int(c.fetchone()[0])
        else:
            c.execute(f"{base} VALUES ({marcas})", v); nuevo = c.lastrowid
        self._anota(f"{base} VALUES ({marcas})", v)
        return nuevo

    def confirmar(self):
        self.con.commit()
        BITACORA.extendleft(self.pendientes); self.pendientes = []

    def cerrar(self):
        self.con.close()


def crear_tablas(b, script=SCRIPT):
    s = re.sub(r"--[^\n]*", "", script.read_text(encoding="utf-8"))
    if not ES_AZURE:
        s = s.replace("INT IDENTITY(1,1) PRIMARY KEY", "INTEGER PRIMARY KEY AUTOINCREMENT")
    elif script == SCRIPT:
        b.con.cursor().execute(f"CREATE SCHEMA {ESQUEMA}")
    for orden in filter(str.strip, s.split(";")):
        b.con.cursor().execute(con_esquema(orden))


SERVICIOS = [("Mantenimiento 5 000 km", 280, 0), ("Mantenimiento 10 000 km", 420, 0),
             ("Mantenimiento 20 000 km", 690, 0), ("Cambio de pastillas de freno", 350, 0),
             ("Cambio de batería", 480, 0), ("Diagnóstico electrónico", 120, 0),
             ("Alineamiento y balanceo", 50, 1), ("Protección anticorrosiva", 150, 1),
             ("Limpieza de inyectores", 180, 1), ("Cambio de plumillas", 60, 1)]
ASESORES = [("Lucía Paredes", .80), ("Marco Salinas", .45), ("Diana Torres", .22)]


def cargar_muestra(b, dias=167):
    """Seis meses de órdenes ficticias, siempre terminando en el día de hoy."""
    from plantillas import POR_EVENTO
    from proceso import CORREOS
    r = random.Random(2026); fin = ahora()
    servs = [(b.insertar("servicios", nombre=n, precio=p, es_adicional=a), p, a) for n, p, a in SERVICIOS]
    ases = [(b.insertar("asesores", nombre=n), prob, n) for n, prob in ASESORES]
    princ, extra = [s for s in servs if not s[2]], [s for s in servs if s[2]]
    nombres = "Ana Bruno Carla Darío Elena Fabián Gabriela Hernán Inés Joaquín Karina Leonardo Mónica Néstor Olga Pablo Regina Saúl Teresa Úrsula".split()
    apellidos = "Alarcón Benites Cáceres Delgado Espinoza Figueroa Guzmán Huerta Ibarra Landa Medina Navarro Ochoa Palacios Robles".split()
    autos = [("Toyota", "Yaris"), ("Toyota", "Corolla"), ("Hyundai", "Accent"), ("Kia", "Rio"),
             ("Nissan", "Versa"), ("Suzuki", "Swift"), ("Mazda", "3"), ("Chevrolet", "Onix")]
    cli = []
    for i in range(130):
        n = f"{nombres[i % 20]} {apellidos[(i * 7 + i // 20) % 15]}"
        correo = f"cliente{i+1:03d}@example.com"
        cid = b.insertar("clientes", documento=str(40000001 + i * 137), nombre=n, correo=correo,
                         telefono=f"900 000 {i+1:03d}", creado=txt(fin - timedelta(days=dias)))
        m = autos[r.randrange(8)]; placa = f"{'ABCDEFGH'[i % 8]}{'KLMNP'[i % 5]}{'RSTV'[i % 4]}-{100+i}"
        auto = dict(placa=placa, marca=m[0], modelo=m[1], anio=r.randint(2014, 2025))
        cli.append((b.insertar("vehiculos", cliente_id=cid, **auto), n, correo, auto))

    def abierto(f):          # el taller atiende de 8:00 a 19:00, de lunes a sábado
        if f.hour >= 19 or f.hour < 8:
            f = (f + timedelta(hours=5)).replace(hour=r.randint(8, 11))
        return f + timedelta(days=1) if f.weekday() == 6 else f

    def orden(t, hasta=None):
        v, n, correo, auto = r.choice(cli); a = r.choices(ases, [32, 35, 33])[0]
        lista = [r.choices(princ, [30, 28, 14, 14, 6, 8])[0]]
        if r.random() < a[1]: lista += r.sample(extra, r.choice([1, 1, 2]))
        total = sum(s[1] for s in lista)
        pasos = [("COTIZADA", t, a[2])]
        if not hasta and r.random() < .12:
            pasos.append(("RECHAZADA", t + timedelta(minutes=r.randint(15, 90)), "Cliente"))
        else:
            t1 = t + timedelta(minutes=r.randint(10, 60)); t2 = abierto(t1 + timedelta(hours=r.uniform(3, 14)))
            t3 = abierto(t2 + timedelta(hours=r.uniform(.5, 4))); t4 = t3 + timedelta(minutes=r.randint(5, 40))
            pasos += [("EN_TALLER", t1, "Cliente"), ("LISTA", t2, "Taller"), ("PAGADA", t3, "Cliente"), ("ENTREGADA", t4, a[2])]
        if hasta:            # deja una orden detenida en ese paso, para la demostración
            pasos = pasos[:[p[0] for p in pasos].index(hasta) + 1]
            pasos = [(e, fin - timedelta(minutes=25 * (len(pasos) - i)), q) for i, (e, _, q) in enumerate(pasos)]
        pasos = [p for p in pasos if p[1] <= fin]
        est = pasos[-1][0]
        o = b.insertar("ordenes", vehiculo_id=v, asesor_id=a[0], estado=est, notas=None, ingreso=txt(pasos[0][1]),
                       entrega=txt(pasos[-1][1]) if est == "ENTREGADA" else None)
        for s in lista: b.insertar("orden_detalle", orden_id=o, servicio_id=s[0], precio=s[1])
        for e, f, q in pasos:
            b.insertar("orden_eventos", orden_id=o, estado=e, quien=q, fecha=txt(f))
            if e == "PAGADA":
                b.insertar("pagos", orden_id=o, monto=total, medio=r.choice(["Tarjeta", "Yape", "Transferencia", "Efectivo"]), fecha=txt(f))
            if e in CORREOS:
                x, m, _ = POR_EVENTO[e]({**auto, "orden": o, "cliente": n, "asesor": a[2], "total": total, "pagado": total, "medio": "", "fecha_pago": "", "servicios": []})
                b.insertar("notificaciones", orden_id=o, para=correo, asunto=x, evento=e, canal=CORREOS[e][0], estado="SIMULADO", detalle="Dato de muestra", fecha=txt(f), mensaje=m)

    inicio = (fin - timedelta(days=dias)).replace(minute=0, second=0)
    for d in range(dias + 1):
        dia = inicio + timedelta(days=d)
        if dia.weekday() == 6: continue
        for _ in range(r.choice([1, 2, 2, 3, 3])):
            t = dia.replace(hour=r.randint(8, 12), minute=r.randrange(60))
            if t <= fin: orden(t)
    for e in ("PAGADA", "LISTA", "EN_TALLER", "COTIZADA", "COTIZADA"): orden(fin, e)


def preparar(reiniciar=False):
    """Crea y llena la base local si aún no existe. No toca Azure SQL."""
    if ES_AZURE: return
    if reiniciar and ARCHIVO.exists():
        b = Base(False)
        for t in ["usuarios"] + TABLAS[::-1]: b.con.execute(f"DROP TABLE IF EXISTS {t}")
        b.con.commit(); b.cerrar(); BITACORA.clear()
    b = Base(False)
    if not b.una("SELECT name FROM sqlite_master WHERE name = 'ordenes'"):
        crear_tablas(b); cargar_muestra(b); b.con.commit()
    u = b.una("SELECT sql FROM sqlite_master WHERE name = 'usuarios'")
    if u and "'ASESOR'" not in u["sql"]: b.con.execute("DROP TABLE usuarios"); u = None      # versión anterior, con rol Cliente
    if not u: crear_tablas(b, USUARIOS); b.con.commit()
    b.cerrar()


if __name__ == "__main__":
    if ES_AZURE:
        b = Base(False); crear_tablas(b); crear_tablas(b, USUARIOS); cargar_muestra(b); b.con.commit(); b.cerrar()
        print("Tablas y datos de muestra cargados en Azure SQL.")
    else:
        preparar(True); print("Base local lista:", ARCHIVO)
