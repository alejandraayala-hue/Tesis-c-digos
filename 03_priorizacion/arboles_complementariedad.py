from insumos import *
from lightgbm import LGBMClassifier
from grupos import agrupar
modelos={'RF':lambda:RandomForestClassifier(n_estimators=500,max_depth=None,min_samples_leaf=1,max_features=.6,n_jobs=8,random_state=42),'HGB':lambda:HistGradientBoostingClassifier(max_leaf_nodes=63,learning_rate=.1,min_samples_leaf=30,max_iter=300,early_stopping=True,random_state=42),'LGB':lambda:LGBMClassifier(n_estimators=311,num_leaves=63,learning_rate=.05,min_child_samples=10,colsample_bytree=.8,n_jobs=3,verbosity=-1,random_state=42)}
prev=Path('cierre/calculo')
original=pd.read_csv(prev/'puntajes.csv.gz',dtype={'codigo':str}).set_index('codigo').join(pd.read_csv(prev/'puntaje_lgb.csv.gz',dtype={'codigo':str}).set_index('codigo')).reindex(b.index)
scores={};res=[]
for y,t in [(2023,a),(2024,b)]:
    index=pd.read_csv(out/f'indice_{y}.csv',dtype={'codigo':str}).set_index('codigo')
    assert set(t.index)==set(index.index)
    t['CI']=index.CI
for modo in ['12','13']:
    aa=A.copy();bb=B.copy()
    if modo=='13':aa['CI']=a.CI;bb['CI']=b.CI
    for name,crear in modelos.items():
        modelo=crear().fit(aa,a.clase)
        probs=modelo.predict_proba(bb)
        key=name+modo
        s=probs[:,list(modelo.classes_).index('Alta')]*100
        if modo=='12':np.testing.assert_allclose(s,original[key],atol=1e-8)
        scores[key]=s
        res.append([key,f1_score(b.clase,modelo.predict(bb),average='macro'),roc_auc_score(b.clase,probs,labels=modelo.classes_,multi_class='ovr')])
pd.DataFrame(scores,index=b.index).to_csv(out/'arboles_puntajes.csv.gz')
pd.DataFrame(res,columns=['modelo','F1','AUC']).to_csv(out/'clasificacion_ab.csv',index=False)
