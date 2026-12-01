"""Python 3.10+. Uso: python3 limpiar.py carpeta_csv carpeta_salida_nueva"""
import argparse
import csv
import json
import re
import sqlite3
import tempfile
from collections import Counter
from contextlib import closing
from datetime import datetime
from decimal import Decimal
from functools import lru_cache
from pathlib import Path

HEADERS = {
    'productos': 'codigo_interno codigo_barras nombre categoria sub_categoria marca unidad_medida precio',
    'clientes': 'id_cliente fecha_nacimiento genero localidad',
    'facturas': 'id_factura fecha_compra hora_compra id_cliente medio_pago total_factura estado',
    'facturas_detalle': 'id_factura item cod_producto codigo_barras cantidad precio_unitario descuento total_linea',
}
NUMBER = re.compile(r'[+-]?\d+(?:[.,]\d+)?')

def decimal_text(value, places):
    if not value:
        return ''
    if not NUMBER.fullmatch(value):
        raise ValueError('número inválido')
    value = value.replace(',', '.')
    if len(value.partition('.')[2]) > places:
        raise ValueError('precisión inesperada')
    return format(Decimal(value), f'.{places}f')

def combine(parts, places):
    if len(parts) == 1:
        return decimal_text(parts[0], places)
    if (len(parts) == 2 and re.fullmatch(r'[+-]?\d+', parts[0])
            and re.fullmatch(r'\d{' + str(places) + '}', parts[1])):
        return decimal_text('.'.join(parts), places)
    raise ValueError('estructura decimal inesperada')

@lru_cache(maxsize=2048)
def date_iso(value):
    return datetime.strptime(value, '%d/%m/%Y').date().isoformat() if value else ''

def normalize(name, a):
    if name == 'productos' and len(a) in (8, 9):
        return a[:7] + [combine(a[7:], 2)]
    if name == 'clientes' and len(a) == 4:
        return [a[0], date_iso(a[1]), *a[2:]]
    if name == 'facturas' and len(a) in (7, 8):
        time = datetime.strptime(a[2], '%H:%M:%S').time().isoformat() if a[2] else ''
        return [a[0], date_iso(a[1]), time, *a[3:5], combine(a[5:-1], 2), a[-1]]
    if name == 'facturas_detalle':
        # El ERP exporta cantidad con 4 decimales, precio e importe con 2.
        if len(a) in (11, 12):
            return a[:4] + [combine(a[4:6], 4), combine(a[6:8], 2),
                             combine(a[8:-2], 2), combine(a[-2:], 2)]
        if len(a) == 8:
            return a[:4] + [decimal_text(v, p) for v, p in zip(a[4:], (4, 2, 2, 2))]
    raise ValueError('cantidad de campos inesperada')

def cents(v):
    return int(v.replace('.', '')) if v else None

def run(source, dest):
    dest.mkdir(parents=True, exist_ok=False)
    stats = {}
    with tempfile.TemporaryDirectory(dir=dest) as tmp, closing(sqlite3.connect(Path(tmp)/'control.db')) as db:
        db.executescript("""
        CREATE TABLE productos(id TEXT);
        CREATE TABLE clientes(id TEXT);
        CREATE TABLE facturas(id TEXT, fecha TEXT, cliente TEXT, importe INTEGER, estado TEXT);
        CREATE TABLE facturas_detalle(id TEXT,item TEXT,producto TEXT,importe INTEGER);
        """)
        with (dest/'filas_para_revisar.csv').open('w',encoding='utf-8',newline='') as rejects:
            reject = csv.writer(rejects)
            reject.writerow(['archivo','registro_de_datos','motivo'])
            for name, schema in HEADERS.items():
                path = source/(name+'.csv')
                with path.open('rb') as f:
                    encoding = 'utf-16' if f.read(2) in (b'\xff\xfe',b'\xfe\xff') else 'utf-8-sig'
                columns = schema.split()
                missing = Counter()
                flags = Counter()
                accepted = rejected = 0
                batch = []
                sql = 'INSERT INTO '+name+' VALUES ('+','.join('?' for _ in range({'productos':1,'clientes':1,'facturas':5,'facturas_detalle':4}[name]))+')'
                with path.open(encoding=encoding,newline='') as f, (dest/path.name).open('w',encoding='utf-8',newline='') as out:
                    reader = csv.reader(f,strict=True)
                    if [v.strip() for v in next(reader)] != columns:
                        raise ValueError(f'Encabezado inesperado en {path}')
                    writer = csv.writer(out)
                    writer.writerow(columns)
                    for index, raw in enumerate(reader, 1):
                        try:
                            a = normalize(name, [v.strip() for v in raw])
                        except ValueError as exc:
                            reject.writerow([path.name,index,str(exc)])
                            rejected += 1
                            continue
                        accepted += 1
                        missing.update(k for k,v in zip(columns,a) if not v)
                        writer.writerow(a)
                        if name == 'facturas':
                            rec = (a[0],a[1],a[3],cents(a[5]),a[6])
                        elif name == 'facturas_detalle':
                            rec = (a[0],a[1],a[2],cents(a[7]))
                            flags['cantidad_negativa'] += a[4].startswith('-')
                            flags['importe_negativo'] += a[7].startswith('-')
                            flags['importe_cero'] += a[7]=='0.00'
                            flags['precio_cero'] += a[5]=='0.00'
                            flags['descuento_distinto_de_cero'] += a[6] not in ('','0.00')
                        else:
                            rec = (a[0],)
                        batch.append(rec)
                        if len(batch)>=20000:
                            db.executemany(sql,batch)
                            batch.clear()
                    db.executemany(sql,batch)
                    db.commit()
                stats[name] = dict(leidas=accepted+rejected,exportadas=accepted,para_revisar=rejected,
                                   vacios=dict(missing),alertas=dict(flags))
                print(name, accepted, flush=True)
        db.executescript("""
        CREATE INDEX ix_prod ON productos(id);
        CREATE INDEX ix_cli ON clientes(id);
        CREATE INDEX ix_fac ON facturas(id);
        CREATE INDEX ix_det ON facturas_detalle(id,item);
        CREATE TABLE sumas AS SELECT id,count(*) lineas,count(importe) importes,sum(importe) total
        FROM facturas_detalle GROUP BY id;
        CREATE UNIQUE INDEX ix_sumas ON sumas(id);
        """)
        controls = {}
        for name in HEADERS:
            key = 'id,item' if name=='facturas_detalle' else 'id'
            controls['claves_repetidas_'+name] = db.execute(
                f'SELECT count(*) FROM (SELECT {key} FROM {name} GROUP BY {key} HAVING count(*)>1)').fetchone()[0]
        for label, query in {
          'lineas_sin_factura':'SELECT count(*) FROM facturas_detalle d WHERE NOT EXISTS(SELECT 1 FROM facturas f WHERE f.id=d.id)',
          'lineas_sin_producto':'SELECT count(*) FROM facturas_detalle d WHERE NOT EXISTS(SELECT 1 FROM productos p WHERE p.id=d.producto)',
          'facturas_sin_cliente':'SELECT count(*) FROM facturas f WHERE NOT EXISTS(SELECT 1 FROM clientes c WHERE c.id=f.cliente)',
          'facturas_sin_detalle':'SELECT count(*) FROM facturas f LEFT JOIN sumas s USING(id) WHERE s.id IS NULL',
          'facturas_con_diferencia':'SELECT count(*) FROM facturas f JOIN sumas s USING(id) WHERE f.importe!=s.total',
        }.items():
            controls[label] = db.execute(query).fetchone()[0]
        controls['periodo'] = db.execute("SELECT min(fecha),max(fecha) FROM facturas WHERE fecha!=''").fetchone()
        controls['estados'] = dict(db.execute('SELECT estado,count(*) FROM facturas GROUP BY estado'))
        def money(n):
            return '' if n is None else format(Decimal(n)/100,'.2f')
        with (dest/'productos_sin_maestro.csv').open('w',encoding='utf-8',newline='') as out:
            w=csv.writer(out)
            w.writerow(['cod_producto','lineas','importe_detalle'])
            for product,n,amount in db.execute("""SELECT producto,count(*),sum(importe) FROM facturas_detalle d
                WHERE NOT EXISTS(SELECT 1 FROM productos p WHERE p.id=d.producto)
                GROUP BY producto ORDER BY producto"""):
                w.writerow([product,n,money(amount)])
        with (dest/'conciliacion_mensual.csv').open('w',encoding='utf-8',newline='') as out:
            w=csv.writer(out)
            w.writerow(['mes','facturas','lineas_vinculadas','total_cabeceras','total_detalles_vinculados','diferencia_detalle_menos_cabecera','facturas_con_diferencia'])
            for month,n,lines,h,d,bad in db.execute("""SELECT substr(fecha,1,7),count(*),sum(s.lineas),
              sum(f.importe),sum(s.total),sum(CASE WHEN s.total!=f.importe THEN 1 ELSE 0 END)
              FROM facturas f LEFT JOIN sumas s USING(id) GROUP BY 1 ORDER BY 1"""):
                w.writerow([month,n,lines,money(h),money(d),money(d-h if d is not None and h is not None else None),bad])
        with (dest/'facturas_para_revisar.csv').open('w',encoding='utf-8',newline='') as out:
            w=csv.writer(out)
            w.writerow(['id_factura','fecha','cabecera','detalle','diferencia_detalle_menos_cabecera'])
            for inv,day,h,d in db.execute("""SELECT f.id,fecha,importe,total FROM facturas f LEFT JOIN sumas s USING(id)
                WHERE s.id IS NULL OR importe IS NULL OR s.importes!=s.lineas OR importe!=total"""):
                w.writerow([inv,day,money(h),money(d),money(d-h if d is not None and h is not None else None)])
        stats['controles'] = controls
    (dest/'informe_calidad.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding='utf-8')

if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('entrada',type=Path)
    parser.add_argument('salida',type=Path,help='Carpeta nueva para esta extracción')
    args=parser.parse_args()
    if args.salida.exists():
        parser.error('Elegí una carpeta de salida nueva.')
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.salida.parent) as tmp:
        staged = Path(tmp)/'procesado'
        run(args.entrada,staged)
        staged.rename(args.salida)
