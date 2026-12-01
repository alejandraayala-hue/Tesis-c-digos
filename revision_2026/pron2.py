import numpy as np, pandas as pd, sys, warnings; warnings.filterwarnings('ignore')
sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from ets import ajustar
from sklearn.ensemble import HistGradientBoostingRegressor
O=pd.Timestamp('2018-12-31'); H=13
P=pd.concat([pd.read_csv(f'trabajo/panel/sem_{y}.csv') for y in ['2021','2022','2023','2024','2025','2026']])
P=P.groupby(['codigo','semana']).cantidad_10000.sum().div(1e4).unstack(fill_value=0.)
wk_last=(pd.Timestamp('2026-06-22')-O).days//7
P=P.reindex(columns=range(P.columns.min(),wk_last+1),fill_value=0.)
BASE=P.columns.min()
fecha=lambda w: O+pd.Timedelta(weeks=int(w)+int(BASE))
CODE=50953
# --- universo para el modelo global: productos de venta regular (suave) con historia larga
act=(P>0).sum(axis=1); cand=P[act>=200].index
rng=np.random.default_rng(42); glob=pd.Index(sorted(set(rng.choice(cand,min(1500,len(cand)),replace=False))|{CODE}))
print('productos para modelo global',len(glob))
def feats(Y,o,h):
    """Variables al origen o (última semana observada o-1) para predecir semana o+h-1."""
    last=Y[:,o-13:o]; t=o+h-1
    woy=np.array([fecha(t).isocalendar()[1]]*len(Y))
    lvl4=Y[:,o-4:o].mean(1); lvl13=last.mean(1); lvl52=Y[:,o-52:o].mean(1)+1e-6
    ly=Y[:,t-52]; ly2=Y[:,t-104] if t-104>=0 else ly
    return np.c_[lvl4/lvl52,lvl13/lvl52,Y[:,o-1]/lvl52,ly/lvl52,ly2/lvl52,Y[:,t-53:t-50].mean(1)/lvl52,np.full(len(Y),h),woy,np.full(len(Y),fecha(t).month)],lvl52
def global_model(o_list_train,origin,Ymat):
    X=[];y=[]
    for o in o_list_train:
        for h in range(1,H+1):
            f,s=feats(Ymat,o,h); X.append(f); y.append(Ymat[:,o+h-1]/s)
    X=np.vstack(X); y=np.concatenate(y); y=np.clip(y,0,5)
    m=HistGradientBoostingRegressor(max_iter=300,learning_rate=.05,max_leaf_nodes=31,min_samples_leaf=50,loss='absolute_error',random_state=42).fit(X,y)
    out=[]
    i=list(glob).index(CODE)
    for h in range(1,H+1):
        f,s=feats(Ymat[[i]],origin,h); out.append(m.predict(f)[0]*s[0])
    return np.array(out)
def fourier_level(y,K=2,m=52.18):
    n=len(y); t=np.arange(n+H)
    F=np.column_stack([np.ones(n+H)]+[f(2*np.pi*k*t/m) for k in range(1,K+1) for f in (np.sin,np.cos)])
    beta=np.linalg.lstsq(F[:n],y,rcond=None)[0]; seas=F[:,1:]@beta[1:]
    aic,fc,_,_=ajustar(y-seas[:n],0,0,0); return fc+seas[n:]
def metodos(y,origin,Ymat):
    r={}
    r['Nivel']=ajustar(y,0,0,0)[1]
    r['Nivel y estacionalidad semanal']=ajustar(y,0,0,1)[1]
    r['Nivel y patrón anual suavizado']=fourier_level(y)
    r['Modelo global (aprendizaje automático)']=global_model([origin-k for k in range(13,13+104,8) if origin-k-104>=0],origin,Ymat)
    r['Combinación']=np.mean([r[k] for k in ['Nivel','Nivel y patrón anual suavizado','Modelo global (aprendizaje automático)']],axis=0)
    return r
Yg=P.loc[glob].to_numpy(); serie=P.loc[CODE].to_numpy()
w2026=(pd.Timestamp('2026-01-05')-O).days//7-BASE
# --- prueba en 2025: orígenes cada 4 semanas entre enero y septiembre de 2025
orig=[(pd.Timestamp('2025-01-06')-O).days//7-BASE+4*k for k in range(10)]
err={}
for o in orig:
    y=serie[o-156:o]; real=serie[o:o+H]
    for k,v in metodos(y,o,Yg[:, :]).items(): err.setdefault(k,[]).append(np.abs(real-v).mean())
bt=pd.Series({k:np.mean(v) for k,v in err.items()}).sort_values(); print('Error absoluto medio en la prueba de 2025 (10 orígenes):'); print(bt.round(1))
best=bt.index[0]
r=metodos(serie[w2026-156:w2026],w2026,Yg); real=serie[w2026:w2026+H]
res=pd.DataFrame({k:[np.abs(real-v).mean(),100*np.mean(np.abs(real-v)/real),100*(v.sum()/real.sum()-1)] for k,v in r.items()},index=['MAE','MAPE','sesgo']).T
print('Contraste con enero-marzo 2026:'); print(res.round(1)); print('elegido en 2025:',best)
pd.to_pickle(dict(r=r,real=real,bt=bt,best=best,res=res,w2026=w2026,serie=serie),'trabajo/oe/pron2.pkl')
