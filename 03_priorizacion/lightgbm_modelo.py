from insumos import *
from lightgbm import LGBMClassifier,early_stopping
def crear(p,n):
    leaves,lr,child,frac=p
    return LGBMClassifier(n_estimators=n,learning_rate=lr,num_leaves=leaves,min_child_samples=child,colsample_bytree=frac,n_jobs=3,verbosity=-1,random_state=42)
scores=[]
for param in product([15,31,63],[.01,.05,.1],[10,30,100],[.6,.8,1.]):
    model=crear(param,2000).fit(X,a.loc[ti,'clase'],eval_set=[(V,a.loc[vi,'clase'])],callbacks=[early_stopping(50,verbose=False)])
    it=max(200,model.best_iteration_)
    if it!=model.best_iteration_:model=crear(param,it).fit(X,a.loc[ti,'clase'])
    scores.append((f1_score(a.loc[vi,'clase'],model.predict(V),average='macro'),it,param))
    pd.DataFrame(scores,columns=['F1','iter','parametros']).to_csv(out/'malla_lightgbm.csv',index=False)
score,it,param=max(scores,key=lambda v:v[0])
modelo=crear(param,it).fit(A,a.clase)
prob=modelo.predict_proba(B)
pd.Series(100*prob[:,list(modelo.classes_).index('Alta')],index=b.index,name='LGB12').to_csv(out/'puntaje_lgb.csv.gz')
pd.DataFrame([dict(F1=f1_score(b.clase,modelo.predict(B),average='macro'),AUC=roc_auc_score(b.clase,prob,labels=modelo.classes_,multi_class='ovr'),iteraciones=it,parametros=str(param))]).to_csv(out/'clasificacion_lightgbm.csv',index=False)
# Contribuciones TreeSHAP de la clase Alta en escala de margen.
con=modelo.booster_.predict(B,pred_contrib=True).reshape(len(B),len(modelo.classes_),len(cols)+1)[:,list(modelo.classes_).index('Alta'),:-1]
pd.Series(np.abs(con).mean(axis=0),index=cols,name='SHAP_absoluto_medio').sort_values(ascending=False).to_csv(out/'shap_lightgbm.csv')
pd.DataFrame(con,index=b.index,columns=cols).to_csv(out/'shap_local.csv.gz')
