"""python procesar.py CARPETA_CSV CARPETA_DE_SALIDA_NUEVA"""
import csv
import re
import sys
from collections import Counter, defaultdict
from contextlib import ExitStack
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from limpiar import HEADERS, normalize

YEARS = (2019, 2020, 2021, 2022, 2024, 2025, 2026)
HEADER_FILES = {2022:['facturas_ene_jun.csv','facturas_jul_dic.csv'],2024:[],
                2025:['facturas-2.csv'],2026:['facturas.csv']}
DETAIL_FILES = {2025:['facturas_detalle-2.csv'],2026:['facturas_detalle.csv']}
def money(cents):
    return format(Decimal(cents)/100,'.2f')
def cent(value):
    return int(value.replace('.',''))
def writer(stack,path,columns):
    path.parent.mkdir(parents=True,exist_ok=True)
    w=csv.writer(stack.enter_context(path.open('w',encoding='utf-8-sig',newline='')))
    w.writerow(columns)
    return w
def source(path,kind):
    with path.open('rb') as raw:
        encoding='utf-16' if raw.read(2) in (b'\xff\xfe',b'\xfe\xff') else 'utf-8-sig'
    with path.open(encoding=encoding,newline='') as f:
        header=f.readline(); f.seek(0)
        separator=';' if ';' in header else ','
        rows=csv.reader(f,delimiter=separator)
        if next(rows)!=HEADERS[kind].split():raise ValueError(path)
        yield from enumerate(rows,1)
def detail(row):
    # Ruta rápida para el formato habitual, con el mismo control de precisión del piloto.
    if (len(row)==11 and all(row[j].isdigit() for j in (4,5,6,7,9,10))
        and len(row[5])==4 and len(row[7])==len(row[10])==2 and row[8]=='0'):
        return row[:4]+[row[4]+'.'+row[5],row[6]+'.'+row[7],'0.00',row[9]+'.'+row[10]]
    return normalize('facturas_detalle',[v.strip() for v in row])
def process(src,out,years=YEARS,header_files=HEADER_FILES,detail_files=DETAIL_FILES):
    ctl=out/'control'; data=out/'datos'
    counts=Counter()
    with ExitStack() as stack:
        reject=writer(stack,ctl/'filas_a_revisar.csv',['archivo','registro','motivo','datos_originales'])
        inv=writer(stack,ctl/'inventario.csv',['archivo','leidas','normalizadas','revision'])
        master={}
        for kind in ['clientes','productos']:
            name=kind+'.csv'
            w=writer(stack,data/name,HEADERS[kind].split())
            keys=set(); valid=bad=0
            for i,r in source(src/name,kind):
                try:
                    a=normalize(kind,[v.strip() for v in r])
                    if not a[0]:raise ValueError('sin identificador')
                    if a[0] in keys:raise ValueError('codigo repetido en maestro')
                except ValueError as e:
                    bad+=1; reject.writerow([name,i,str(e),repr(r)]);continue
                keys.add(a[0]);w.writerow(a);valid+=1
            master[kind]=keys;inv.writerow([name,valid+bad,valid,bad])
        summary=writer(stack,ctl/'resumen_mensual.csv',['mes','resultado','tickets','lineas_interpretadas','importe_cabeceras_Gs','importe_lineas_Gs'])
        quality=writer(stack,ctl/'calidad_detalles.csv',['archivo','sin_cabecera_lineas','sin_producto_lineas_interpretadas','precio_cero','importe_cero','cantidad_negativa'])
        for year in years:
            heads={}; stats={}; invalid=set(); repeated=set()
            with ExitStack() as ys:
                wh=writer(ys,data/f'facturas_{year}.csv',HEADERS['facturas'].split()+['cliente_en_maestro'])
                wd=writer(ys,data/f'detalles_{year}.csv',HEADERS['facturas_detalle'].split()+['archivo_origen','registro','producto_en_maestro','cabecera_en_periodo'])
                for name in header_files.get(year,[f'facturas_{year}_ene_dic.csv']):
                    valid=bad=0
                    for i,r in source(src/name,'facturas'):
                        try:
                            a=normalize('facturas',[v.strip() for v in r])
                            if not a[0] or not a[5] or not a[1].startswith(str(year)+'-'):raise ValueError('cabecera incompleta o fecha fuera del periodo')
                            if a[0] in heads:
                                invalid.add(a[0]);raise ValueError('cabecera repetida')
                        except ValueError as e:
                            bad+=1;reject.writerow([name,i,str(e),repr(r)]);continue
                        heads[a[0]]=(a[1][:7],cent(a[5]));wh.writerow(a+[int(a[3] in master['clientes'])]);valid+=1
                    inv.writerow([name,valid+bad,valid,bad])
                names=detail_files.get(year)
                if names is None:
                    pattern='facturas_det_[a-z]*.csv' if year==2022 else f'facturas_det_{year}_*.csv'
                    names=sorted(p.name for p in src.glob(pattern))
                for name in names:
                    valid=bad=orphan=unmapped=zero_price=zero_amount=negative=0
                    for i,r in source(src/name,'facturas_detalle'):
                        key=r[0] if r else ''
                        linked=key in heads
                        orphan+=not linked
                        try:
                            a=detail(r)
                            if not all(a[j] for j in (0,1,2,4,7)) or not a[1].isdigit():raise ValueError('clave o valor obligatorio inválido')
                            item=int(a[1])
                            if item>100000:raise ValueError('item fuera del rango de control')
                        except (ValueError,IndexError) as e:
                            bad+=1;reject.writerow([name,i,str(e),repr(r)])
                            if linked:invalid.add(key)
                            continue
                        mapped=a[2] in master['productos']
                        unmapped+=not mapped;zero_price+=a[5]=='0.00';zero_amount+=a[7]=='0.00';negative+=a[4].startswith('-')
                        wd.writerow(a+[name,i,int(mapped),int(linked)]);valid+=1
                        if linked:
                            s=stats.setdefault(key,[0,0,0])
                            flag=1<<item
                            if flag&s[2]:repeated.add(key)
                            s[0]+=1;s[1]+=cent(a[7]);s[2]|=flag
                    inv.writerow([name,valid+bad,valid,bad]);quality.writerow([name,orphan,unmapped,zero_price,zero_amount,negative])
                wc=writer(ys,data/f'control_tickets_{year}.csv',['id_factura','mes','resultado','lineas','total_factura_Gs','suma_lineas_Gs','diferencia_Gs'])
                monthly=defaultdict(lambda:[0,0,0,0])
                for key,(mes,total) in heads.items():
                    n,amount,_=stats.get(key,(0,0,0))
                    if key in invalid:status='error_lectura_o_cabecera'
                    elif not n:status='sin_detalle'
                    elif key in repeated:status='item_repetido'
                    elif amount!=total:status='diferencia'
                    else:status='conciliada'
                    wc.writerow([key,mes,status,n,money(total),money(amount) if n else '',money(amount-total) if n else ''])
                    s=monthly[mes,status];s[0]+=1;s[1]+=n;s[2]+=total;s[3]+=amount
                for (mes,status),(n,lines,h,d) in sorted(monthly.items()):
                    summary.writerow([mes,status,n,lines,money(h),money(d)])
            print(year,len(heads),flush=True)
if __name__=='__main__':
    src,out=map(Path,sys.argv[1:]);out.mkdir(exist_ok=False,parents=True);process(src,out)
