"""Regresión de ventas diarias por departamento con errores HAC en tiempo calendario."""
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import norm
from indicadores import anual, escribir, ORIGEN

def estimar(venta,X):
    presente=venta.gt(0).to_numpy()
    y=np.log(venta.to_numpy()[presente])
    sub=X.loc[presente]
    # Omite niveles sin observaciones y comprueba la identificabilidad del contraste.
    medios=sub.nunique()
    cols=['constante',*medios[(medios>1)&(medios.index!='constante')].index]
    datos=sub[cols].to_numpy()
    k=np.linalg.matrix_rank(datos)
    if len(y)<=k+1:return []
    pinv=np.linalg.pinv(datos);proy=pinv@datos
    beta=pinv@y
    score=np.zeros((len(X),len(cols)))
    score[presente]=datos*(y-datos@beta)[:,None]
    meat=score.T@score
    for h in range(1,8):
        cov=score[h:].T@score[:-h]
        meat+=(1-h/8)*(cov+cov.T)
    inv=pinv@pinv.T
    var=inv@meat@inv*len(y)/(len(y)-k)
    se=np.sqrt(np.maximum(np.diag(var),0))
    resultados=[]
    for i,nombre in enumerate(cols):
        if nombre=='constante':continue
        identificable=np.isclose(proy[i,i],1,atol=1e-8)
        b=beta[i] if identificable else np.nan
        z=norm.ppf(.975)*se[i]
        puntos=np.expm1(np.clip([b,b-z,b+z],-700,700))*100
        resultados.append((nombre,len(y),int(sub[nombre].sum()),identificable,*puntos))
    return resultados

def ejecutar(ag,ev):
    df=anual(ag,'diario')
    grupos=pd.read_csv(ag/'grupos.csv').set_index('grupo').departamento.to_dict()
    grupos.update({-1:'Sin ficha',-2:'Código 0'})
    dias=pd.date_range('2019-01-01','2026-06-30')
    df['fecha']=ORIGEN+pd.to_timedelta(df.periodo,unit='D')
    df['departamento']=df.codigo.map(grupos)
    diario=df.groupby(['fecha','departamento']).importe_cent.sum().unstack().reindex(dias).fillna(0)/100
    diario=diario.drop(columns='Código 0');diario['Tienda sin código 0']=diario.sum(axis=1)
    escribir(diario.rename_axis('fecha'),ev/'venta_diaria_departamentos.csv')
    f=pd.to_datetime(pd.read_csv(ev/'feriados_y_fuentes.csv',sep=';').fecha)
    X=pd.DataFrame(index=dias)
    X['constante']=1.
    for etiqueta,serie in [('dia',dias.dayofweek),('mes',dias.month),('año',dias.year)]:
        for val in sorted(set(serie))[1:]:X[f'{etiqueta}_{val}']=(serie==val).astype(float)
    X['feriado']=dias.isin(f).astype(float)
    dic=(dias.month==12)
    X['24_diciembre']=(dic&(dias.day==24)).astype(float)
    X['31_diciembre']=(dic&(dias.day==31)).astype(float)
    X['vispera_comun']=(dias.isin(f-pd.Timedelta(days=1)) & ~dias.isin(f) & ~(dic&np.isin(dias.day,[24,31]))).astype(float)
    rows=[(nombre,*fila) for nombre in diario for fila in estimar(diario[nombre],X)]
    escribir(pd.DataFrame(rows,columns=['departamento','contraste','dias_positivos','dias_con_indicador','estimable','diferencia_pct','IC95_inferior','IC95_superior']).set_index('departamento'),ev/'calendario_regresiones.csv')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('agregados',type=Path);p.add_argument('evidencia',type=Path);a=p.parse_args();ejecutar(a.agregados,a.evidencia)
