"""Construye un panel disperso: una fila por producto y mes con movimiento."""
import csv
import sqlite3
import tempfile
from collections import Counter
from pathlib import Path
from decimal import Decimal

def construir(data,years,dest):
    dest.mkdir(parents=True,exist_ok=True)
    with (data/'productos.csv').open(encoding='utf-8-sig') as f:
        catalog={r['codigo_interno']:[r[k] for k in ('nombre','categoria','sub_categoria','unidad_medida')] for r in csv.DictReader(f)}
    with (dest/'producto_mes.csv').open('w',encoding='utf-8-sig',newline='') as f, (dest/'control_mensual.csv').open('w',encoding='utf-8-sig',newline='') as g:
        w=csv.writer(f);w.writerow(['mes','codigo','nombre','categoria','familia','unidad','cantidad','venta_Gs','tickets_producto','tickets_mes','penetracion_pct'])
        wc=csv.writer(g);wc.writerow(['mes','tickets_conciliados','venta_control_Gs','venta_panel_Gs','productos_con_movimiento'])
        for year in years:
            months={};tickets=Counter();amount=Counter();counts=Counter()
            with (data/f'control_tickets_{year}.csv').open(encoding='utf-8-sig') as h:
                for r in csv.DictReader(h):
                    if r['resultado']=='conciliada':
                        m=r['mes'];months[r['id_factura']]=m;tickets[m]+=1;amount[m]+=int(Decimal(r['total_factura_Gs'])*100)
            with tempfile.TemporaryDirectory() as tmp:
                db=sqlite3.connect(Path(tmp)/'panel.db')
                db.execute('create table lineas(m text,p text,t text,q integer,v integer)')
                with (data/f'detalles_{year}.csv').open(encoding='utf-8-sig') as h:
                    rr=csv.reader(h);next(rr)
                    def records():
                        for r in rr:
                            m=months.get(r[0])
                            if m:yield (m,r[2],r[0],int(r[4].replace('.','')),int(r[7].replace('.','')))
                    db.executemany('insert into lineas values(?,?,?,?,?)',records())
                db.commit()
                totals=Counter()
                for m,p,q,v,n in db.execute('select m,p,sum(q),sum(v),count(distinct t) from lineas group by m,p'):
                    w.writerow([m,p,*catalog.get(p,['SIN FICHA','','','']),format(Decimal(q)/10000,'f'),format(Decimal(v)/100,'.2f'),n,tickets[m],round(n*100/tickets[m],6)])
                    totals[m]+=v;counts[m]+=1
                db.close()
            for m in sorted(tickets):
                if totals[m]!=amount[m]:raise ValueError(f'Diferencia en panel {m}')
                wc.writerow([m,tickets[m],amount[m]/100,totals[m]/100,counts[m]])
            print('Panel verificado',year,flush=True)
if __name__=='__main__':
    import sys
    construir(Path(sys.argv[1]),[int(y) for y in sys.argv[3:]],Path(sys.argv[2]))
