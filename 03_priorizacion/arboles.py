from insumos import *
grid=[]; metrics=[]; importancia=[]
def comparar(nombre,parametros,crear):
    best_score=-1
    for param in parametros:
        mod=crear(param).fit(X,a.loc[ti,'clase'])
        score=f1_score(a.loc[vi,'clase'],mod.predict(V),average='macro')
        grid.append((nombre,str(param),score))
        if score>best_score:
            best_score,best=score,param
    model=crear(best).fit(A,a.clase)
    prob=model.predict_proba(B)
    b[nombre]=prob[:,list(model.classes_).index('Alta')]*100
    metrics.append((nombre,str(best),best_score,f1_score(b.clase,model.predict(B),average='macro'),roc_auc_score(b.clase,prob,labels=model.classes_,multi_class='ovr')))
    imp=permutation_importance(model,B,b.clase,scoring='f1_macro',n_repeats=3,max_samples=3000,random_state=42)
    importancia.extend((nombre,c,i) for c,i in zip(cols,imp.importances_mean))
    print(nombre,best,best_score,flush=True)
comparar('LR12',[.01,.1,1,10],lambda c:make_pipeline(StandardScaler(),LogisticRegression(C=c,max_iter=1000)))
comparar('HGB12',list(product([15,31,63],[.05,.1],[10,30])),lambda p:HistGradientBoostingClassifier(max_leaf_nodes=p[0],learning_rate=p[1],min_samples_leaf=p[2],max_iter=300,early_stopping=True,random_state=42))
comparar('RF12',list(product([6,10,16,None],[1,5,20],['sqrt',.3,.6])),lambda p:RandomForestClassifier(n_estimators=500,max_depth=p[0],min_samples_leaf=p[1],max_features=p[2],random_state=42,n_jobs=8))
pd.DataFrame(grid,columns=['modelo','parametros','F1_validacion']).to_csv(out/'ajuste.csv',index=False)
pd.DataFrame(metrics,columns=['modelo','parametros','F1_validacion','F1_2025','AUC_2025']).to_csv(out/'clasificacion.csv',index=False)
pd.DataFrame(importancia,columns=['modelo','variable','perdida_F1']).to_csv(out/'importancia.csv',index=False)
b[['LR12','RF12','HGB12']].to_csv(out/'puntajes.csv.gz')
