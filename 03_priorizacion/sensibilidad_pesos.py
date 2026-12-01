from insumos import *
from scipy.stats import kendalltau
# Sensibilidad al esquema de normalización y a pesos iguales perturbados.
rng=np.random.default_rng(42)
pesos=rng.uniform(.8,1.2,(6,1000))
pesos/=pesos.sum(axis=0,keepdims=True)
z=cols[:6]
val=b[[c[2:] for c in z]].copy()
for c in ['venta','unidades','frecuencia']:val[c]=np.log1p(val[c])
lo,hi=val.quantile(.01),val.quantile(.99)
b['M2_global']=100*((val.clip(lo,hi,axis=1)-lo)/(hi-lo)).fillna(.5).mean(axis=1)
sal=[]
for dep,h in b.groupby('dep'):
    h=h.sort_values(['venta','codigo'],ascending=[False,True])
    norm=h[z].to_numpy()
    frontera=int(np.ceil(.2*len(h)))
    base=np.argsort(-h.M2_EQ.to_numpy(),kind='stable')
    base20=np.zeros(len(h),bool);base20[base[:frontera]]=True
    def clases(scores):
        rango=np.argsort(np.argsort(-scores,axis=0,kind='stable'),axis=0)
        return np.where(rango<np.ceil(len(h)/3),2,np.where(rango<np.ceil(2*len(h)/3),1,0))
    cl=clases(h.M2_EQ.to_numpy())
    cambios=np.zeros(len(h))
    for batch in np.array_split(pesos,20,axis=1):
        cambios+=(clases(norm@batch)!=cl[:,None]).sum(axis=1)
    global20=np.zeros(len(h),bool)
    global20[np.argsort(-h.M2_global.to_numpy(),kind='stable')[:frontera]]=True
    sal.extend(zip(h.index,[dep]*len(h),cambios/1000,base20,global20))
pd.DataFrame(sal,columns=['codigo','departamento','fraccion_cambios_tercil','top20_departamental','top20_global']).to_csv(out/'sensibilidad.csv.gz',index=False)
