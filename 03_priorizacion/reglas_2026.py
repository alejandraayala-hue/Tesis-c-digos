"""Pares frecuentes exactos del semestre 2026. Ejecutar desde la raíz del proyecto."""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix,triu

out=Path(__file__).resolve().parent
a=pd.read_csv('Tesis_limpieza/resultados/2026/lineas_conciliadas.csv.gz',sep=';',
    usecols=['id','producto'],dtype=str).drop_duplicates()
total=a.id.nunique()
n=a.loc[a.producto.ne('0'),'id'].nunique()
pd.DataFrame([dict(anio=2026,conciliados=total,solo_apertura=total-n,compras=n)]).to_csv(out/'movimientos_2026.csv',index=False)
r=pd.read_csv('paso_3/ranking_M0.csv.gz',sep=';',decimal=',',dtype={'codigo':str})
r=r[r.anio.eq(2026)].sort_values(['categoria','posicion_M0']).set_index('codigo')
g=r.groupby('categoria')
r['A']=g.venta_Gs.cumsum()/g.venta_Gs.transform('sum')<=.8
a=a[a.producto.isin(r.index)]
a=a[a.producto.map(a.producto.value_counts())>=int(np.ceil(.0005*n))]
ti,_=pd.factorize(a.id)
pi,cod=pd.factorize(a.producto)
x=csr_matrix((np.ones(len(a),dtype=np.int32),(ti,pi)),shape=(ti.max()+1,len(cod)))
f=np.asarray(x.sum(axis=0)).ravel()
pares=triu(x.T@x,k=1,format='coo')
outrows=[]
for i,j,k in zip(pares.row,pares.col,pares.data):
    if k<.0005*n: continue
    lift=float(k)*n/(float(f[i])*f[j])
    if lift<1.5: continue
    for iz,de in [(i,j),(j,i)]:
        conf=k/f[iz]
        if conf>=.1:
            outrows.append([cod[iz],cod[de],k,k/n,conf,lift])
reg=pd.DataFrame(outrows,columns=['X','Y','tickets_juntos','soporte','confianza','lift'])
ci=pd.Series(0.,index=r.index)
bandera=pd.Series(False,index=r.index)
for iz,de in [('X','Y'),('Y','X')]:
    v=reg[reg[de].map(r.A)]
    ci=ci.add((v.soporte*np.log(v.lift)).groupby(v[iz]).sum(),fill_value=0)
    bandera.loc[v.loc[v.lift>=3,iz].unique()]=True
reg['nombre_X']=reg.X.map(r.nombre)
reg['nombre_Y']=reg.Y.map(r.nombre)
reg.sort_values(['tickets_juntos','confianza'],ascending=False,inplace=True)
with pd.ExcelWriter(out/'Canastas_enero_junio_2026.xlsx') as w:
    reg.to_excel(w,sheet_name='Reglas',index=False)
    r.assign(indice_complementariedad=ci,asociado_A_lift_3=bandera).sort_values('indice_complementariedad',ascending=False).to_excel(w,sheet_name='Productos')
print(n,len(reg));print(reg.head(1).to_string(index=False))
