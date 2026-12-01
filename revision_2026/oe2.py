import numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
from scipy.stats import spearmanr, friedmanchisquare, wilcoxon, kendalltau
from scipy.spatial.distance import cdist
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score, calinski_harabasz_score, davies_bouldin_score
W='trabajo/oe/'
te=pd.read_pickle(W+'te.pkl'); z=pd.read_pickle(W+'zte.pkl'); CR=['V','Q','F','crecimiento','tendencia','estabilidad']
S=pd.DataFrame(index=te.index)
S['M0: venta']=te.V
# M1
cv=-te.estabilidad; xyz=np.select([cv<=.5,cv<=1],['X','Y'],'Z')
pts={('A','X'):9,('A','Y'):8,('A','Z'):7,('B','X'):6,('B','Y'):5,('B','Z'):4,('C','X'):3,('C','Y'):2,('C','Z'):1}
p1=pd.Series([pts[(a,x)] for a,x in zip(te.ABC,xyz)],index=te.index)
S['M1: ABC–XYZ']=p1*1e13+te.V
S['M2: pesos iguales']=z[CR].mean(axis=1)*100
km=pd.Series(np.nan,index=te.index); fc=pd.Series(np.nan,index=te.index); K=[]
for dep,g in z.groupby(te.dep):
    x=g[CR].to_numpy()/np.sqrt(len(CR)); nu=len(np.unique(x,axis=0)); cand=[]
    for k in range(3,min(7,nu-1)+1):
        m=KMeans(n_clusters=k,n_init=50,max_iter=500,random_state=42).fit(x); cen=m.cluster_centers_
        for modo in ['km','fcm']:
            if modo=='km': lab=m.labels_; pr=cen.mean(axis=1)[lab]
            else:
                c=cen.copy()
                for it in range(1000):
                    d=np.maximum(cdist(x,c,'sqeuclidean'),1e-20); u=1/d; u/=u.sum(axis=1,keepdims=True)
                    new=(u**2).T@x/(u**2).sum(axis=0)[:,None]; ch=np.max(abs(new-c)); c=new
                    if ch<1e-5: break
                d=np.maximum(cdist(x,c,'sqeuclidean'),1e-20); u=1/d; u/=u.sum(axis=1,keepdims=True)
                lab=u.argmax(axis=1); pr=u@c.mean(axis=1)
            if len(np.unique(lab))<2: continue
            rg=np.random.default_rng(42)
            mu=np.unique(np.r_[rg.choice(len(x),size=min(len(x),1200),replace=False),[np.flatnonzero(lab==q)[0] for q in np.unique(lab)]])
            cand.append((modo,k,silhouette_score(x[mu],lab[mu]),davies_bouldin_score(x,lab),calinski_harabasz_score(x,lab),pr))
    for modo,ser in [('km',km),('fcm',fc)]:
        op=[c for c in cand if c[0]==modo]
        if not op: ser[g.index]=S.loc[g.index,'M2: pesos iguales']; K.append((dep,modo,len(g),None,None)); continue
        t=pd.DataFrame([c[2:5] for c in op]); i=(t[0].rank(ascending=False)+t[1].rank()+t[2].rank(ascending=False)).idxmin()
        ser[g.index]=op[i][5]; K.append((dep,modo,len(g),op[i][1],round(op[i][2],3)))
S['M3: k-medias']=km; S['M3: c-medias difuso']=fc; S['M4: logística (6)']=te.M4
pd.DataFrame(K,columns=['dep','modo','productos','K','silueta']).to_csv(W+'k_por_departamento.csv',index=False)
def metr(score):
    out=[]; hits=sel=0; cap=0
    for d,g in te.groupby('dep'):
        k=int(np.ceil(.2*len(g))); sc=score[g.index]
        top=sc.sort_values(ascending=False,kind='stable').index[:k]
        rtop=g.ycont.sort_values(ascending=False,kind='stable').index[:k]
        h=len(set(top)&set(rtop)); hits+=h; sel+=k; cap+=g.venta_futura[top].sum()
        gain=g.venta_futura[top].to_numpy(); ideal=np.sort(g.venta_futura.to_numpy())[::-1][:k]
        disc=np.r_[1,1/np.log2(np.arange(2,k+1))]
        nd=(gain*disc).sum()/(ideal*disc).sum() if ideal.sum()>0 else np.nan
        rho=spearmanr(sc,g.ycont).statistic if len(g)>2 else np.nan
        out.append((d,h/k,g.venta_futura[top].sum()/g.venta_futura.sum() if g.venta_futura.sum()>0 else np.nan,nd,rho))
    o=pd.DataFrame(out,columns=['dep','prec','cap','ndcg','rho']).set_index('dep')
    return 100*hits/sel, 100*cap/te.venta_futura.sum(), o.ndcg.mean(), o.rho.mean(), o
res={}; per={}
for c in S: a,b,n,r,o=metr(S[c]); res[c]=(a,b,n,r); per[c]=o
R=pd.DataFrame(res,index=['Precisión','Captura','NDCG@20%','Spearman']).T; print(R.round(3)); R.to_csv(W+'tabla32_reconstruida.csv')
# pruebas
tests=[]
for m_,col in [('Spearman','rho'),('NDCG@20%','ndcg'),('Captura','cap')]:
    mat=pd.DataFrame({c:per[c][col] for c in S}).dropna()
    fr=friedmanchisquare(*[mat[c] for c in mat])
    ps=[]
    for c in mat.columns[1:]:
        ps.append((c,wilcoxon(mat[c],mat['M0: venta'],alternative='greater',zero_method='wilcox').pvalue))
    order=np.argsort([p for _,p in ps]); m=len(ps); adj=[None]*m; prev=0
    for rank,i in enumerate(order): prev=max(prev,min(1,(m-rank)*ps[i][1])); adj[i]=prev
    for (c,p),pa in zip(ps,adj): tests.append((m_,fr.statistic,fr.pvalue,len(mat),c,p,pa))
T=pd.DataFrame(tests,columns=['metrica','friedman_chi2','friedman_p','deptos','modelo','wilcoxon_p','holm_p']); print(T.round(4).to_string(index=False)); T.to_csv(W+'pruebas.csv',index=False)
# bootstrap M0 captura
rng=np.random.default_rng(42); caps=[]
groups={d:g.index.to_numpy() for d,g in te.groupby('dep')}
for b in range(1000):
    num=den=0
    for d,ix in groups.items():
        s=rng.choice(ix,len(ix),replace=True); g=te.loc[s]; sc=S['M0: venta'][s]
        k=int(np.ceil(.2*len(s))); top=np.argsort(-sc.to_numpy(),kind='stable')[:k]
        num+=g.venta_futura.to_numpy()[top].sum(); den+=g.venta_futura.sum()
    caps.append(100*num/den)
print('IC M0 captura',np.percentile(caps,[2.5,97.5]).round(2))
