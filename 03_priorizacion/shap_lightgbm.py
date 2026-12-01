"""Contribuciones de LightGBM y desplazamientos retrospectivos del cupo por venta."""
from insumos import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
sh=pd.read_csv(out/'shap_local.csv.gz',dtype={'codigo':str}).set_index('codigo').reindex(b.index)
score=pd.read_csv(out/'puntaje_lgb.csv.gz',dtype={'codigo':str}).set_index('codigo').LGB12
b['LightGBM']=score
def ranking(col):
    h=b.sort_values([col,'venta','codigo'],ascending=[False,False,True]);return h.groupby('dep').cumcount()+1
b['r_venta']=ranking('venta');b['r_lightgbm']=ranking('LightGBM')
n=b.groupby('dep').venta.transform('size');k=np.ceil(n*.2)
b['desplazamiento']=(b.r_venta-b.r_lightgbm)/n
cambios=b[(b.r_venta<=k)!=(b.r_lightgbm<=k)].copy()
cambios['principal_contribucion']=sh.abs().idxmax(axis=1)
cambios['aporte_margen']=[sh.loc[i,col] for i,col in cambios.principal_contribucion.items()]
cambios[['nombre','dep','r_venta','r_lightgbm','desplazamiento','venta_futura','tickets_futuros','principal_contribucion','aporte_margen']].sort_values('desplazamiento',ascending=False).to_csv(out/'cambios_de_cupo.csv.gz')
top=sh.abs().mean().nlargest(2).index
fig,axes=plt.subplots(1,2,figsize=(8,3.4),layout='constrained')
rng=np.random.default_rng(42);idx=rng.choice(len(B),min(6000,len(B)),replace=False)
labels={'antiguedad':'Antigüedad (meses)','meses_mov':'Meses con movimiento','z_venta':'Venta normalizada','z_unidades':'Cantidad normalizada','z_frecuencia':'Frecuencia normalizada','z_crecimiento':'Crecimiento normalizado','z_tendencia':'Tendencia normalizada','z_estabilidad':'Estabilidad normalizada','precio':'Precio medio (Gs.)','cambio_precio':'Cambio relativo de precio','dep_freq':'Frecuencia de departamento','familia_freq':'Frecuencia de familia'}
for col,ax in zip(top,axes):
    v=B[col].iloc[idx];val=sh[col].iloc[idx]
    ax.scatter(v,val,s=4,alpha=.18,color='#126e70',edgecolors='none',rasterized=True)
    ax.set_xlabel(labels[col]);ax.axhline(0,color='#313131',lw=.7)
    ax.set_ylabel('Aporte al margen de prioridad alta')
    ax.spines[['top','right']].set_visible(False)
fig.savefig(out/'dependencia_shap.pdf')
