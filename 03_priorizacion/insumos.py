"""Desde la raíz del proyecto: python cierre/calculo/arboles.py. Usa los cortes del paso 4."""
from pathlib import Path
from itertools import product
import json
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier,HistGradientBoostingClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import f1_score,roc_auc_score
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
out=Path(__file__).resolve().parent
def cargar(year):
    return pd.read_csv(f'paso_4/matriz_{year}.csv.gz',sep=';',decimal=',',dtype={'codigo':str}).set_index('codigo')
a,b=cargar(2023),cargar(2024)
p=pd.read_csv('paso_2/resultados/base_producto_mes.csv.gz',usecols=['codigo','periodo','importe_cent','cantidad_10000'],dtype={'codigo':str},sep=';')
p['mes_n']=p.periodo.str[:4].astype(int)*12+p.periodo.str[5:].astype(int)
for year,t in [(2023,a),(2024,b)]:
    h=p[p.mes_n<=year*12+12]
    t['antiguedad']=year*12+13-h.groupby('codigo').mes_n.min().reindex(t.index)
    t['precio']=t.venta/t.unidades.replace(0,np.nan)
    prev=h[h.periodo.str.startswith(str(year-1))].groupby('codigo')[['importe_cent','cantidad_10000']].sum()
    t['cambio_precio']=t.precio/(100*prev.importe_cent/prev.cantidad_10000).reindex(t.index)-1
    t['meses_mov']=h[h.periodo.str.startswith(str(year))].groupby('codigo').size().reindex(t.index)
    for c in ['dep','familia']:
        t[c+'_freq']=t[c].map(t[c].value_counts(normalize=True))
cols=[s for s in a if s.startswith('z_')]+['antiguedad','precio','cambio_precio','meses_mov','dep_freq','familia_freq']
tr=a.dep+'|'+a.clase
repeated=tr.map(tr.value_counts()).ge(2)
ti,vi=train_test_split(a.index[repeated],test_size=.2,random_state=42,stratify=tr[repeated])
ti=ti.union(a.index[~repeated])
def features(train,other):
    x=train[cols].replace([np.inf,-np.inf],np.nan)
    med=x.median()
    return x.fillna(med),other[cols].replace([np.inf,-np.inf],np.nan).fillna(med)
X,V=features(a.loc[ti],a.loc[vi])
A,B=features(a,b)
