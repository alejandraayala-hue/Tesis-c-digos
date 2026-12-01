"""STL aditiva por lotes de igual longitud. LOESS local lineal con pesos tricúbicos."""
import numpy as np
from scipy.sparse import csr_matrix, coo_matrix

def suavizador(n, amplitud, evaluaciones):
    vecinos=min(n,amplitud)
    xs=np.arange(n)
    t=np.asarray(evaluaciones)
    comienzo=np.clip(t-(vecinos-1)//2,0,n-vecinos)
    x=comienzo[:,None]+np.arange(vecinos)
    dx=x-t[:,None]
    distancia=np.max(abs(dx),axis=1).astype(float)
    if amplitud>n:distancia+=(amplitud-n)//2
    distancia[distancia==0]=1
    pesos=np.maximum(0,1-(abs(dx)/distancia[:,None])**3)**3
    # Una vecindad con un solo dato asigna todo el peso a esa observación.
    fallo=pesos.sum(axis=1)==0
    if fallo.any():
        pesos[fallo]=0
        pesos[np.where(fallo)[0],np.argmin(abs(dx[fallo]),axis=1)]=1
    pesos/=pesos.sum(axis=1)[:,None]
    media=(pesos*dx).sum(axis=1)
    centrado=dx-media[:,None]
    var=(pesos*centrado**2).sum(axis=1)
    factor=np.divide(media,var,out=np.zeros_like(var),where=var>1e-12)
    pesos*=1-factor[:,None]*centrado
    return csr_matrix((pesos.ravel(),(np.repeat(np.arange(len(t)),vecinos),x.ravel())),shape=(len(t),n))

def descomponer(y,periodo=52):
    n=y.shape[0]
    filas=[];columnas=[];valores=[]
    for fase in range(periodo):
        indices=np.arange(fase,n,periodo);k=len(indices)
        op=suavizador(k,7,np.arange(-1,k+1)).tocoo()
        filas.extend((fase+op.row*periodo).tolist())
        columnas.extend(indices[op.col].tolist());valores.extend(op.data.tolist())
    subseries=coo_matrix((valores,(filas,columnas)),shape=(n+2*periodo,n)).tocsr()
    paso_bajo=suavizador(n,53,np.arange(n))
    tendencia=suavizador(n,101,np.arange(n))
    t=np.zeros_like(y)
    for _ in range(5):
        extendida=subseries@(y-t)
        media=extendida
        for ancho in (periodo,periodo,3):
            acum=np.vstack((np.zeros((1,media.shape[1])),np.cumsum(media,axis=0)))
            media=(acum[ancho:]-acum[:-ancho])/ancho
        s=extendida[periodo:-periodo]-paso_bajo@media
        t=tendencia@(y-s)
    return t,s,y-t-s

def intensidad(parte,resto):
    den=np.var(parte+resto,axis=0)
    return np.maximum(0,1-np.divide(np.var(resto,axis=0),den,out=np.ones_like(den),where=den>1e-12))

def calcular(semanal,matriz):
    import pandas as pd
    # El periodo abarca desde martes 01/01/2019 hasta martes 30/06/2026.
    # Para STL se usan únicamente semanas de lunes a domingo totalmente observadas.
    semanas=semanal[semanal.periodo.between(1,390)]
    elegibles=matriz.index[matriz.patron.isin(['Suave','Errático']) & (matriz.semanas_activas>=104)]
    filas=semanas[semanas.codigo.isin(elegibles)&(semanas.cantidad_10000>0)]
    series={c:(g.periodo.to_numpy(),g.cantidad_10000.to_numpy()/10000) for c,g in filas.groupby('codigo')}
    inicios=matriz.primera.clip(lower=1).astype(int)
    fines=matriz.ultima.clip(upper=390).astype(int)
    longitudes={}
    for c,(t,q) in series.items():
        n=int(fines[c]-inicios[c]+1)
        if n>=104:longitudes.setdefault(n,[]).append(c)
    resultados=[]
    for n,codigos in sorted(longitudes.items()):
        for j in range(0,len(codigos),256):
            grupo=codigos[j:j+256];y=np.zeros((n,len(grupo)))
            for i,c in enumerate(grupo):
                t,q=series[c];y[t-inicios[c],i]=np.log1p(q)
            tendencia,estacion,resto=descomponer(y)
            for c,ft,fs in zip(grupo,intensidad(tendencia,resto),intensidad(estacion,resto)):
                resultados.append((c,n,ft,fs))
    return pd.DataFrame(resultados,columns=['codigo','semanas_STL','fuerza_tendencia','fuerza_estacional']).set_index('codigo')
