"""Exploración M3 por departamento en el escenario de pesos iguales."""
import numpy as np
import pandas as pd
from scipy.spatial.distance import cdist
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score,calinski_harabasz_score,davies_bouldin_score

def agrupar(t,cols):
    resultados=[]
    puntajes=pd.DataFrame(index=t.index,columns=['M3_KM_EQ','M3_FCM_EQ'],dtype=float)
    for dep,g in t.groupby('dep'):
        x=g[cols].to_numpy()/np.sqrt(len(cols))
        candidatos=[]
        for k in range(3,min(7,len(np.unique(x,axis=0))-1)+1):
            modelo=KMeans(n_clusters=k,n_init=50,max_iter=500,random_state=42).fit(x)
            centros=modelo.cluster_centers_
            for modo in ['M3_KM_EQ','M3_FCM_EQ']:
                if modo=='M3_KM_EQ':
                    etiquetas=modelo.labels_
                    prioridad=centros.mean(axis=1)[etiquetas]
                    pc=np.nan
                else:
                    for it in range(1000):
                        d=np.maximum(cdist(x,centros,'sqeuclidean'),1e-20)
                        u=1/d
                        u/=u.sum(axis=1,keepdims=True)
                        nuevo=(u**2).T@x/(u**2).sum(axis=0)[:,None]
                        cambio=np.max(abs(nuevo-centros))
                        centros=nuevo
                        if cambio<1e-5:break
                    inv=1/np.maximum(cdist(x,centros,'sqeuclidean'),1e-20)
                    u=inv/inv.sum(axis=1,keepdims=True)
                    etiquetas=u.argmax(axis=1);pc=(u**2).sum(axis=1).mean()
                    prioridad=u@centros.mean(axis=1)
                if len(np.unique(etiquetas))<2:continue
                # Muestra estratificada con cada grupo representado.
                rng=np.random.default_rng(42)
                muestra=np.unique(np.r_[rng.choice(len(x),size=min(len(x),1200),replace=False),
                                   [np.flatnonzero(etiquetas==c)[0] for c in np.unique(etiquetas)]])
                candidatos.append((modo,k,silhouette_score(x[muestra],etiquetas[muestra]),
                    davies_bouldin_score(x,etiquetas),calinski_harabasz_score(x,etiquetas),pc,
                    prioridad*100*np.sqrt(len(cols))))
        for modo in puntajes.columns:
            op=[v for v in candidatos if v[0]==modo]
            if not op:
                puntajes.loc[g.index,modo]=g.M2_EQ
                resultados.append([dep,modo,0,None,None,None,None]);continue
            tabla=pd.DataFrame([r[2:5] for r in op])
            idx=(tabla[0].rank(ascending=False)+tabla[1].rank()+tabla[2].rank(ascending=False)).idxmin()
            win=op[idx]
            resultados.append([dep,*win[:6]])
            puntajes.loc[g.index,modo]=win[-1]
    return puntajes,pd.DataFrame(resultados,columns=['departamento','modelo','k','silueta','DB','CH','PC'])
