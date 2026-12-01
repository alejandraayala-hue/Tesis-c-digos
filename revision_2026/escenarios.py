import numpy as np, pandas as pd, json
from scipy.stats import wilcoxon
W='trabajo/'; te=pd.read_pickle(W+'oe/te.pkl').sort_index()
BASE=72602227873.0
z=np.load(W+'panel/cestas_2025.npz'); inv=z['inv']; code=z['code']; H1=520798
codes=te.index.to_numpy()
specs=[('E1_M0','M0',.05),('E2_M0','M0',.10),('E3','M0',.10),('E1_M4','M4',.05),('E2_M4','M4',.10)]
R=np.zeros((len(te),len(specs)+1000),bool); rng=np.random.default_rng(42)
for _,g in te.groupby('dep'):
    el=g[(g.meses>=12)&~g.protegido]
    for j,(nm,col,pct) in enumerate(specs):
        ix=te.index.get_indexer(el.sort_values(col,kind='stable').index)
        R[ix[:int(np.ceil(len(g)*pct))],j]=True
    ix=te.index.get_indexer(el.sort_values('M0',kind='stable').index)
    k=min(len(ix),int(np.ceil(len(g)*.10)))
    for j in range(len(specs),len(specs)+1000): R[rng.choice(ix,k,replace=False),j]=True
assert np.array_equal(R[:,1],R[:,2])
# tickets que quedan vacíos: todas sus líneas en el conjunto retirado
pos=pd.Series(np.arange(len(codes)),index=codes)
ci=pos.reindex(code).to_numpy()  # NaN si el código no está en la cohorte
order=np.argsort(inv,kind='stable'); inv_s=inv[order]; ci_s=ci[order]
starts=np.r_[0,np.flatnonzero(np.diff(inv_s))+1]; ninv=len(starts)
incoh=~np.isnan(ci_s)
allin=np.logical_and.reduceat(incoh,starts)  # tickets con todos sus códigos en la cohorte
cand=np.flatnonzero(allin)
def lost(col):
    m=np.zeros(len(ci_s),bool); m[incoh]=R[ci_s[incoh].astype(int),col]
    full=np.logical_and.reduceat(m,starts)
    tick=inv_s[starts]
    return int(full.sum()), int(full[tick<H1].sum())
rows=[]
names=[s[0] for s in specs]+['E4']*1000
vf=te.venta_futura.to_numpy()
for j,nm in enumerate(names):
    vr=vf@R[:,j]
    lt,lh=lost(j) if (j<len(specs) or j<len(specs)+1000) else (None,None)
    r=dict(escenario=nm,replica=0 if j<len(specs) else j-len(specs)+1,retiros=int(R[:,j].sum()),venta_retirada=vr,
           tickets_2025=lt,tickets_ene_jun=lh)
    for cls in 'ABC': r['retiros_'+cls]=int((R[:,j]&(te.ABC==cls).to_numpy()).sum())
    for a in [0,25,50]: r[f'ret_{a}']=100*(1-(1-a/100)*vr/BASE)
    rows.append(r)
df=pd.DataFrame(rows); df.to_csv(W+'oe/escenarios_m0_m4.csv',index=False)
print(df.head(5).round(2).to_string(index=False))
e4=df[df.escenario=='E4']; print('E4 mediana', e4[['retiros','ret_0','ret_25','ret_50','tickets_2025','tickets_ene_jun']].median().round(2).to_dict())
for nm in ['E2_M0','E2_M4']:
    v=df.loc[df.escenario==nm,'ret_25'].iat[0]; print(nm,'percentil vs E4',100*(e4.ret_25<=v).mean())
# Wilcoxon por departamento: venta retirada E2_M4 vs E3 (menor es mejor)
dep=te.dep.to_numpy(); dd=[]
for d in np.unique(dep):
    m=dep==d; dd.append((d,vf[m]@R[m,specs.index(('E2_M4','M4',.10))],vf[m]@R[m,2],te.venta_futura[m].sum()))
dd=pd.DataFrame(dd,columns=['dep','retirada_M4','retirada_M0','venta_dep'])
dd.to_csv(W+'oe/escenarios_por_departamento.csv',index=False)
diff=dd.retirada_M4-dd.retirada_M0
print('deptos M4 retira menos',int((diff<0).sum()),'más',int((diff>0).sum()),'igual',int((diff==0).sum()))
print('wilcoxon bilateral',wilcoxon(dd.retirada_M4,dd.retirada_M0,zero_method='wilcox'))
print('wilcoxon M4<M0 unilateral',wilcoxon(dd.retirada_M4,dd.retirada_M0,alternative='less'))
ov=(R[:,1]&R[:,4]).sum(); print('coinciden E2_M0 y E2_M4 en',int(ov),'de',int(R[:,1].sum()))
