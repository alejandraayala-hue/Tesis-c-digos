"""Bootstrap estratificado sobre los pronósticos fijos de la prueba de 2025."""
from pathlib import Path
import numpy as np
import pandas as pd
root=Path(__file__).resolve().parent
a=pd.read_csv(root/'matriz_prueba.csv.gz',sep=';',decimal=',',dtype={'codigo':str})
modelos=['M0','M1','M2_EQ','M3_KM_EQ','M3_FCM_EQ','M4_LR','LR12','RF12','HGB12','LGB12','M2_7','KM7','FCM7','RF13','HGB13','LGB13']
rng=np.random.default_rng(42)
B=1000
capt=np.zeros((B,len(modelos)))
fact=np.zeros(B)
ndcg=[]
spearman=[]
for _,h in a.groupby('dep'):
    h=h.reset_index(drop=True)
    n=len(h)
    k=int(np.ceil(n*.2))
    acumulado=np.r_[0,np.cumsum(1/np.log2(np.maximum(2,np.arange(1,k+1))))]
    ordenes=[h.sort_values([m,'venta','codigo'],ascending=[False,False,True]).index.to_numpy() for m in modelos]
    ventas=h.venta_futura.to_numpy()
    ideal=np.argsort(-ventas,kind='stable')
    _,iy=np.unique(h.y.to_numpy(),return_inverse=True)
    nd=np.full((B,len(modelos)),np.nan)
    rho=nd.copy()
    for b in range(B):
        w=np.bincount(rng.integers(n,size=n),minlength=n)
        fact[b]+=np.dot(w,ventas)
        def extremos(order):
            fin=np.cumsum(w[order])
            return fin-w[order],fin
        def descuento(order):
            ini,fin=extremos(order)
            return np.dot(acumulado[np.minimum(k,fin)]-acumulado[np.minimum(k,ini)],ventas[order])
        dcg_ideal=descuento(ideal)
        wy=np.bincount(iy,weights=w,minlength=iy.max()+1)
        ry=(wy.cumsum()-wy/2-n/2)[iy]
        for j,order in enumerate(ordenes):
            ini,fin=extremos(order)
            pesos=w[order]
            capt[b,j]+=np.dot(np.minimum(fin,k)-np.minimum(ini,k),ventas[order])
            if dcg_ideal: nd[b,j]=descuento(order)/dcg_ideal
            rx=n/2-(ini+fin)/2
            ry_ord=ry[order]
            den=np.sqrt(np.sum(pesos*rx**2)*np.sum(pesos*ry_ord**2))
            if den: rho[b,j]=np.sum(pesos*rx*ry_ord)/den
    ndcg.append(nd)
    spearman.append(rho)
rows=[]
for metrica,arr in [('captura20',capt/fact[:,None]),('ndcg20',np.nanmean(ndcg,axis=0)),('spearman',np.nanmean(spearman,axis=0))]:
    for j,m in enumerate(modelos):
        lo,hi=np.quantile(arr[:,j],[.025,.975])
        rows.append((m,metrica,lo,hi))
pd.DataFrame(rows,columns=['modelo','metrica','inferior_95','superior_95']).to_csv(root/'Intervalos_95.csv',sep=';',decimal=',',index=False)
