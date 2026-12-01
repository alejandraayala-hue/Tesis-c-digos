"""Resultados de todos los rankings con una única familia de contrastes por métrica."""
from pathlib import Path
import ast
import numpy as np
import pandas as pd
from scipy.stats import friedmanchisquare,wilcoxon,kendalltau
out=Path(__file__).resolve().parent
b=pd.read_csv('paso_4/matriz_2024.csv.gz',sep=';',decimal=',',dtype={'codigo':str}).set_index('codigo')
for archivo in ['puntajes.csv.gz','puntaje_lgb.csv.gz']:
    p=pd.read_csv(Path('cierre/calculo')/archivo,dtype={'codigo':str}).set_index('codigo')
    assert p.index.is_unique and set(b.index)==set(p.index)
    b=b.join(p)
modelos=['M0','M1','M2_EQ','M3_KM_EQ','M3_FCM_EQ','M4_LR','LR12','RF12','HGB12','LGB12']
extra=pd.read_csv(out/'arboles_puntajes.csv.gz',dtype={'codigo':str}).set_index('codigo')[['RF13','HGB13','LGB13']]
eq=pd.read_csv(out/'multicriterio_puntajes.csv.gz',dtype={'codigo':str}).set_index('codigo')
b=b.join(extra).join(eq)
modelos+=['M2_7','KM7','FCM7','RF13','HGB13','LGB13']
assert b[modelos].notna().all().all()
rows=[]
for dep,h in b.groupby('dep'):
    n=len(h); ideal=np.sort(h.venta_futura)[::-1]
    top=h.sort_values(['y','venta_futura','codigo'],ascending=[False,False,True]).head(int(np.ceil(.2*n)))
    target=top.index[top.tickets_futuros>0]
    for modelo in modelos:
        t=h.sort_values([modelo,'venta','codigo'],ascending=[False,False,True])
        r={'dep':dep,'modelo':modelo,'n':n,'total':ideal.sum(),'spearman':pd.Series(np.arange(n,0,-1)).corr(t.y.reset_index(drop=True),method='spearman')}
        for x in [10,20,30]:
            k=int(np.ceil(x*n/100));v=t.venta_futura.iloc[:k].to_numpy();disc=1/np.log2(np.maximum(2,np.arange(1,k+1)))
            r.update({f'ndcg{x}':v@disc/(ideal[:k]@disc),f'k{x}':k,f'aciertos{x}':len(t.head(k).index.intersection(target)),f'venta{x}':v.sum(),f'captura{x}':v.sum()/ideal.sum()})
        rows.append(r)
d=pd.DataFrame(rows)
res=[]
for mod,g in d.groupby('modelo',sort=False):
    res.append(dict(modelo=mod,n=g.n.sum(),cupo=g.k20.sum(),aciertos=g.aciertos20.sum(),precision=g.aciertos20.sum()/g.k20.sum(),captura=g.venta20.sum()/g.total.sum(),captura_total=g.venta20.sum()/pd.read_csv(out/'conciliacion_anual.csv',sep=';',index_col=0).loc[2025,'ventas_comerciales_Gs'],ndcg=g.ndcg20.mean(),spearman=g.spearman.mean()))
pruebas=[]
for met in ['spearman','ndcg20','captura20']:
    t=d.pivot(index='dep',columns='modelo',values=met).dropna()
    pf=friedmanchisquare(*(t[mod] for mod in modelos)).pvalue
    p=[]
    for mod in modelos[1:]:
        delta=t[mod]-t.M0
        p.append((mod,wilcoxon(delta,alternative='greater').pvalue)) if delta.ne(0).any() else p.append((mod,1.))
    maximo=0.
    for j,(mod,pv) in enumerate(sorted(p,key=lambda z:z[1])):
        maximo=max(maximo,min(1,(len(p)-j)*pv))
        pruebas.append(dict(metrica=met,modelo=mod,departamentos=len(t),Friedman_p=pf,Wilcoxon_p=pv,Holm_p=maximo,supera=(pf<.05 and maximo<.05)))
pd.DataFrame(pruebas).to_csv(out/'contrastes.csv',index=False)
pd.DataFrame(res).to_csv(out/'comparacion.csv',index=False)
d.to_csv(out/'por_departamento.csv',index=False)
b.to_csv(out/'matriz_prueba.csv.gz',decimal=',',sep=';')
print(pd.DataFrame(res));print(pd.DataFrame(pruebas).groupby('modelo').supera.sum())

pares=[]
for met in ['spearman','ndcg20','captura20']:
    t=d.pivot(index='dep',columns='modelo',values=met)
    p=[]
    for modelo in ['RF','HGB','LGB']:
        diff=(t[modelo+'13']-t[modelo+'12']).dropna()
        p.append((modelo,wilcoxon(diff,alternative='two-sided').pvalue,diff.mean()))
    tope=0
    for j,(modelo,pvalor,dif) in enumerate(sorted(p,key=lambda e:e[1])):
        tope=max(tope,min(1,(3-j)*pvalor))
        pares.append([met,modelo,dif,pvalor,tope])
pd.DataFrame(pares,columns=['metrica','arbol','delta_media_departamental','p','p_Holm']).to_csv(out/'comparacion_pareada.csv',index=False)
