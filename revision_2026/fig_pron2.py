import numpy as np, pandas as pd, matplotlib as mpl, textwrap
mpl.use('Agg')
import matplotlib.pyplot as plt, matplotlib.font_manager as fm
from matplotlib.ticker import FuncFormatter, MultipleLocator
for f in fm.findSystemFonts('fuentes/'): fm.fontManager.addfont(f)  # carpeta con la fuente Inter (opcional)
TXT='#1f2328'; TX2='#6b7280'; GRID='#e5e7eb'; LIGHT='#cbd5e1'
plt.rcParams.update({'font.family':'Inter','font.size':9,'axes.labelsize':9,'axes.edgecolor':LIGHT,'axes.labelcolor':TX2,'xtick.color':TX2,'ytick.color':TX2,
  'text.color':TXT,'axes.spines.top':False,'axes.spines.right':False,'axes.grid':True,'grid.color':GRID,'grid.linewidth':.7,'axes.axisbelow':True,
  'xtick.major.size':0,'ytick.major.size':0,'savefig.dpi':300,'savefig.bbox':'tight','savefig.pad_inches':.1})
d=pd.read_pickle('trabajo/oe/pron2.pkl'); r=d['r']; real=d['real']; res=d['res']; serie=d['serie']; w=d['w2026']
O=pd.Timestamp('2018-12-31'); base=pd.concat([pd.read_csv(f'trabajo/panel/sem_{y}.csv',usecols=['semana']) for y in ['2021']]).semana.min()
fechas=[O+pd.Timedelta(weeks=int(base)+i) for i in range(len(serie))]
xp=fechas[w:w+13]; i0=fechas.index(pd.Timestamp('2025-07-07'))
N=lambda v,dd=0: f'{v:,.{dd}f}'.replace(',','X').replace('.',',').replace('X','.')
fig,ax=plt.subplots(figsize=(6.6,3.4))
ax.axvspan(xp[0]-pd.Timedelta(days=3.5),xp[-1]+pd.Timedelta(days=3.5),color='#f1f5f9',lw=0)
ax.plot(fechas[i0:w],serie[i0:w],color='#94a3b8',lw=1.8,marker='o',ms=2.6,label='Demanda real usada para ajustar los modelos')
ax.plot(xp,real,color='#1f2328',lw=2,marker='o',ms=3.2,label='Demanda real de enero a marzo de 2026',zorder=5)
est=[('Nivel','#00a383',(0,(5,2)),'Nivel (elegido en la prueba de 2025)'),('Nivel y patrón anual suavizado','#f47230','-','Nivel y patrón anual suavizado'),
     ('Modelo global (aprendizaje automático)','#257de0','-','Modelo global de aprendizaje automático')]
for k,c,ls,lab in est:
    ax.plot(xp,r[k],color=c,lw=2,ls=ls,label=f'{lab}: error medio {N(res.loc[k,"MAE"])} unid. ({N(res.loc[k,"MAPE"],1)} %)')
ax.text(xp[6],40,'Período pronosticado',ha='center',fontsize=8,color=TX2)
ax.set_ylim(0,900); ax.yaxis.set_major_locator(MultipleLocator(200))
M=['Ene','Feb','Mar','Abr','May','Jun','Jul','Ago','Sep','Oct','Nov','Dic']
ax.xaxis.set_major_locator(mpl.dates.MonthLocator())
ax.xaxis.set_major_formatter(FuncFormatter(lambda x,p:(lambda dt:M[dt.month-1]+('\n'+str(dt.year) if dt.month in (1,7) else ''))(mpl.dates.num2date(x))))
ax.set_xlabel('Semana (las marcas indican el inicio de cada mes)'); ax.set_ylabel('Unidades vendidas por semana')
ax.legend(frameon=False,fontsize=7.6,loc='upper left',bbox_to_anchor=(0,-.25))
fig.subplots_adjust(top=.78)
fig.text(.02,.99,'Leche entera Lactolanda de 1 litro: tres métodos de pronóstico frente a la demanda real',fontsize=11,fontweight='semibold',va='top')
fig.text(.02,.925,textwrap.fill('Pronósticos de 13 semanas desde el 5 de enero de 2026, calculados solo con datos hasta diciembre de 2025. El método de nivel fue el de menor error en la prueba con 2025; el modelo global fue el más preciso en 2026.',112),fontsize=8.4,color=TX2,va='top',linespacing=1.3)
fig.savefig('figuras/fig_producto_semanal.png'); plt.close(fig); print('ok')
