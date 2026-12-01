import csv
from collections import Counter
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
def verificar(y):
 ids={}; vistos=set();mensual=Counter();lin=Counter();huerf=0
 for path in sorted((Path('revision_meses')/str(y)).glob('*.csv'),key=lambda p:'det' in p.name):
  with path.open(encoding='utf-16') as f:
   r=csv.reader(f);header=next(r)
   if 'fecha_compra' in header:
    for row in r:
     dd,mm,yyyy=row[1].split('/');assert yyyy==str(y)
     mes=yyyy+'-'+mm
     if row[0] in ids:raise ValueError(row[0])
     ids[row[0]]=mes;mensual[mes]+=1
   else:
    assert header[:3]==['id_factura','item','cod_producto']
    for row in r:
     mes=ids.get(row[0])
     if mes:lin[mes]+=1;vistos.add(row[0])
     else:huerf+=1
 with open('Tesis_limpieza/controles/control_mensual.csv',encoding='utf-8-sig') as f:
  ref={r['mes']:int(r['registradas']) for r in csv.DictReader(f,delimiter=';') if r['mes'].startswith(str(y))}
 assert dict(mensual)==ref
 print(y,len(mensual),len(ids),len(vistos),sum(lin.values()),huerf,len(lin),flush=True)
if __name__=='__main__':
 with ProcessPoolExecutor(2) as ex:list(ex.map(verificar,[2023,2024]))
