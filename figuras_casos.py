import numpy as np, pandas as pd, matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt, matplotlib.font_manager as fm, textwrap
from matplotlib.ticker import FuncFormatter
for f in fm.findSystemFonts('fuentes/'): fm.fontManager.addfont(f)
TXT='#1f2328'; TX2='#6b7280'; GRID='#e5e7eb'; BLUE='#257de0'; GREEN='#00a383'; GRAY='#94a3b8'; LIGHT='#cbd5e1'; ORANGE='#e8833a'
plt.rcParams.update({'font.family':'Inter','font.size':9,'axes.labelsize':9,'axes.edgecolor':LIGHT,'axes.labelcolor':TX2,'xtick.color':TX2,'ytick.color':TX2,
  'text.color':TXT,'axes.spines.top':False,'axes.spines.right':False,'axes.grid':True,'grid.color':GRID,'grid.linewidth':.7,'axes.axisbelow':True,
  'xtick.major.size':0,'ytick.major.size':0,'savefig.dpi':300,'savefig.bbox':'tight','savefig.pad_inches':.1})
miles=lambda d=0: FuncFormatter(lambda x,p: f'{x:,.{d}f}'.replace(',','X').replace('.',',').replace('X','.'))
OUT='figuras/'; W='trabajo/'
def titulo(fig,t,sub,top=.80):
    fig.subplots_adjust(top=top)
    fig.text(.02,.985,t,fontsize=11,fontweight='semibold',color=TXT,va='top')
    fig.text(.02,.915,textwrap.fill(sub,105),fontsize=8.4,color=TX2,va='top',linespacing=1.3)
ORIG=pd.Timestamp('2018-12-31')
sem=pd.concat([pd.read_csv(W+f'panel/sem_{y}.csv') for y in range(2019,2027)]).groupby(['codigo','semana'],as_index=False).sum()
sem['lunes']=ORIG+pd.to_timedelta(sem.semana*7,unit='D')
mes=pd.concat([pd.read_csv(W+f'codmes_{y}.csv') for y in range(2019,2027)])

# 1. Pancito de Viena frente a leche: compras semanales 2024
fig,ax=plt.subplots(figsize=(6.4,3.1))
for cod,col,lab in [(50953,BLUE,'Leche entera 1 L (Gs. 173,6 millones en 2024)'),(60094,ORANGE,'Pancito de Viena por unidad (Gs. 13,0 millones en 2024)')]:
    s=sem[(sem.codigo==cod)&(sem.lunes.dt.year==2024)&((sem.lunes+pd.Timedelta(days=6)).dt.year==2024)].sort_values('lunes')
    ax.plot(s.lunes,s.tickets,color=col,lw=1.8,label=lab)
ax.set_ylim(0,None); ax.yaxis.set_major_formatter(miles())
ax.xaxis.set_major_formatter(mpl.dates.DateFormatter('%b')); ax.set_xlabel('Semana de 2024 (lunes a domingo)'); ax.set_ylabel('Compras que incluyeron el producto')
ax.legend(frameon=False,fontsize=8,loc='lower left',bbox_to_anchor=(0,-.42),ncol=1)
titulo(fig,'Dos productos en casi la misma cantidad de compras, con facturación muy distinta','Compras semanales de 2024 que incluyeron cada producto (13.430 y 13.452 compras en el año)')
fig.savefig(OUT+'fig_caso_pancito.png'); plt.close(fig)

# 2. Sidra: venta mensual 2019-2025
m=mes[(mes.codigo==85788)].copy(); m=m[m.mes<'2026-01']
idx=pd.period_range('2019-01','2025-12',freq='M').astype(str)
v=m.set_index('mes').venta_cent.reindex(idx,fill_value=0)/1e8
fig,ax=plt.subplots(figsize=(6.4,3.0))
cols=[ORANGE if x.endswith('-12') else BLUE for x in idx]
ax.bar(range(len(idx)),v.values,color=cols,width=.8)
ax.set_xticks([i for i,x in enumerate(idx) if x.endswith('-07')],[x[:4] for x in idx if x.endswith('-07')])
ax.set_xlabel('Año'); ax.set_ylabel('Venta mensual (millones de Gs.)'); ax.grid(axis='x',visible=False)
from matplotlib.patches import Patch
ax.legend(handles=[Patch(color=ORANGE,label='Diciembre'),Patch(color=BLUE,label='Resto de los meses')],frameon=False,fontsize=8,loc='upper left')
titulo(fig,'Sidra de una botella: la venta se concentra en diciembre','Venta mensual de 2019 a 2025; diciembre reunió el 81,4 % de la venta del producto en esos siete años')
fig.savefig(OUT+'fig_caso_sidra.png'); plt.close(fig)

# 3. Cocina infrarroja: unidades semanales 2022-2025
s=sem[(sem.codigo==106757)].set_index('semana')
r=np.arange(int((pd.Timestamp('2021-01-04')-ORIG).days/7),int((pd.Timestamp('2025-12-29')-ORIG).days/7)+1)
q=s.cantidad_10000.reindex(r,fill_value=0)/1e4; fechas=ORIG+pd.to_timedelta(r*7,unit='D')
fig,ax=plt.subplots(figsize=(6.4,3.0))
ax.bar(fechas,q.values,width=6,color=BLUE)
ax.set_xlabel('Semana'); ax.set_ylabel('Unidades vendidas por semana'); ax.grid(axis='x',visible=False)
ax.yaxis.set_major_locator(mpl.ticker.MaxNLocator(integer=True))
z=(q==0).mean()*100
titulo(fig,'Aceite de oliva de 500 ml: ventas de pocas unidades con semanas sin venta intercaladas','Unidades vendidas por semana de 2021 a 2025; el '+f'{z:.0f}'+' % de las semanas no registró ninguna venta')
ax.xaxis.set_major_formatter(mpl.dates.DateFormatter('%Y')); ax.xaxis.set_major_locator(mpl.dates.YearLocator(month=7)); ax.set_xlabel('Año')
fig.savefig(OUT+'fig_caso_aceite.png'); plt.close(fig)
print('aceite semanas cero',z, 'semanas',len(q))

# 4. Cebolla -> tomate: confianza por período
per=['2023','2024','Ene–jun 2026']; conf=[71.24,66.58,70.94]; jun=[25553,23483,10624]; lift=[13.60,17.36,18.51]
fig,ax=plt.subplots(figsize=(6.4,2.9))
ax.bar(range(3),conf,color=GREEN,width=.55)
for i in range(3): ax.text(i,conf[i]+1.5,f'{conf[i]:.2f} %'.replace('.',','),ha='center',fontsize=8.5,fontweight='semibold')
for i in range(3): ax.text(i,conf[i]/2,f'{jun[i]:,}'.replace(',','.')+'\ncompras juntas\n\nelevación\n'+f'{lift[i]:.2f}'.replace('.',','),ha='center',va='center',fontsize=7.8,color='white')
ax.set_xticks(range(3),per); ax.set_ylim(0,85); ax.set_xlabel('Período'); ax.set_ylabel('Compras con cebolla que\nincluyeron tomate (%)'); ax.grid(axis='x',visible=False)
titulo(fig,'Cebolla blanca y tomate perita: una relación estable entre años','Confianza de la regla cebolla blanca → tomate perita en cada período')
fig.savefig(OUT+'fig_caso_cebolla_tomate.png'); plt.close(fig)

# 5. Cono dulce de leche: venta anual
m=mes[mes.codigo==128129].copy(); m['anio']=m.mes.str[:4]
a=m.groupby('anio').venta_cent.sum().reindex([str(y) for y in range(2019,2027)],fill_value=0)/1e8
print('yogur anual',a.round(3).to_dict())
fig,ax=plt.subplots(figsize=(6.4,2.9))
lab=[str(y) for y in range(2019,2026)]+['2026\n(ene–jun)']
ax.bar(range(len(a)),a.values,color=[BLUE]*7+[GRAY],width=.6)
for i,x in enumerate(a.values): ax.text(i,x+.02,f'{x:.2f}'.replace('.',','),ha='center',fontsize=8)
ax.set_xticks(range(len(a)),lab); ax.set_xlabel('Año'); ax.set_ylabel('Venta anual (millones de Gs.)'); ax.grid(axis='x',visible=False)
titulo(fig,'Yogur blanco de 350 g: la venta cae desde 2024','Venta anual; con los datos de 2024 quedó en el percentil 27 de Lácteos')
fig.savefig(OUT+'fig_caso_yogur.png'); plt.close(fig)
# datos auxiliares
print('sidra dic share',(v[[x for x in idx if x.endswith('-12')]].sum()/v.sum()))
for c in [60094,50953]:
    t=sem[(sem.codigo==c)&(sem.lunes.dt.year==2024)]
