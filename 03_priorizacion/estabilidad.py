"""Estabilidad del puntaje aplicado a B1 y B2; B1 es descriptivo en modelos entrenados con B1."""
from insumos import *
import ast,sys
from scipy.stats import kendalltau
from lightgbm import LGBMClassifier
sys.path.insert(0,str(Path('paso_4').resolve()))
from grupos import agrupar
sc,per=agrupar(a,cols[:6]);a=a.join(sc)
params=pd.read_csv(out/'clasificacion.csv').set_index('modelo').parametros
prf=ast.literal_eval(params.RF12); ph=ast.literal_eval(params.HGB12)
lgb=pd.read_csv(out/'clasificacion_lightgbm.csv').iloc[0]
p=ast.literal_eval(lgb.parametros)
models={'LR12':make_pipeline(StandardScaler(),LogisticRegression(C=float(params.LR12),max_iter=1000)),
'HGB12':HistGradientBoostingClassifier(max_leaf_nodes=ph[0],learning_rate=ph[1],min_samples_leaf=ph[2],max_iter=300,early_stopping=True,random_state=42),
'RF12':RandomForestClassifier(n_estimators=500,max_depth=prf[0],min_samples_leaf=prf[1],max_features=prf[2],random_state=42,n_jobs=6),
'LGB12':LGBMClassifier(n_estimators=int(lgb.iteraciones),num_leaves=p[0],learning_rate=p[1],min_child_samples=p[2],colsample_bytree=p[3],random_state=42,verbosity=-1,n_jobs=3)}
for nm,m in models.items():
    m.fit(A,a.clase)
    for t,xx in [(a,A),(b,B)]:t[nm]=m.predict_proba(xx)[:,list(m.classes_).index('Alta')]*100
m=make_pipeline(StandardScaler(),LogisticRegression(C=10,max_iter=500)).fit(a[cols[:6]],a.clase)
a['M4_LR']=m.predict_proba(a[cols[:6]])[:,list(m.classes_).index('Alta')]*100
rows=[]
for nm in ['M0','M1','M2_EQ','M3_KM_EQ','M3_FCM_EQ','M4_LR',*models]:
    def rangos(t):
        s=t.sort_values([nm,'venta','codigo'],ascending=[False,False,True])
        return s.groupby('dep').cumcount()
    r=b[['dep']].join(rangos(a).rename('antes'),how='inner').join(rangos(b).rename('despues'))
    for dep,g in r.groupby('dep'):
        if len(g)>=2:rows.append([nm,dep,len(g),kendalltau(g.antes,g.despues).statistic])
pd.DataFrame(rows,columns=['modelo','departamento','comunes','tau']).to_csv(out/'estabilidad.csv',index=False)
