import numpy as np, pandas as pd
W='trabajo/'; g=pd.read_pickle(W+'oe/caract.pkl')
def abc(v,a,b):
    o=v.sort_values(ascending=False); pos=100*o.cumsum()/o.sum()
    return pd.Series(np.select([pos<=a,pos<=b],['A','B'],'C'),index=o.index)
def xyz(cv,a,b): return pd.Series(np.select([cv<=a,cv<=b],['X','Y'],'Z'),index=cv.index)
rows=[]
for nombre,alt in [('ABC 75/95',lambda d:abc(d.V,75,95)),('ABC 70/90',lambda d:abc(d.V,70,90))]:
    base=g.ABC_dep; a=pd.concat([alt(x) for _,x in g.groupby('dep')]).reindex(g.index)
    bt=g.ABC; at=alt(g).reindex(g.index)
    rows.append((nombre,100*(bt!=at).mean(),100*(base!=a).mean(), (at=='A').sum()))
v=g.CV.dropna()
for nombre,(a,b) in [('XYZ 0,4/0,9',(.4,.9)),('XYZ 0,6/1,1',(.6,1.1))]:
    alt=xyz(v,a,b); rows.append((nombre,100*(alt!=g.XYZ[v.index]).mean(),np.nan,np.nan))
sens=pd.DataFrame(rows,columns=['alternativa','cambian_tienda_pct','cambian_depto_pct','A_tienda']); print(sens.round(2))
sens.to_csv(W+'oe/sensibilidad.csv',index=False)
# Spearman tienda
cols={'V':'Venta','Q':'Unidades','F':'Frecuencia','frac_sem':'Semanas con venta','tendencia':'Tendencia','CV':'CV'}
c=g[list(cols)].rename(columns=cols).corr(method='spearman'); print(c.round(2)); c.to_csv(W+'oe/spearman.csv')
# Pareto por departamento
par=[]
for d,x in g[g.V>0].groupby('dep'):
    o=x.V.sort_values(ascending=False); k=int(np.searchsorted(o.cumsum().values,.8*o.sum())+1)
    par.append((d,len(o),k,100*k/len(o),o.sum()/1e6))
par=pd.DataFrame(par,columns=['dep','codigos','para80','pct','venta_mill']).sort_values('venta_mill',ascending=False)
print(par.round(2).to_string(index=False)); par.to_csv(W+'oe/pareto.csv',index=False)
# ABC-XYZ tienda
t=pd.crosstab(g.ABC,g.XYZ); tv=g.pivot_table(index='ABC',columns='XYZ',values='V',aggfunc='sum')/g.V.sum()*100
print(t); print(tv.round(2))
