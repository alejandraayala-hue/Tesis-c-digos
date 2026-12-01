import numpy as np, pandas as pd, datetime as dt
from scipy.stats import norm
W='trabajo/'
d=pd.concat([pd.read_csv(W+f'panel/diario_{y}.csv') for y in range(2019,2027)])
dias=pd.date_range('2019-01-01','2026-06-30')
diario=d.pivot_table(index='fecha',columns='departamento',values='importe_cent',aggfunc='sum').reindex(dias.strftime('%Y-%m-%d')).fillna(0)/100
diario.index=dias; diario['Tienda']=diario.sum(axis=1)
def pascua(y):
    a=y%19;b=y//100;c=y%100;d_=b//4;e=b%4;f=(b+8)//25;g=(b-f+1)//3;h=(19*a+b-d_-g+15)%30;i=c//4;k=c%4;l=(32+2*e+2*i-h-k)%7;m=(a+11*h+22*l)//451
    mo=(h+l-7*m+114)//31; da=(h+l-7*m+114)%31+1; return dt.date(y,mo,da)
fer=[]
for y in range(2019,2027):
    p=pascua(y); fer+= [p-dt.timedelta(3),p-dt.timedelta(2)]
    fer+=[dt.date(y,m_,d_) for m_,d_ in [(1,1),(3,1),(5,1),(5,14),(5,15),(6,12),(8,15),(9,29),(12,8),(12,25)]]
f=pd.to_datetime(pd.Series(fer))
X=pd.DataFrame(index=dias); X['constante']=1.
for et,se in [('dia',dias.dayofweek),('mes',dias.month),('año',dias.year)]:
    for v in sorted(set(se))[1:]: X[f'{et}_{v}']=(se==v).astype(float)
X['feriado']=dias.isin(f).astype(float); dic=dias.month==12
X['24_diciembre']=(dic&(dias.day==24)).astype(float); X['31_diciembre']=(dic&(dias.day==31)).astype(float)
X['vispera']=(dias.isin(f-pd.Timedelta(days=1))&~dias.isin(f)&~(dic&np.isin(dias.day,[24,31]))).astype(float)
def estimar(venta):
    pres=venta.gt(0).to_numpy(); y=np.log(venta.to_numpy()[pres]); sub=X.loc[pres]
    med=sub.nunique(); cols=['constante',*med[(med>1)&(med.index!='constante')].index]
    D=sub[cols].to_numpy(); k=np.linalg.matrix_rank(D)
    if len(y)<=k+1: return {}
    pinv=np.linalg.pinv(D); beta=pinv@y
    score=np.zeros((len(X),len(cols))); score[pres]=D*(y-D@beta)[:,None]; meat=score.T@score
    for h in range(1,8):
        cv=score[h:].T@score[:-h]; meat+=(1-h/8)*(cv+cv.T)
    inv=pinv@pinv.T; var=inv@meat@inv*len(y)/(len(y)-k); se=np.sqrt(np.maximum(np.diag(var),0))
    out={}
    for i,nm in enumerate(cols):
        if nm in ('feriado','24_diciembre','31_diciembre','vispera'):
            z=norm.ppf(.975)*se[i]; out[nm]=tuple(np.expm1([beta[i],beta[i]-z,beta[i]+z])*100)
    return out
res={c:estimar(diario[c]) for c in ['Tienda','INDUMENTARIA','CARNICERIA','ALIMENTOS','BEBIDAS','JUGUETERIA','HOGAR','PANES Y CIA','CUIDADO PERSONAL','LACTEOS','COMBUSTIBLE']}
rows=[(c,k,*v) for c,o in res.items() for k,v in o.items()]
r=pd.DataFrame(rows,columns=['departamento','contraste','dif','lo','hi']); r.to_csv(W+'oe/calendario.csv',index=False)
print(r.pivot(index='departamento',columns='contraste',values='dif').round(1))
print(r[r.departamento=='Tienda'].round(1))
