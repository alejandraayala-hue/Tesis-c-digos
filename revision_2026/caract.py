import numpy as np, pandas as pd
W='trabajo/'
s=pd.concat([pd.read_csv(W+f'panel/sem_{y}.csv') for y in range(2019,2027)])
s=s.groupby(['codigo','semana'],as_index=False).sum()
dep=pd.Series(pd.read_pickle(W+'depmap.pkl'))
s['q']=s.cantidad_10000/10000; s['q2']=s.q**2; s['lq']=np.log1p(s.q.clip(lower=0)); s['tlq']=s.semana*s.lq
g=s.groupby('codigo').agg(V=('importe_cent','sum'),F=('tickets','sum'),primera=('semana','min'),ultima=('semana','max'),k=('semana','count'),Q=('q','sum'),q2=('q2','sum'),lq=('lq','sum'),tlq=('tlq','sum'))
g['V']/=100
n=g.ultima-g.primera+1; k=g.k; g['n']=n
g['CV']=np.sqrt(((g.q2-g.Q**2/n)/(n-1)).where(n>1).clip(lower=0))/(g.Q/n)
g['ADI']=(n-1)/(k-1).where(k>1)
g['CV2p']=((g.q2-g.Q**2/k)/(k-1)).where(k>1).clip(lower=0)/(g.Q/k)**2
g['tendencia']=((g.tlq-(g.primera+g.ultima)/2*g.lq)/(n*(n*n-1)/12)).where(n>1)
g['frac_sem']=k/n
def xyz(cv,a=.5,b=1): return np.select([cv<=a,cv<=b],['X','Y'],'Z')
g['XYZ']=xyz(g.CV)
cv2=g.CV2p
g['patron']=np.select([g.ADI.isna(),(g.ADI<=1.32)&(cv2<=.49),g.ADI<=1.32,cv2<=.49],['Sin clase','Suave','Errático','Intermitente'],default='Irregular')
def abc(v,a=80,b=95):
    o=v.sort_values(ascending=False); pos=100*o.cumsum()/o.sum()
    # el código que supera el umbral queda en la clase siguiente
    return pd.Series(np.select([pos<=a,pos<=b],['A','B'],'C'),index=o.index)
g['ABC']=abc(g.V)
g['dep']=dep.reindex(g.index).fillna('Sin ficha')
g['ABC_dep']=pd.concat([abc(x.V) for _,x in g.groupby('dep')])
g.to_pickle(W+'oe/caract.pkl')
print('codigos',len(g))
print(pd.crosstab(g.patron,g.ABC).assign(total=lambda d:d.sum(1)))
print('venta % por patron',(100*g.groupby('patron').V.sum()/g.V.sum()).round(2).to_dict())
print('XYZ entre A',g[g.ABC=='A'].XYZ.value_counts().to_dict())
