"""Ejecutar desde la raíz de los insumos: python3 oe3/calcular.py"""
from pathlib import Path
from zipfile import ZipFile
from collections import Counter
import numpy as np
import pandas as pd
from scipy.stats import t as student, chi2_contingency

out=Path(__file__).resolve().parent/'resultados'
out.mkdir(exist_ok=True)
def leer(ruta,**kw):
    return pd.read_csv(ruta,dtype={'codigo':str},**kw)
b=leer('fondo/respaldo/matriz_prueba.csv.gz',sep=';',decimal=',').set_index('codigo')
b=b[['dep','familia','nombre','venta','ABC','tendencia','venta_futura','tickets_futuros']].copy()
b=b.join(leer('fondo/respaldo/indice_2024.csv').set_index('codigo'))
m=leer('Tesis_limpieza/paneles/consulta/producto_mensual.csv.gz',sep=';')
h=m[m.periodo.lt('2025') & m.tickets.gt(0)]
b['meses']=h.groupby('codigo').periodo.nunique().reindex(b.index)
h[h.codigo.isin(b.index)][['codigo','periodo','importe_cent']].to_csv(out/'historia.csv.gz',index=False)
w=leer('Tesis_limpieza/paneles/consulta/producto_semanal.csv.gz',sep=';')
w=w[w.periodo.between('2024-01-01','2024-12-23') & w.cantidad_10000.gt(0)].copy()
w['x']=(pd.to_datetime(w.periodo)-pd.Timestamp('2024-01-01')).dt.days/7
w['y']=np.log1p(w.cantidad_10000/10000)
w['y2']=w.y**2
g=w.groupby('codigo').agg(a=('x','min'),z=('x','max'),sy=('y','sum'),s2=('y2','sum')).reindex(b.index)
n=g.z-g.a+1
sxx=n*(n*n-1)/12
sse=(g.s2-g.sy**2/n-b.tendencia**2*sxx).clip(lower=0)
with np.errstate(divide='ignore',invalid='ignore'):
    b['p']=2*student.sf(abs(b.tendencia)/np.sqrt(sse/(n-2)/sxx),n-2)
mem=leer('cierre/calculo/membresias.csv.gz')
b['frontera']=mem[mem.modelo.eq('M3_FCM_EQ')].set_index('codigo').frontera.reindex(b.index)
b["sin_membresia"]=b.frontera.isna()
b["frontera"]=b.frontera.eq(True)
assert b.frontera.notna().all() and b.meses.notna().all()
strategic=out.parent/'estrategicos.csv'
b['estrategico']=b.index.isin(leer(strategic).codigo)
b['IP']=100*b.groupby('dep').venta.rank(method='average',pct=True)
b['protegido']=b.asociado_A_lift3|b.frontera|b.estrategico|b.sin_membresia
def clasificar(b,alto=80,medio=50,bajo=30):
    return np.select([b.meses.lt(12),b.IP.ge(alto),b.IP.ge(medio)&b.tendencia.gt(0)&b.p.lt(.05),b.IP.ge(bajo)&b.tendencia.le(0),b.IP.lt(bajo)&~b.protegido&b.tendencia.le(0)],['Novedad','Núcleo','Crecimiento','Mantener','Candidato a salida'],default='Revisar')
b['accion']=clasificar(b)
b.to_csv(out/'productos.csv.gz')
# Terciles por posición dentro del departamento; empates ordenados por código.
s=b.sort_index().sort_values('venta_futura',kind='stable')
pos=s.groupby('dep').cumcount()
b['tercil']=(1+(3*pos//s.groupby('dep').dep.transform('size'))).astype(int)
ct=pd.crosstab(b.accion,b.tercil)
ct.to_csv(out/'contingencia.csv')
v=np.sqrt(chi2_contingency(ct,correction=False).statistic/(ct.values.sum()*min(np.array(ct.shape)-1)))
print('V',v,'sin venta entre salida',sum((b.accion=='Candidato a salida')&(b.venta_futura==0)),flush=True)
# Columna por escenario, cuotas por departamento sobre la cohorte original.
rng=np.random.default_rng(42)
b=b.sort_index()
R=np.zeros((len(b),1004),bool)
for _,group in b.groupby('dep'):
    eligible=group[(group.meses>=12)&~group.protegido].sort_values('venta',kind='stable')
    ix=b.index.get_indexer(eligible.index)
    for j,pct in [(1,.05),(2,.10),(3,.10)]:
        R[ix[:int(np.ceil(len(group)*pct))],j]=True
    k=min(len(ix),int(np.ceil(len(group)*.10)))
    for j in range(4,1004):
        R[rng.choice(ix,k,replace=False),j]=True
assert np.array_equal(R[:,2],R[:,3])
with ZipFile('entrega/Tickets_archivados_2022_2026.zip') as z:
    path=next(x for x in z.namelist() if x.endswith('detalles_2025.csv'))
    with z.open(path) as f:
        tickets=pd.read_csv(f,usecols=['id_factura','cod_producto','resultado_ticket','total_linea'],dtype={'cod_producto':str,'id_factura':str})
tickets=tickets[(tickets.resultado_ticket=='conciliada')&(tickets.cod_producto!='0')]
annual=m[m.periodo.str.startswith('2025') & m.codigo.ne('0')]
sales=annual.groupby('codigo').importe_cent.sum()/100
base=round(sales.sum())
assert base==72602227873
print('Tickets comerciales archivados, enero-junio:',tickets.id_factura.nunique(),flush=True)
assert np.allclose(sales.reindex(b.index,fill_value=0),b.venta_futura)
# Recuento exacto por intersección de máscaras de 1004 escenarios.
eligible_codes=b.index[R.any(axis=1)]
forbidden=tickets.loc[~tickets.cod_producto.isin(eligible_codes),'id_factura'].unique()
partial=tickets[~tickets.id_factura.isin(forbidden)][['id_factura','cod_producto']].drop_duplicates()
baskets=Counter(tuple(sorted(x)) for _,x in partial.groupby('id_factura').cod_producto)
masks={c:int.from_bytes(np.packbits(row,bitorder='little').tobytes(),'little') for c,row in zip(b.index,R) if row.any()}
lost=np.zeros(R.shape[1],int)
for codes,count in baskets.items():
    bits=masks[codes[0]]
    for c in codes[1:]: bits &= masks[c]
    while bits:
        bit=bits & -bits
        lost[bit.bit_length()-1]+=count
        bits-=bit
names=['E0','E1','E2','E3']+['E4']*1000
obs=sales[sales.index.isin(b.index)].index
rows=pd.DataFrame({'escenario':names,'replica':[0]*4+list(range(1,1001)),'retiros':R.sum(0),'surtido_observado_restante':sales.size-R[b.index.isin(obs)].sum(0),'tickets_solo_retirados_ene_jun':lost,'venta_retirada_Gs':b.venta_futura.values@R})
for cls in 'ABC': rows['retiros_'+cls]=R[b.ABC.eq(cls)].sum(0)
for a in [0,25,50]: rows['retencion_'+str(a)]=100*(1-(1-a/100)*rows.venta_retirada_Gs/base)
rows.to_csv(out/'escenarios.csv',index=False)
b.assign(E1=R[:,1],E2=R[:,2],E3=R[:,3])[['dep','E1','E2','E3']].to_csv(out/'selecciones.csv.gz')
print(rows.head(4).to_string(index=False),rows.iloc[4:].median(numeric_only=True), 'percentil',100*(rows.iloc[4:].retencion_25<=rows.iloc[2].retencion_25).mean(), 'tickets',tickets.id_factura.nunique(),'V',v,flush=True)
