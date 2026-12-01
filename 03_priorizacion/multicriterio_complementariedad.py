from insumos import *
from grupos import agrupar
ix=pd.read_csv(out/'indice_2024.csv',dtype={'codigo':str}).set_index('codigo')
v=ix.CI.reindex(b.index);g=v.groupby(b.dep)
lo=g.transform('quantile',.01);hi=g.transform('quantile',.99)
b['z_CI']=((v.clip(lo,hi)-lo)/(hi-lo).where(hi>lo)).fillna(.5)
z=cols[:6]+['z_CI']
b['M2_EQ']=100*b[z].mean(axis=1)
sc,per=agrupar(b,z);sc.columns=['KM7','FCM7'];sc['M2_7']=b.M2_EQ
sc.to_csv(out/'multicriterio_puntajes.csv.gz');per.to_csv(out/'grupos_7.csv',index=False)
