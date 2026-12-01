"""python pesos_ahp.py respuesta_1.xlsx [respuesta_2.xlsx ...]; produce pesos sólo con juicios completos."""
import sys
import pandas as pd
import numpy as np
from pathlib import Path

def calcular(archivos):
    if not archivos:raise ValueError('Faltan formularios con juicios comerciales.')
    bloques={}
    for path in archivos:
        df=pd.read_excel(path,sheet_name='Comparaciones')
        vals={}
        for grupo,izq,der,lado,intensidad,*_ in df.itertuples(index=False,name=None):
            lado=str(lado).strip().upper()
            if lado not in ['I','D','IGUAL'] or pd.isna(intensidad) or float(intensidad) not in range(1,10):
                raise ValueError(f'Juicio incompleto en {path}: {izq} frente a {der}.')
            if (lado=='IGUAL')!=(intensidad==1):raise ValueError('La igualdad requiere intensidad 1.')
            vals[(grupo,izq,der)]=1/intensidad if lado=='D' else intensidad
        if bloques and vals.keys()!=bloques.keys():raise ValueError('Los pares no coinciden entre formularios.')
        for k,v in vals.items():bloques.setdefault(k,[]).append(v)
    grupos=sorted(set(k[0] for k in bloques))
    resultado={}
    for g in grupos:
        pares=[k for k in bloques if k[0]==g]
        criterios=list(dict.fromkeys(c for k in pares for c in k[1:]))
        n=len(criterios)
        if len(pares)!=n*(n-1)//2:raise ValueError(f'Faltan pares en {g}.')
        A=np.eye(n)
        for k in pares:
            i,j=map(criterios.index,k[1:])
            A[i,j]=np.exp(np.log(bloques[k]).mean());A[j,i]=1/A[i,j]
        v,w=np.linalg.eig(A);i=np.argmax(v.real)
        pesos=abs(w[:,i].real);pesos/=pesos.sum()
        cr=(v[i].real-n)/(n-1)/.58 if n==3 else 0.
        if cr>=.1:raise ValueError(f'Revisar comparaciones de {g}: razón de consistencia {cr:.3f}')
        resultado[g]=dict(zip(criterios,pesos))
    return [(g,k,v*resultado['Dimensiones'][g]) for g,par in resultado.items() if g!='Dimensiones' for k,v in par.items()]
if __name__=='__main__':
    r=calcular(sys.argv[1:])
    print(pd.DataFrame(r,columns=['dimension','criterio','peso_global']).to_string(index=False))
