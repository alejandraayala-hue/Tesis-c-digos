"""Limpieza de una entrega anual del ERP. Solo requiere Python 3.10+."""
import argparse
import csv
import gzip
import re
import sqlite3
import tempfile
from contextlib import closing
from datetime import datetime
from functools import lru_cache
from pathlib import Path

FACTURA = "id_factura fecha_compra hora_compra id_cliente medio_pago total_factura estado".split()
DETALLE = "id_factura item cod_producto codigo_barras cantidad precio_unitario descuento total_linea".split()
ROOT = Path(__file__).resolve().parents[1]


@lru_cache(maxsize=65536)
def partes(entera, decimal, escala):
    if not re.fullmatch(r"-?\d+", entera) or not re.fullmatch(r"\d{%d}" % escala, decimal):
        raise ValueError("decimal inválido")
    return int(entera + decimal)


@lru_cache(maxsize=65536)
def numero(texto, escala):
    if not re.fullmatch(r"-?\d+([.,]\d{1,%d})?" % escala, texto):
        raise ValueError("número vacío o inválido")
    entera, _, fraccion = texto.replace(",", ".").partition(".")
    return partes(entera, fraccion.ljust(escala, "0"), escala)


def decodificar(campos, escalas):
    if len(campos) == len(escalas):
        return tuple(numero(x, e) for x, e in zip(campos, escalas))
    opciones = {0: [()]}
    for escala in escalas:
        siguientes = {}
        for i, prefijos in opciones.items():
            if i >= len(campos):
                continue
            lecturas = []
            if campos[i] == "0":
                lecturas.append((i + 1, 0))
            if i + 1 < len(campos):
                try:
                    lecturas.append((i + 2, partes(campos[i], campos[i+1], escala)))
                except ValueError:
                    pass
            for fin, valor in lecturas:
                siguientes.setdefault(fin, []).extend(p + (valor,) for p in prefijos)
        opciones = siguientes
    soluciones = set(opciones.get(len(campos), []))
    if len(soluciones) != 1:
        raise ValueError("decimales ambiguos o incompletos")
    return soluciones.pop()


def valores_detalle(a):
    # La disposición más frecuente tiene descuento 0 sin decimales. Solo
    # puede existir otra lectura si hay otro cero entero en los campos.
    if len(a)==11 and a[8]=="0" and "0" not in (a[4],a[6],a[10]) and a[9]!="0":
        return partes(a[4],a[5],4), partes(a[6],a[7],2), 0, partes(a[9],a[10],2)
    return decodificar(a[4:], (4,2,2,2))


@lru_cache(maxsize=4096)
def fecha_iso(valor):
    for patron in ("%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(valor, patron).date().isoformat()
        except ValueError:
            continue
    raise ValueError("fecha inválida")


def filas(path, encabezado):
    with path.open("rb") as f:
        cod = "utf-16" if f.read(2) in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
    with path.open(encoding=cod, newline="") as f:
        delimitador = ";" if ";" in f.readline() else ","
        f.seek(0)
        r = csv.reader(f, delimiter=delimitador, strict=True)
        if next(r, []) != encabezado:
            raise ValueError(f"Encabezado inesperado en {path}")
        for i, row in enumerate(r, 1):
            yield i, [x.strip() for x in row]


def exportar(db, carpeta, nombre, consulta, comprimir=False):
    path = carpeta / (nombre + (".csv.gz" if comprimir else ".csv"))
    opener = gzip.open if comprimir else open
    kwargs = {"compresslevel": 1} if comprimir else {}
    with opener(path, "wt", encoding="utf-8-sig", newline="", **kwargs) as f:
        w = csv.writer(f, delimiter=";")
        cur = db.execute(consulta)
        w.writerow([x[0] for x in cur.description])
        w.writerows(cur)


def procesar(anio, entrada, destino):
    archivos = sorted(entrada.glob("facturas*.csv"))
    cab = [p for p in archivos if "det" not in p.name]
    det = [p for p in archivos if "det" in p.name]
    if not cab or not det:
        raise ValueError("Se necesitan cabeceras y detalles del mismo año.")
    if destino.exists():
        raise FileExistsError(f"Elegí otra salida. Ya existe {destino}")
    destino.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destino.parent) as tmp:
        carpeta = Path(tmp)/"salida"
        carpeta.mkdir()
        with closing(sqlite3.connect(Path(tmp)/"trabajo.db")) as db:
            db.executescript("""
            CREATE TABLE f(id TEXT PRIMARY KEY,fecha TEXT,total_cent INTEGER,estado TEXT);
            CREATE TABLE d(id TEXT,item TEXT,producto TEXT,barras TEXT,cantidad_10000 INTEGER,
             precio_cent INTEGER,descuento_cent INTEGER,importe_cent INTEGER,archivo TEXT,registro INTEGER);
            CREATE TABLE incidencia(id TEXT,archivo TEXT,registro INTEGER,motivo TEXT);
            """)
            for path in cab:
                for i,a in filas(path,FACTURA):
                    # Una cabecera inválida o repetida impide delimitar el universo.
                    try:
                        fecha=fecha_iso(a[1])
                        if not a[0] or fecha[:4]!=str(anio) or len(a) not in (7,8):
                            raise ValueError("clave, año o campos inválidos")
                        total,=decodificar(a[5:-1],(2,))
                        db.execute("INSERT INTO f VALUES (?,?,?,?)",(a[0],fecha,total,a[-1]))
                    except (ValueError, IndexError, sqlite3.IntegrityError) as exc:
                        raise ValueError(f"{path.name}, registro {i}: {exc}") from exc
            for path in det:
                batch=[]
                for i,a in filas(path,DETALLE):
                    try:
                        if len(a)<8 or not all(a[:3]):
                            raise ValueError("clave o campos incompletos")
                        batch.append((*a[:4],*valores_detalle(a),path.name,i))
                    except ValueError as exc:
                        db.execute("INSERT INTO incidencia VALUES (?,?,?,?)",
                                   (a[0] if a else "",path.name,i,str(exc)))
                    if len(batch)>=25000:
                        db.executemany("INSERT INTO d VALUES (?,?,?,?,?,?,?,?,?,?)",batch)
                        batch.clear()
                db.executemany("INSERT INTO d VALUES (?,?,?,?,?,?,?,?,?,?)",batch)
            db.executescript("""
            CREATE INDEX ix_d ON d(id,item);
            CREATE INDEX ix_error ON incidencia(id);
            CREATE TABLE repetida AS SELECT id,item,MIN(rowid) primera,COUNT(*) copias,
             (MIN(producto)!=MAX(producto) OR MIN(barras)!=MAX(barras)
             OR MIN(cantidad_10000)!=MAX(cantidad_10000) OR MIN(precio_cent)!=MAX(precio_cent)
             OR MIN(descuento_cent)!=MAX(descuento_cent) OR MIN(importe_cent)!=MAX(importe_cent)) conflicto
             FROM d GROUP BY id,item HAVING COUNT(*)>1;
            CREATE UNIQUE INDEX ix_rep ON repetida(id,item);
            CREATE VIEW unicas AS SELECT d.* FROM d LEFT JOIN repetida r USING(id,item)
             WHERE r.primera IS NULL OR r.primera=d.rowid;
            CREATE TABLE suma AS SELECT id,COUNT(*) lineas,SUM(importe_cent) detalle_cent FROM unicas GROUP BY id;
            CREATE UNIQUE INDEX ix_suma ON suma(id);
            CREATE TABLE control AS SELECT f.*,s.lineas,s.detalle_cent,
             CASE WHEN EXISTS(SELECT 1 FROM incidencia e WHERE e.id=f.id) THEN 'lectura'
                  WHEN s.id IS NULL THEN 'sin_detalle'
                  WHEN EXISTS(SELECT 1 FROM repetida r WHERE r.id=f.id AND conflicto) THEN 'item_conflictivo'
                  WHEN s.detalle_cent!=f.total_cent THEN 'descuadre' ELSE 'conciliada' END resultado
             FROM f LEFT JOIN suma s USING(id);
            CREATE UNIQUE INDEX ix_c ON control(id);
            """)
            exportar(db,carpeta,"lineas_conciliadas","""SELECT c.fecha,u.* FROM unicas u
                     JOIN control c USING(id) WHERE c.resultado='conciliada'""",True)
            exportar(db,carpeta,"control_tickets","SELECT * FROM control",True)
            exportar(db,carpeta,"incidencias","SELECT * FROM incidencia")
            exportar(db,carpeta,"items_repetidos","SELECT * FROM repetida")
            exportar(db,carpeta,"sin_cabecera","SELECT s.* FROM suma s LEFT JOIN f USING(id) WHERE f.id IS NULL")
            exportar(db,carpeta,"resumen_mensual","""SELECT substr(fecha,1,7) mes,resultado,
                     count(*) tickets,sum(total_cent) importe_cabecera_cent FROM control GROUP BY 1,2""")
        carpeta.rename(destino)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("anio",type=int,choices=range(2019,2027))
    p.add_argument("--entrada",type=Path)
    p.add_argument("--salida",type=Path)
    a=p.parse_args()
    procesar(a.anio,a.entrada or ROOT/"originales"/str(a.anio),
             a.salida or ROOT/"resultados"/str(a.anio))
