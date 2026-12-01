import numpy as np, pandas as pd
from scipy.stats import spearmanr, wilcoxon
W='trabajo/'
te=pd.read_pickle(W+'oe/te.pkl'); zte=pd.read_pickle(W+'oe/zte.pkl'); tr=pd.read_pickle(W+'oe/tr.pkl')
CR=['V','Q','F','crecimiento','tendencia','estabilidad']
S={'M0 venta':te.V,'Ranking por frecuencia':te.F.astype(float),'M2-EQ':zte[CR].mean(1),'M4 logística':te.M4}
T={'Venta 2025':te.venta_futura,'Tickets 2025':te.tickets_futuros.astype(float),
   'Contribución compuesta':te.ycont,'Incremento de venta':(te.venta_futura-te.V).clip(lower=0)}
def ndcg(sc,g):
    k=int(np.ceil(.2*len(g)));o=sc.sort_values(ascending=False,kind='stable').index[:k]
    d=1/np.log2(np.arange(2,k+2));idcg=(np.sort(g.values)[::-1][:k]*d).sum()
    return (g[o].values*d).sum()/idcg if idcg>0 else np.nan
res=[];per={}
for tn,t in T.items():
    for sn,s in S.items():
        sel=[];nd=[];cap=[]
        for d,ix in te.groupby('dep').groups.items():
            k=int(np.ceil(.2*len(ix)));o=s[ix].sort_values(ascending=False,kind='stable').index[:k];sel+=list(o)
            nd.append(ndcg(s[ix],t[ix])); cap.append(t[o].sum()/t[ix].sum() if t[ix].sum()>0 else np.nan)
        per[(tn,sn)]=np.array(cap)
        res.append((tn,sn,100*t[sel].sum()/t.sum(),np.nanmean(nd)))
r=pd.DataFrame(res,columns=['objetivo','modelo','captura','ndcg']);print(r.round(3).to_string())
for tn in T:
    for sn in ['Ranking por frecuencia','M2-EQ','M4 logística']:
        a,b=per[(tn,sn)],per[(tn,'M0 venta')];m=~np.isnan(a)&~np.isnan(b)
        print(tn,sn,"gana",(a[m]>b[m]).sum(),"pierde",(a[m]<b[m]).sum(),'de',m.sum(),'p bilateral',round(wilcoxon(a[m],b[m]).pvalue,4))
# persistencia
def pers(V0,V1,dep):
    rr=[spearmanr(V0[ix],V1[ix]).statistic for d,ix in V0.groupby(dep).groups.items() if len(ix)>20]
    return np.median(rr)
a24=pd.read_csv(W+'codes_2024.csv',dtype={'codigo':str});a24=a24[a24.codigo!='0'];a24.index=a24.codigo.astype(np.int64)
v24=(a24.venta_cent/100).reindex(tr.index).fillna(0)
print('persistencia venta 2023->2024',round(pers(tr.V,v24,tr.dep),3),' 2024->2025',round(pers(te.V,te.venta_futura,te.dep),3))
print('persistencia frecuencia 2024->2025',round(pers(te.F.astype(float),te.tickets_futuros.astype(float),te.dep),3))
print('rho venta24 vs contribución25',round(pers(te.V,te.ycont,te.dep),3))
# top quintil estabilidad: cuánto del top 20% de venta 2025 ya estaba en top 20% de venta 2024
h=0;n=0
for d,ix in te.groupby('dep').groups.items():
    k=int(np.ceil(.2*len(ix)));a=set(te.V[ix].nlargest(k).index);b=set(te.venta_futura[ix].nlargest(k).index);h+=len(a&b);n+=k
print('solapamiento top20 venta 24 y 25',h,n,round(100*h/n,2))
r.to_csv(W+'oe/objetivo.csv',index=False)
# tabla de entrada para sensibilidad_objetivo.py (version del Anexo E.8)
d=te[['dep','V','F','venta_futura','tickets_futuros','ycont','M4']].copy(); d['M2EQ']=zte[CR].mean(axis=1)
d.index.name='codigo'; d.to_csv(W+'evaluacion_2024.csv')
