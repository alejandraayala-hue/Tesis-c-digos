"""Desde la carpeta que contiene paso_2, Tesis_limpieza y paso_4: python3 paso_4/evaluar.py"""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import wilcoxon
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import f1_score,roc_auc_score

out=Path(__file__).resolve().parent
mensual=pd.read_csv('paso_2/resultados/base_producto_mes.csv.gz',sep=';',dtype={'codigo':str},keep_default_na=False)
mensual=mensual.loc[(mensual.codigo!='0') & mensual.estado_ficha.eq('Con ficha') &
    ~mensual.categoria.str.strip().str.upper().isin(['','SIN FICHA','NO DEFINIDO','SIN DEFINIR'])].copy()
mensual['anio']=mensual.periodo.str[:4].astype(int)
mensual['venta']=mensual.importe_cent/100
mensual['unidades']=mensual.cantidad_10000/10000
anual=mensual.groupby(['anio','codigo']).agg(venta=('venta','sum'),frecuencia=('tickets','sum'),
    unidades=('unidades','sum'),nombre=('nombre','first'),dep=('categoria','first'),familia=('sub_categoria','first'))
semanal=pd.read_csv('Tesis_limpieza/paneles/consulta/producto_semanal.csv.gz',sep=';',dtype={'codigo':str})
lunes=pd.to_datetime(semanal.periodo)
semanal['anio']=lunes.dt.year
semanal=semanal.loc[lunes.dt.year.eq((lunes+pd.Timedelta(days=6)).dt.year)&lunes.dt.year.isin([2023,2024])&
                       semanal.cantidad_10000.gt(0)].copy()
semanal['t']=(pd.to_datetime(semanal.periodo)-pd.Timestamp('2018-12-31')).dt.days//7
q=semanal.cantidad_10000/10000
semanal=semanal.assign(q=q,q2=q*q,l=np.log1p(q),tl=semanal.t*np.log1p(q))
sem=semanal.groupby(['anio','codigo']).agg(a=('t','min'),b=('t','max'),q=('q','sum'),q2=('q2','sum'),l=('l','sum'),tl=('tl','sum'))
n=sem.b-sem.a+1
sem['cv']=np.sqrt(((sem.q2-sem.q**2/n)/(n-1).where(n>1)).clip(lower=0))/(sem.q/n)
sem['tendencia']=(sem.tl-(sem.a+sem.b)*sem.l/2)/(n*(n**2-1)/12).where(n>1)
criterios=['venta','unidades','frecuencia','crecimiento','tendencia','estabilidad']
zcols=['z_'+c for c in criterios]
def matriz(year):
    t=anual.loc[year].copy().join(sem.loc[year,['cv','tendencia']])
    t=t[t.venta.gt(0)].sort_values(['dep','venta','codigo'],ascending=[True,False,True])
    anterior=anual.loc[year-1].venta.reindex(t.index)
    t['crecimiento']=t.venta/anterior.where(anterior>0)-1
    t['estabilidad']=-t.cv
    g=t.groupby('dep')
    acumulado=g.venta.cumsum()/g.venta.transform('sum')
    t['ABC']=np.select([acumulado<=.8,acumulado<=.95],['A','B'],default='C')
    t['XYZ']=np.select([t.cv<=.5,t.cv<=1,t.cv.notna()],['X','Y','Z'],default='ND')
    t['M1']=t.ABC.map({'A':6,'B':3,'C':0})+t.XYZ.map({'X':3,'Y':2,'Z':1,'ND':.5})
    t['M0']=t.venta
    for c,z in zip(criterios,zcols):
        v=np.log1p(t[c]) if c in criterios[:3] else t[c]
        gr=v.groupby(t.dep)
        lo,hi=gr.transform('quantile',.01),gr.transform('quantile',.99)
        t[z]=((v.clip(lo,hi)-lo)/(hi-lo).where(hi>lo)).fillna(.5)
    t['M2_EQ']=100*t[zcols].mean(axis=1)
    futuro=anual.loc[year+1]
    t['venta_futura']=futuro.venta.reindex(t.index).fillna(0)
    t['tickets_futuros']=futuro.frecuencia.reindex(t.index).fillna(0)
    t['y']=(g.venta_futura.rank(pct=True)+g.tickets_futuros.rank(pct=True))/2
    pct=g.y.rank(pct=True)
    t['clase']=np.select([t.tickets_futuros.eq(0),pct>2/3,pct>1/3],['Baja','Alta','Media'],default='Baja')
    return t
train,test=matriz(2023),matriz(2024)
# Una categoría con una sola observación se reserva para el entrenamiento.
estrato=train.dep+'|'+train.clase
repetido=estrato.map(estrato.value_counts()).ge(2)
tr,va=train_test_split(train.index[repetido],test_size=.2,stratify=estrato[repetido],random_state=42)
tr=tr.union(train.index[~repetido])
def regresion(c):
    return make_pipeline(StandardScaler(),LogisticRegression(C=c,max_iter=500))
grid=[]
for c in [.01,.1,1,10]:
    m=regresion(c).fit(train.loc[tr,zcols],train.loc[tr,'clase'])
    grid.append((f1_score(train.loc[va,'clase'],m.predict(train.loc[va,zcols]),average='macro'),c))
best=max(grid,key=lambda a:a[0])[1]
m=regresion(best).fit(train[zcols],train.clase)
test['M4_LR']=100*m.predict_proba(test[zcols])[:,list(m.classes_).index('Alta')]
from grupos import agrupar
clusters,perfil=agrupar(test,zcols)
test=test.join(clusters)
perfil.to_csv(out/"Agrupamientos.csv",sep=";",decimal=",",index=False)
clas=pd.DataFrame([dict(C=best,F1_macro=f1_score(test.clase,m.predict(test[zcols]),average='macro'),
                 AUC_OVR_macro=roc_auc_score(test.clase,m.predict_proba(test[zcols]),labels=m.classes_,multi_class='ovr'))])
rows=[]
for dep,h in test.groupby('dep'):
    ideal=np.sort(h.venta_futura)[::-1]
    real=h.sort_values(['y','venta_futura','codigo'],ascending=[False,False,True]).head(int(np.ceil(.2*len(h))))
    top=set(real.index[real.tickets_futuros.gt(0)])
    for nombre in ['M0','M1','M2_EQ','M3_KM_EQ','M3_FCM_EQ','M4_LR']:
        s=h.sort_values([nombre,'venta','codigo'],ascending=[False,False,True])
        rho=pd.Series(np.arange(len(s),0,-1),index=s.index).corr(s.y,method='spearman') if s.y.nunique()>1 else np.nan
        row=dict(departamento=dep,modelo=nombre,n=len(s),spearman=rho,venta_comparable=s.venta_futura.sum())
        for pct in [10,20,30]:
            k=int(np.ceil(len(h)*pct/100))
            a=s.head(k)
            peso=1/np.log2(np.maximum(2,np.arange(1,k+1)))
            row['venta_seleccionada_'+str(pct)]=a.venta_futura.sum()
            row['k'+str(pct)]=k
            row['aciertos'+str(pct)]=len(top.intersection(a.index))
            row['captura'+str(pct)]=a.venta_futura.sum()/ideal.sum() if ideal.sum() else np.nan
            row['ndcg'+str(pct)]=np.dot(peso,a.venta_futura)/np.dot(peso,ideal[:k]) if ideal.sum() else np.nan
        rows.append(row)
detalle=pd.DataFrame(rows)
tabla=[]
for nombre,d in detalle.groupby('modelo',sort=False):
    tabla.append(dict(modelo=nombre,elegibles=len(test),seleccionados=int(d.k20.sum()),aciertos=int(d.aciertos20.sum()),
        precision20=d.aciertos20.sum()/d.k20.sum(),captura20=d.venta_seleccionada_20.sum()/d.venta_comparable.sum(),
        captura20_de_toda_venta_conciliada=d.venta_seleccionada_20.sum()/pd.read_csv('Tesis_limpieza/controles/control_mensual.csv',sep=';',decimal=',').query("mes >= '2025-01' and mes <= '2025-12'").conciliado_Gs.sum(),
        ndcg20_media_departamentos=d.ndcg20.mean(),spearman_media_departamentos=d.spearman.mean()))
resumen=pd.DataFrame(tabla)
pruebas=[]
for metrica in ['spearman','ndcg20','captura20']:
    a=detalle.pivot(index='departamento',columns='modelo',values=metrica)
    temp=[]
    for mod in ['M1','M2_EQ','M3_KM_EQ','M3_FCM_EQ','M4_LR']:
        diff=(a[mod]-a.M0).dropna()
        temp.append(dict(metrica=metrica,modelo=mod,pares=len(diff),p=wilcoxon(diff,alternative='greater').pvalue if diff.ne(0).any() else 1))
    temp.sort(key=lambda x:x['p'])
    acumulado=0
    for i,r in enumerate(temp):
        acumulado=max(acumulado,min(1,(len(temp)-i)*r['p']))
        r['p_Holm']=acumulado
    pruebas.extend(temp)
with pd.ExcelWriter(out/'Comparacion_2025.xlsx') as w:
    for nombre,datos in [('Resumen',resumen),('Por departamento',detalle),('Wilcoxon Holm',pd.DataFrame(pruebas)),('Regresion',clas),
                         ('Validacion 2023',pd.DataFrame(grid,columns=['F1_macro','C']))]:
        datos.to_excel(w,sheet_name=nombre,index=False)
        hoja=w.sheets[nombre]
        if hasattr(hoja,'set_column'): hoja.set_column(0,len(datos.columns)-1,23);hoja.freeze_panes(1,1)
for y,t in [(2023,train),(2024,test)]:
    t.to_csv(out/f'matriz_{y}.csv.gz',sep=';',decimal=',',index_label='codigo')
print(resumen.to_string(index=False)); print(clas);print(pd.DataFrame(pruebas))
