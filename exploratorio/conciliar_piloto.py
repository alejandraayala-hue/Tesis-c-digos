"""Ejecutar: python3 conciliar.py CARPETA_CSV AAAA-MM CARPETA_NUEVA (2019–2021)."""
import csv
import sqlite3
import sys
from pathlib import Path
from limpiar import normalize, cents

def main(src, month, dest):
    year = month[:4]
    dest.mkdir(parents=True, exist_ok=False)
    db = sqlite3.connect(dest/'ventas.sqlite')
    db.executescript("""
    CREATE TABLE factura(id TEXT PRIMARY KEY, fecha TEXT, total_cent INTEGER, estado TEXT);
    CREATE TABLE producto(id TEXT PRIMARY KEY, nombre TEXT, categoria TEXT, familia TEXT, unidad TEXT);
    CREATE TABLE linea(id TEXT,item TEXT,producto TEXT,cantidad TEXT,precio TEXT,descuento TEXT,total_cent INTEGER);
    """)
    products = {}
    with (src/'productos.csv').open(encoding='utf-16',newline='') as f:
        rows = csv.reader(f)
        next(rows)
        for r in rows:
            key = r[0].strip()
            try:
                v = normalize('productos',[s.strip() for s in r])
                fields = (v[2],v[3],v[4],v[6])
            except ValueError:
                fields = (None,)*4
            if key in products and products[key]!=fields:
                fields = (None,)*4
            products[key] = fields
    tickets = set()
    with (src/f'facturas_{year}_ene_dic.csv').open(encoding='utf-16',newline='') as f:
        rows = csv.reader(f)
        next(rows)
        for r in rows:
            if r[1][3:] != month[5:]+'/'+year:
                continue
            a=normalize('facturas',r)
            tickets.add(a[0])
            db.execute('INSERT INTO factura VALUES (?,?,?,?)',(a[0],a[1],cents(a[5]),a[6]))
    if not tickets:
        raise ValueError('Sin cabeceras en el período solicitado')
    errors = set()
    used = set()
    with (dest/'incidencias_lectura.csv').open('w',newline='') as log:
        w=csv.writer(log)
        w.writerow(['archivo','registro','id_factura','motivo'])
        for path in sorted(src.glob(f'facturas_det_{year}_*.csv')):
            with path.open(encoding='utf-16',newline='') as f:
                next(f)
                for i,row in enumerate(f,1):
                    key=row.partition(',')[0]
                    if key not in tickets:
                        continue
                    try:
                        a=normalize('facturas_detalle',next(csv.reader([row])))
                        if not all(a[j] for j in (1,2,4,7)):
                            raise ValueError('campo requerido vacío')
                    except ValueError as exc:
                        errors.add(key)
                        w.writerow([path.name,i,key,str(exc)])
                        continue
                    used.add(a[2])
                    db.execute('INSERT INTO linea VALUES (?,?,?,?,?,?,?)',(key,a[1],a[2],a[4],a[5],a[6],cents(a[7])))
    db.executemany('INSERT INTO producto VALUES (?,?,?,?,?)',[(k,*products[k]) for k in used if k in products])
    db.execute('CREATE TABLE error(id TEXT PRIMARY KEY)')
    db.executemany('INSERT INTO error VALUES (?)',[(k,) for k in errors])
    db.executescript("""
    CREATE INDEX ix_linea ON linea(id,item);
    CREATE TABLE control AS
    SELECT f.*,count(l.id) lineas,sum(l.total_cent) detalle_cent,
      sum(l.total_cent)-f.total_cent diferencia_cent,
      CASE WHEN e.id IS NOT NULL THEN 'error_lectura'
      WHEN count(l.id)=0 THEN 'sin_detalle'
      WHEN count(l.id)!=count(distinct l.item) THEN 'item_repetido'
      WHEN sum(l.total_cent)!=f.total_cent OR f.total_cent IS NULL THEN 'diferencia'
      ELSE 'conciliada' END resultado
    FROM factura f LEFT JOIN linea l USING(id) LEFT JOIN error e USING(id) GROUP BY f.id;
    CREATE UNIQUE INDEX ix_control ON control(id);
    """)
    def export(name,query):
        rows=db.execute(query)
        with (dest/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as out:
            w=csv.writer(out); w.writerow([c[0] for c in rows.description]); w.writerows(rows)
    export('facturas_a_revisar',"SELECT * FROM control WHERE resultado!='conciliada'")
    export('resumen','SELECT resultado,count(*) tickets,sum(lineas) lineas,sum(total_cent) cabecera_cent,sum(detalle_cent) detalle_cent,sum(abs(diferencia_cent)) diferencia_absoluta_cent FROM control GROUP BY resultado')
    export('indicadores_producto',"""SELECT l.producto codigo,p.nombre,p.categoria,p.familia,p.unidad,
      count(distinct l.id) tickets,count(*) lineas,round(sum(cast(cantidad AS REAL)),4) cantidad,
      sum(l.total_cent) venta_cent FROM linea l JOIN control c USING(id)
      LEFT JOIN producto p ON p.id=l.producto WHERE c.resultado='conciliada'
      GROUP BY l.producto ORDER BY venta_cent DESC""")
    export('cobertura_productos',"""SELECT CASE WHEN p.id IS NULL THEN 'sin_codigo_en_maestro'
      WHEN p.nombre IS NULL THEN 'codigo_sin_ficha_interpretable' ELSE 'con_ficha' END cobertura,
      count(distinct l.producto) productos,count(*) lineas,sum(l.total_cent) venta_cent
      FROM linea l JOIN control c USING(id) LEFT JOIN producto p ON p.id=l.producto
      WHERE c.resultado='conciliada' GROUP BY 1""")
    db.commit()
    db.close()
if __name__=='__main__':
    main(Path(sys.argv[1]),sys.argv[2],Path(sys.argv[3]))
