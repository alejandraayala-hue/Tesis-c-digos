import numpy as np, pandas as pd
from scipy.optimize import minimize
O=pd.Timestamp('2018-12-31')
def serie(code):
    s=pd.concat([pd.read_csv(f'trabajo/panel/sem_{y}.csv') for y in ['2022','2023','2024','2025','2026']])
    s=s[s.codigo==code].groupby('semana').cantidad_10000.sum()/1e4
    idx=range(s.index.min(),s.index.max()+1); s=s.reindex(idx,fill_value=0.)
    s.index=[O+pd.Timedelta(weeks=int(i)) for i in s.index]; return s
def hw(y,a,b,g,phi,trend,seas,m=52,h=13):
    n=len(y)
    if seas:
        l=y[:m].mean(); t=(y[m:2*m].mean()-y[:m].mean())/m if trend else 0.; s=list(y[:m]-l)
    else:
        l=y[:4].mean(); t=(y[4:8].mean()-y[:4].mean())/4 if trend else 0.; s=[0.]*m
    fit=np.zeros(n); start=m if seas else 0
    for i in range(n):
        si=s[i%m] if seas else 0.
        f=l+phi*t+si; fit[i]=f; e=y[i]-f
        ln=l+phi*t+a*e
        if trend: t=phi*t+b*(ln-l-phi*t)
        if seas: s[i%m]=si+g*e
        l=ln
    fc=[]; tt=0
    for k in range(1,h+1):
        tt+= phi**k if trend else 0
        fc.append(l+(tt*t if trend else 0)+(s[(n+k-1)%m] if seas else 0))
    return fit,np.array(fc),start
def ajustar(y,trend,damped,seas):
    def sse(p):
        a,b,g,phi=p[0],p[1] if trend else 0,p[2] if seas else 0,(p[3] if damped else 1)
        fit,_,st=hw(y,a,b,g,phi,trend,seas); r=y[52:]-fit[52:]; return (r**2).sum()
    x0=[.2,.05,.1,.95]; bnd=[(.001,.999),(.0001,.5),(.0001,.5),(.8,.98)]
    res=minimize(sse,x0,bounds=bnd,method='L-BFGS-B')
    p=res.x; k=1+trend+seas+damped+1+(1 if trend else 0)+(52 if seas else 0)
    fit,fc,st=hw(y,p[0],p[1] if trend else 0,p[2] if seas else 0,p[3] if damped else 1,trend,seas)
    n=len(y)-52; aic=n*np.log(res.fun/n)+2*k
    return aic,fc,p,np.sqrt(res.fun/n)
if __name__=='__main__':
    s=serie(50953)
    corte=pd.Timestamp('2026-01-05')
    hist=s[s.index<corte].iloc[-156:]; real=s[(s.index>=corte)][:13]
    y=hist.values
    specs={'Nivel (A,N,N)':(0,0,0),'Nivel y tendencia (A,A,N)':(1,0,0),'Tendencia amortiguada (A,Ad,N)':(1,1,0),
           'Nivel y estacionalidad (A,N,A)':(0,0,1),'Tendencia y estacionalidad (A,A,A)':(1,0,1)}
    out={}
    for nm,(t,d,se) in specs.items():
        aic,fc,p,rmse=ajustar(y,t,d,se); out[nm]=(aic,fc,p,rmse); print(f'{nm:38s} AIC {aic:8.1f}  primeras {np.round(fc[:4])}')
    best=min(out,key=lambda k:out[k][0]); print('elegido',best)
    snaive=y[-52:][:13] if False else s[(s.index>=corte-pd.Timedelta(weeks=52))][:13].values
    fc=out[best][1]
    e=real.values-fc; scale=np.mean(np.abs(np.diff(y)))
    print('real',np.round(real.values)); print('pron',np.round(fc))
    print('MAE',round(np.abs(e).mean(),1),'MAPE',round(100*np.mean(np.abs(e)/real.values),1),'sesgo total %',round(100*(fc.sum()/real.values.sum()-1),1),'MASE(lag1)',round(np.abs(e).mean()/scale,3))
    es=real.values-snaive; print('ingenuo estacional MAE',round(np.abs(es).mean(),1),'MAPE',round(100*np.mean(np.abs(es)/real.values),1))
    pd.to_pickle(dict(s=s,hist=hist,real=real,fc=fc,best=best,out={k:(v[0],v[1],v[3]) for k,v in out.items()},snaive=snaive,resid_rmse=out[best][3]),'trabajo/oe/pron_leche.pkl')
