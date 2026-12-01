"""Explicaciones y comprobación del agrupamiento con pesos iguales, condicionado a clases suficientes."""
import os,sys
if os.environ.get('TESIS_SHAP_PATH'):sys.path.append(os.environ['TESIS_SHAP_PATH'])
import numpy as np
import pandas as pd
from pathlib import Path
from scipy.spatial.distance import cdist
from sklearn.cluster import KMeans
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import StratifiedKFold,cross_val_score
import shap
out=Path(__file__).resolve().parent
x=pd.read_csv('paso_4/matriz_2024.csv.gz',sep=';',decimal=',',dtype={'codigo':str}).set_index('codigo')
seleccion=pd.read_csv('paso_4/Agrupamientos.csv',sep=';',decimal=',')
cols=[v for v in x if v.startswith('z_')]
todos=[]; resumen=[]; explicaciones=[]
for _,fila in seleccion.iterrows():
    dep=fila.departamento;fcm=fila.modelo=='M3_FCM_EQ'
    h=x[x.dep.eq(dep)];a=h[cols].to_numpy()/np.sqrt(len(cols));k=int(fila.k)
    if not k:continue
    km=KMeans(n_clusters=k,n_init=50,max_iter=500,random_state=42).fit(a)
    centers=km.cluster_centers_
    if fcm:
        for _ in range(1000):
            u=1/np.maximum(cdist(a,centers,'sqeuclidean'),1e-20);u/=u.sum(axis=1)[:,None]
            new=(u*u).T@a/(u*u).sum(axis=0)[:,None];delta=np.abs(centers-new).max();centers=new
            if delta<1e-5:break
        u=1/np.maximum(cdist(a,centers,'sqeuclidean'),1e-20);u/=u.sum(axis=1)[:,None]
        labels=u.argmax(1);pertenencia=u.max(1)
    else:
        labels=km.labels_;pertenencia=np.ones(len(h))
    priority=np.argsort(np.argsort(-centers.mean(1)))+1
    labels=priority[labels]
    for code,lab,mem in zip(h.index,labels,pertenencia):
        todos.append((dep,code,fila.modelo,lab,mem,bool(fcm and mem<.6)))
    count=np.unique(labels,return_counts=True)[1]
    if len(count)<2 or count.min()<5:
        resumen.append((dep,fila.modelo,len(h),np.nan,'Clase con menos de cinco productos'));continue
    rf=RandomForestClassifier(n_estimators=300,n_jobs=3,random_state=42)
    folds=StratifiedKFold(5,shuffle=True,random_state=42)
    scores=cross_val_score(rf,a,labels,cv=folds,scoring='accuracy')
    resumen.append((dep,fila.modelo,len(h),scores.mean(),'Evaluado'))
    rf.fit(a,labels);rng=np.random.default_rng(42)
    idx=np.sort(rng.choice(len(h),min(40,len(h)),replace=False))
    # Explicaciones locales, escala de probabilidad de la clase asignada al producto.
    valores=shap.TreeExplainer(rf).shap_values(a[idx],check_additivity=False)
    for j,i in enumerate(idx):
        c=np.flatnonzero(rf.classes_==labels[i])[0]
        explicaciones.append([dep,fila.modelo,h.index[i],labels[i],*valores[j,:,c]])
pd.DataFrame(todos,columns=['departamento','codigo','modelo','grupo_prioridad','pertenencia','frontera']).to_csv(out/'membresias.csv.gz',index=False)
pd.DataFrame(resumen,columns=['departamento','modelo','productos','exactitud_5_pliegues','estado']).to_csv(out/'validacion_sustituto.csv',index=False)
pd.DataFrame(explicaciones,columns=['departamento','modelo','codigo','grupo',*cols]).to_csv(out/'shap_local_grupos.csv.gz',index=False)
