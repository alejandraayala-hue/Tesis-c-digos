"""Evaluación temporal con 13 semanas de horizonte. Las noches de cierre sin movimiento se agregan como ventas observadas cero."""
from pathlib import Path
import pandas as pd
import numpy as np
from lightgbm import LGBMRegressor

out=Path(__file__).resolve().parent
root=Path('Tesis_limpieza')
w=pd.read_csv(root/'paneles/consulta/producto_semanal.csv.gz',sep=';',dtype={'codigo':str})
m=pd.read_csv(root/'maestros/productos.csv',usecols=['codigo_interno','categoria','sub_categoria','unidad_medida'],dtype=str,keep_default_na=False).rename(columns={'codigo_interno':'codigo'})
m=m[(m.codigo!='0')&~m.categoria.str.strip().str.upper().isin(['','NO DEFINIDO','SIN DEFINIR','SIN FICHA'])]
w=w.merge(m,on='codigo',validate='many_to_one')
rows=[]
def lag(x,t,week):
    return np.column_stack([x[:,t-i] for i in (1,2,4,13,52)]+[x[:,t-k:t].mean(1) for k in (4,13)]+[np.full(len(x),np.sin(2*np.pi*week/52)),np.full(len(x),np.cos(2*np.pi*week/52))])
def run(data,start,level):
    fecha=pd.Timestamp(start); dates=pd.date_range(fecha-pd.Timedelta(weeks=156),periods=169,freq='7D')
    xx=data.reindex(columns=dates.strftime('%Y-%m-%d'),fill_value=0).fillna(0).to_numpy(dtype='float32')/10000
    # El universo y el patrón se definen exclusivamente con datos anteriores al origen.
    x=xx[(xx[:,104:156]>0).sum(1)>=2]
    n=len(x); train=x[:,:156]; nz=train>0
    first=nz.argmax(1); ini=(train[:,-52:]>0).argmax(1); last=51-(train[:,-52:][:,::-1]>0).argmax(1)
    q=train[:,-52:]; num=(q>0).sum(1); mean=q.sum(1)/num
    cv2=((q*q).sum(1)-num*mean**2)/(num-1)/mean**2
    adi=(last-ini)/(num-1)
    inter=adi>1.32
    pat=np.select([inter&(cv2>.49),inter,cv2>.49],['Irregular','Intermitente','Errático'],default='Suave')
    grupo=pat
    rng=np.random.default_rng(42); frames=[];targets=[]
    for t in range(52,156):
        valid=np.flatnonzero(first<t)
        if not len(valid):continue
        idx=rng.choice(valid,min(len(valid),1800),replace=False)
        frames.append(lag(train,t,int(dates[t].isocalendar().week))[idx]);targets.append(train[idx,t])
    lgb=LGBMRegressor(n_estimators=200,num_leaves=31,learning_rate=.05,random_state=42,n_jobs=2,verbosity=-1)
    lgb.fit(np.concatenate(frames),np.concatenate(targets))
    futuro=x.copy();futuro[:,156:]=0
    for t in range(156,169):
        futuro[:,t]=np.maximum(lgb.predict(lag(futuro,t,int(dates[t].isocalendar().week))),0)
    # Selección por AIC entre niveles y tendencias aditivos en una malla prefijada.
    best=np.full(n,np.inf); pred=np.empty((n,13)); longitud=155-first
    for alpha in (.05,.2,.5,.8):
        for beta in (0,.05,.2):
            lev=np.zeros(n);slope=np.zeros(n);sse=np.zeros(n)
            for t,obs in enumerate(train.T):
                valid=t>first
                error=obs-(lev+slope)
                sse+=np.where(valid,error**2,0)
                lev=np.where(valid,lev+slope+alpha*error,np.where(t==first,obs,lev))
                slope+=np.where(valid,beta*error,0)
            aic=longitud*np.log(np.maximum(1e-12,sse/longitud))+2*(2+2*(beta>0))
            win=aic<best
            pred[win]=np.maximum(0,lev[win,None]+slope[win,None]*np.arange(1,14))
            best=np.minimum(aic,best)
    v=np.zeros(n);p=np.ones(n);prev=first.copy()
    for t,obs in enumerate(train.T):
        v=np.where(t==first,obs,v)
        update=(obs>0)&(t>first)
        v=np.where(update,.9*v+.1*obs,v);p=np.where(update,.9*p+.1*(t-prev),p);prev=np.where(update,t,prev)
    forecast={'Ingenuo estacional':train[:,104:117],'ETS aditivo (malla)':pred,'LightGBM global':futuro[:,156:],'Croston':(v/p)[:,None],'SBA':(.95*v/p)[:,None]}
    if level=='Producto' and start=='2026-01-05':
        codigos=data.index[((xx[:,104:156]>0).sum(1)>=2)]
        rank=pd.read_csv('paso_3/ranking_M0.csv.gz',sep=';',decimal=',',dtype={'codigo':str})
        rank=rank[rank.anio.eq(2025)].set_index('codigo')
        cupo=np.ceil(rank.groupby('categoria').posicion_M0.transform('max')*.2)
        prioridad=rank.loc[rank.posicion_M0<=cupo]
        resultado=[]
        elegidos={'Suave':'ETS aditivo (malla)','Errático':'ETS aditivo (malla)','Intermitente':'SBA','Irregular':'LightGBM global'}
        for patron,metodo in elegidos.items():
            idx=np.flatnonzero((pat==patron)&codigos.isin(prioridad.index))
            if not len(idx):continue
            mtx=forecast[metodo][idx]
            if mtx.shape[1]==1:mtx=np.repeat(mtx,13,axis=1)
            v=pd.DataFrame(mtx,index=codigos[idx],columns=dates[-13:].strftime('%Y-%m-%d'))
            v.insert(0,'modelo',metodo);v.insert(0,'patron',patron)
            resultado.append(v)
        tabla=pd.concat(resultado)
        prioridad[['categoria','unidad_medida','nombre','posicion_M0']].join(tabla).to_csv(out/'pronosticos_por_producto.csv.gz')
        return
    for patron in np.unique(pat):
        episodico=patron in ('Intermitente','Irregular')
        mlag=1 if episodico else 52
        dx=train[:,mlag:].astype('float64')-train[:,:-mlag]
        mask=np.arange(train.shape[1]-mlag)[None,:]>=first[:,None]
        denom=np.maximum(1,mask.sum(1));scale=(np.abs(dx)*mask).sum(1)/denom;scale2=(dx**2*mask).sum(1)/denom
        ok=(pat==patron)&(scale>0)&(scale2>0)
        if not ok.any():continue
        for nombre,f in forecast.items():
            if (episodico and nombre.startswith(('ETS','Ingenuo'))) or (not episodico and nombre in ('Croston','SBA')):continue
            e=f[ok]-x[ok,156:]
            rows.append([start,level,patron,nombre,int(ok.sum()),int((pat==patron).sum()-ok.sum()),np.median(np.abs(e).mean(1)/scale[ok]),np.median(np.sqrt((e**2).mean(1)/scale2[ok]))])
for nivel,keys in [('Producto',['codigo']),('Familia y unidad',['categoria','sub_categoria','unidad_medida']),('Departamento y unidad',['categoria','unidad_medida'])]:
    tab=w[w.periodo.between('2020-07-06','2023-12-25')].groupby(keys+['periodo']).cantidad_10000.sum().unstack(fill_value=0)
    for inicio in ['2023-07-03','2023-10-02']:run(tab,inicio,nivel)
pd.DataFrame(rows,columns=['origen','nivel','patron','modelo','series','escala_indefinida','MASE_mediana','RMSSE_mediana']).to_csv(out/'demanda.csv',index=False)

tab=w[w.periodo.between('2023-01-01','2026-03-30')].groupby(['codigo','periodo']).cantidad_10000.sum().unstack(fill_value=0)
run(tab,'2026-01-05','Producto')
