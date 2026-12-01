"""Validación de pronósticos de demanda intermitente. Dos orígenes íntegramente dentro de 2023."""
from pathlib import Path
import pandas as pd
import numpy as np
out=Path(__file__).resolve().parent
w=pd.read_csv('Tesis_limpieza/paneles/consulta/producto_semanal.csv.gz',sep=';',dtype={'codigo':str})
m=pd.read_csv('Tesis_limpieza/maestros/productos.csv',usecols=['codigo_interno','categoria'],dtype=str)
e=m.loc[~m.categoria.fillna('').str.strip().str.upper().isin(['','NO DEFINIDO','SIN DEFINIR','SIN FICHA']) & m.codigo_interno.ne('0'),'codigo_interno']
w=w[w.codigo.isin(e) & w.periodo.between('2019-01-07','2023-12-25')]
rows=[]
for origin in ['2023-07-03','2023-10-02']:
    fecha=pd.Timestamp(origin)
    # Catálogo activo aproximado: productos con venta positiva en las últimas 52 semanas conocidas.
    fechas=pd.date_range(fecha-pd.Timedelta(weeks=52),periods=65,freq='7D').strftime('%Y-%m-%d')
    sel=w[w.periodo.isin(fechas)]
    hist=sel.pivot(index='codigo',columns='periodo',values='cantidad_10000').reindex(columns=fechas).fillna(0)/10000
    x=hist.iloc[:,:52].to_numpy()
    y=hist.iloc[:,52:].to_numpy()
    nz=x>0
    num=nz.sum(axis=1)
    ini=nz.argmax(axis=1)
    last=51-nz[:,::-1].argmax(axis=1)
    adi=(last-ini)/np.maximum(1,num-1)
    ok=(num>=2)&(adi>1.32)
    x,y,ini,num=x[ok],y[ok],ini[ok],num[ok]
    mean=x.sum(axis=1)/num
    cv2=((x*x).sum(axis=1)-num*mean**2)/(num-1)/mean**2
    patrones=np.where(cv2<=.49,'Intermitente','Irregular')
    p=np.ones(len(x))
    z=np.zeros(len(x))
    prev=ini.copy()
    for t,v in enumerate(x.T):
        primer=(ini==t)
        z[primer]=v[primer]
        nuevo=(v>0)&(t>ini)
        z[nuevo]=.1*v[nuevo]+.9*z[nuevo]
        p[nuevo]=.1*(t-prev[nuevo])+.9*p[nuevo]
        prev[nuevo]=t
    delta=np.diff(x,axis=1)
    mask=np.arange(1,52)[None,:]>ini[:,None]
    escala1=(abs(delta)*mask).sum(axis=1)/mask.sum(axis=1)
    escala2=(delta**2*mask).sum(axis=1)/mask.sum(axis=1)
    for modelo,factor in [('Croston',1.),('SBA',.95)]:
        err=y-(factor*z/p)[:,None]
        for pat in np.unique(patrones):
            g=(patrones==pat)&(escala1>0)&(escala2>0)
            mase=abs(err[g]).mean(axis=1)/escala1[g]
            rmsse=np.sqrt((err[g]**2).mean(axis=1)/escala2[g])
            rows.append((origin,pat,modelo,int(g.sum()),float(np.median(mase)),float(np.median(rmsse))))
pd.DataFrame(rows,columns=['inicio_13_semanas','patron','modelo','productos_evaluados','MASE_mediana','RMSSE_mediana']).to_csv(out/'Pronostico_13_semanas.csv',index=False,sep=';',decimal=',')
