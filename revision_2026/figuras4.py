import numpy as np, pandas as pd, matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt, matplotlib.font_manager as fm
from matplotlib.ticker import FuncFormatter, MultipleLocator
from matplotlib.lines import Line2D
for f in fm.findSystemFonts('fuentes/'): fm.fontManager.addfont(f)  # carpeta con la fuente Inter (opcional)
TXT='#1f2328'; TX2='#6b7280'; GRID='#e5e7eb'; BLUE='#257de0'; GREEN='#00a383'; GRAY='#94a3b8'; LIGHT='#cbd5e1'
plt.rcParams.update({'font.family':'Inter','font.size':9,'axes.labelsize':9,'axes.edgecolor':LIGHT,'axes.labelcolor':TX2,'xtick.color':TX2,'ytick.color':TX2,
  'text.color':TXT,'axes.spines.top':False,'axes.spines.right':False,'axes.grid':True,'grid.color':GRID,'grid.linewidth':.7,'axes.axisbelow':True,
  'xtick.major.size':0,'ytick.major.size':0,'savefig.dpi':300,'savefig.bbox':'tight','savefig.pad_inches':.1})
miles=lambda d=0: FuncFormatter(lambda x,p: f'{x:,.{d}f}'.replace(',','X').replace('.',',').replace('X','.'))
OUT='figuras/'
import textwrap
def titulo(fig,t,sub,top=.80):
    fig.subplots_adjust(top=top)
    fig.text(.02,.985,t,fontsize=11,fontweight='semibold',color=TXT,va='top')
    fig.text(.02,.915,textwrap.fill(sub,105),fontsize=8.4,color=TX2,va='top',linespacing=1.3)

esc=['E1: retirar el 5 % de menor prioridad (M0)','E1: retirar el 5 % de menor prioridad (M4)',
     'E2: retirar el 10 % de menor prioridad (M0)','E2: retirar el 10 % de menor prioridad (M4)',
     'E3: retirar el 10 % de menor venta','E4: retirar el 10 % al azar (mediana)']
r0=[99.46,99.41,94.93,94.83,94.93,84.76]; r25=[99.59,99.56,96.20,96.12,96.20,88.57]; r50=[99.73,99.71,97.46,97.42,97.46,92.38]
tk=[868,854,9033,8792,9033,173526]; col=[BLUE,GREEN,BLUE,GREEN,BLUE,GRAY]; y=np.arange(len(esc))[::-1]
leg=[Line2D([0],[0],color=BLUE,lw=6,label='Ranking por venta (M0)'),Line2D([0],[0],color=GREEN,lw=6,label='Modelo logístico (M4)'),Line2D([0],[0],color=GRAY,lw=6,label='Retiro aleatorio')]

# ---- Figura: venta retenida ----
fig,ax=plt.subplots(figsize=(6.4,3.4))
for i in range(len(esc)):
    ax.plot([r0[i],r50[i]],[y[i],y[i]],color=col[i],lw=2.2,alpha=.4,solid_capstyle='round')
    ax.plot(r25[i],y[i],'o',ms=7.5,color=col[i],mec='white',mew=1.3,zorder=3)
    ax.text(r25[i],y[i]+.3,f'{r25[i]:.2f} %'.replace('.',','),ha='center',fontsize=8,color=TXT)
ax.set_yticks(y,esc); ax.set_xlim(83,100.8); ax.set_ylim(-.6,len(esc)-.2); ax.grid(axis='y',visible=False); ax.spines['left'].set_visible(False)
ax.xaxis.set_major_formatter(FuncFormatter(lambda x,p:f'{x:.0f} %'))
ax.set_xlabel('Venta comercial de 2025 que se conserva tras el retiro (%)'); ax.set_ylabel('Escenario de retiro de productos')
h2=[Line2D([0],[0],color=TX2,marker='o',ms=6,lw=0,label='Transferencia supuesta del 25 %'),Line2D([0],[0],color=TX2,lw=2.2,alpha=.4,label='Rango entre 0 % y 50 % de transferencia')]
ax.legend(handles=leg+h2,frameon=False,fontsize=7.8,loc='lower left',bbox_to_anchor=(0,-.5),ncol=3,columnspacing=1.2,handlelength=1.6)
titulo(fig,'Venta conservada según el escenario de retiro de productos','Retiros definidos con datos de 2024 y evaluados con las ventas reales de 2025 (Gs. 72.602 millones)')
fig.savefig(OUT+'fig_escenarios_venta.png'); plt.close(fig)

# ---- Figura: compras sin artículos ----
fig,ax=plt.subplots(figsize=(6.4,3.4))
ax.barh(y,tk,color=col,height=.58)
for i in range(len(esc)): ax.text(tk[i]*1.12,y[i],f'{tk[i]:,}'.replace(',','.')+f'  ({100*tk[i]/1069170:.2f} %)'.replace('.',',',1) if False else f'{tk[i]:,}'.replace(',','.')+'  ('+f'{100*tk[i]/1069170:.2f}'.replace('.',',')+' %)',va='center',fontsize=8)
ax.set_xscale('log'); ax.set_xlim(300,2e6); ax.set_xticks([1e3,1e4,1e5,1e6]); ax.xaxis.set_major_formatter(miles())
ax.set_yticks(y,esc); ax.grid(axis='y',visible=False); ax.spines['left'].set_visible(False)
ax.set_xlabel('Compras de 2025 que habrían quedado sin ningún artículo (escala logarítmica)'); ax.set_ylabel('Escenario de retiro de productos')
ax.legend(handles=leg,frameon=False,fontsize=7.8,loc='lower left',bbox_to_anchor=(0,-.42),ncol=3)
titulo(fig,'Compras que habrían quedado vacías según el escenario de retiro','Compras de 2025 que contenían solo productos retirados; entre paréntesis, porcentaje de las 1.069.170 compras del año')
fig.savefig(OUT+'fig_escenarios_compras.png'); plt.close(fig)

# ---- Producto: venta mensual ----
T='trabajo/tablero/'
h=pd.read_csv(T+'historia.csv.gz',dtype={'codigo':str}); h=h[(h.codigo=='50953')&(h.periodo.between('2024-01','2024-12'))].sort_values('periodo')
meses=['Ene','Feb','Mar','Abr','May','Jun','Jul','Ago','Sep','Oct','Nov','Dic']
fig,ax=plt.subplots(figsize=(6.4,3.0))
v=h.importe_cent.values/1e8
ax.bar(range(12),v,color=BLUE,width=.66)
for i,x in enumerate(v): ax.text(i,x+.3,f'{x:.1f}'.replace('.',','),ha='center',fontsize=7.8)
ax.set_xticks(range(12),meses); ax.set_ylim(0,20); ax.yaxis.set_major_locator(MultipleLocator(5)); ax.grid(axis='x',visible=False)
ax.set_xlabel('Mes de 2024'); ax.set_ylabel('Venta del producto (millones de Gs.)')
titulo(fig,'Venta mensual de la leche entera Lactolanda de 1 litro en 2024','Un solo producto: Gs. 173,6 millones en el año, 23.748 unidades a un precio medio de Gs. 7.312')
fig.savefig(OUT+'fig_producto_mensual.png'); plt.close(fig)

# ---- Producto: demanda semanal y pronóstico ----
fc=pd.read_csv(T+'pronosticos_por_producto.csv.gz',dtype={'codigo':str}).set_index('codigo').loc['50953']
obs=fc.filter(regex='^obs_').astype(float).iloc[:-1]; pr=fc.filter(regex='^2026').astype(float)
xo=pd.to_datetime([c[4:] for c in obs.index]); xp=pd.to_datetime(pr.index)
fig,ax=plt.subplots(figsize=(6.4,3.0))
ax.axvspan(xp[0]-pd.Timedelta(days=3.5),xp[-1]+pd.Timedelta(days=3.5),color='#ecfdf5',lw=0)
ax.plot(xo,obs.values,color=GRAY,lw=1.8,marker='o',ms=2.8,label='Unidades vendidas (observado, julio–diciembre 2025)')
ax.plot(xp,pr.values,color=GREEN,lw=2.2,marker='o',ms=3.5,label='Unidades pronosticadas (enero–marzo 2026)')
ax.text(xp[6],60,'Período pronosticado',ha='center',fontsize=8,color='#0f6b4a')
ax.set_ylim(0,800); ax.yaxis.set_major_locator(MultipleLocator(200)); ax.yaxis.set_major_formatter(miles())
ax.xaxis.set_major_locator(mpl.dates.MonthLocator()); ax.xaxis.set_major_formatter(FuncFormatter(lambda x,p: ['Ene','Feb','Mar','Abr','May','Jun','Jul','Ago','Sep','Oct','Nov','Dic'][mpl.dates.num2date(x).month-1]+('\n'+str(mpl.dates.num2date(x).year) if mpl.dates.num2date(x).month in (1,7) else '')))
ax.set_xlabel('Semana (las marcas indican el inicio de cada mes)'); ax.set_ylabel('Unidades vendidas por semana')
ax.legend(frameon=False,fontsize=7.8,loc='lower left',bbox_to_anchor=(0,-.56),ncol=1)
titulo(fig,'Demanda semanal de la leche entera Lactolanda de 1 litro y pronóstico','Unidades vendidas en las últimas 25 semanas de 2025 y pronóstico de 13 semanas desde el 5 de enero de 2026, calculado con suavizamiento exponencial aditivo',top=.75)
fig.savefig(OUT+'fig_producto_semanal.png'); plt.close(fig)
print('ok', obs.index[-1], round(obs.values.mean()))
