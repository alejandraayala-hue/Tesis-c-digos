import numpy as np, pandas as pd, os
W='trabajo/'; T='trabajo/tablero/'; os.makedirs(T,exist_ok=True)
te=pd.read_pickle(W+'oe/te.pkl'); contrib=pd.read_pickle(W+'oe/contrib.pkl')
b=te.rename(columns={'V':'venta'}).copy(); b.index.name='codigo'
cols=['dep','familia','nombre','venta','ABC','meses','tendencia','p','asociado_A_lift3','frontera','sin_membresia','estrategico','IP','accion','protegido','venta_futura','M4']
b[cols].to_csv(T+'productos.csv.gz')
sc=pd.read_csv(W+'oe/escenarios_m0_m4.csv')
sc=sc[sc.escenario.isin(['E1_M0','E2_M0','E3','E4'])].copy()
sc['escenario']=sc.escenario.str.replace('_M0','')
e0=pd.DataFrame([dict(escenario='E0',replica=0,retiros=0,venta_retirada=0,tickets_2025=0,tickets_ene_jun=0,retiros_A=0,retiros_B=0,retiros_C=0,ret_0=100.,ret_25=100.,ret_50=100.)])
sc=pd.concat([e0,sc]); obs=int((te.venta_futura>0).sum())
sc['surtido_observado_restante']=obs-sc.retiros  # aproximación: retirados con venta 2025
sc=sc.rename(columns={'ret_0':'retencion_0','ret_25':'retencion_25','ret_50':'retencion_50','tickets_2025':'tickets_solo_retirados_2025'})
sc.to_csv(T+'escenarios.csv',index=False)
cm=pd.concat([pd.read_csv(W+f'codmes_{y}.csv',dtype={'codigo':str}) for y in range(2019,2025)])
cm=cm[cm.codigo!='0']; cm['codigo']=cm.codigo.astype(np.int64)
h=cm[cm.codigo.isin(te.index)].rename(columns={'mes':'periodo','venta_cent':'importe_cent'})
h[['codigo','periodo','importe_cent']].to_csv(T+'historia.csv.gz',index=False)
sh=contrib.copy(); sh.columns=['venta','unidades','frecuencia','crecimiento','tendencia','estabilidad']; sh.index.name='codigo'
sh.to_csv(T+'shap_local.csv.gz')
print('ok',len(b),len(sc),len(h))
