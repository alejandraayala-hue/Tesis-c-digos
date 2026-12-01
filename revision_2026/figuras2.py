import json, numpy as np, pandas as pd, matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt, matplotlib.font_manager as fm
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
from matplotlib.ticker import FuncFormatter, MultipleLocator
for f in fm.findSystemFonts('fuentes/'): fm.fontManager.addfont(f)  # carpeta con la fuente Inter (opcional)
TXT='#1f2328'; TX2='#6b7280'; GRID='#e5e7eb'; BLUE='#257de0'; ORANGE='#f47230'; AQUA='#00a383'; VIOLET='#6a4ce2'; LIGHT='#cbd5e1'
plt.rcParams.update({'axes.labelsize':9,'font.family':'Inter','font.size':9,'axes.edgecolor':LIGHT,'axes.labelcolor':TX2,'xtick.color':TX2,'ytick.color':TX2,
  'text.color':TXT,'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,'axes.grid':True,'axes.grid.axis':'y',
  'grid.color':GRID,'grid.linewidth':.7,'axes.axisbelow':True,'xtick.major.size':0,'ytick.major.size':0,'savefig.dpi':300,'savefig.bbox':'tight','savefig.pad_inches':.08})
fmt=lambda d=0: FuncFormatter(lambda x,p: f'{x:,.{d}f}'.replace(',','X').replace('.',',').replace('X','.'))
W='trabajo/'; OUT='figuras/'
def titulo(ax,t,sub=None):
    ax.text(0,1.13 if sub else 1.05,t,transform=ax.transAxes,fontsize=10,fontweight='semibold',color=TXT,va='bottom')
    if sub: ax.text(0,1.04,sub,transform=ax.transAxes,fontsize=8.5,color=TX2,va='bottom')

# ---------- Figura 3.1 ----------
rows=[]
for y in range(2019,2027):
    for m,v in json.load(open(W+f'y{y}.json'))['meses'].items():
        rows.append((pd.Timestamp(m+'-01'),v[0]/1e8,(v[1]-v[2])/1e8,v[3]))
d=pd.DataFrame(rows,columns=['mes','registrada','comercial','comprobantes'])
fig,(a1,a2)=plt.subplots(2,1,figsize=(6.4,5.4),sharex=True,gridspec_kw={'height_ratios':[1.55,1],'hspace':.42})
x=d.mes
a1.fill_between(x,d.comercial,d.registrada,where=x>=pd.Timestamp('2022-01-01'),color=ORANGE,alpha=.13,lw=0,step=None)
a1.plot(x,d.registrada.where(x>=pd.Timestamp('2021-12-01')),color=ORANGE,lw=1.3)
a1.plot(x,d.comercial,color=BLUE,lw=1.7)
a1.set_ylim(0,13500); a1.yaxis.set_major_locator(MultipleLocator(3000)); a1.yaxis.set_major_formatter(fmt())
titulo(a1,'a) Facturación mensual, enero 2019–junio 2026'); a1.set_ylabel('Facturación (millones de Gs.)')
lx=d.mes.iloc[-1]+pd.Timedelta(days=25)
a1.text(lx,d.registrada.iloc[-1],'Facturación\nregistrada',color=ORANGE,fontsize=8.5,va='center',fontweight='medium')
a1.text(lx,d.comercial.iloc[-1],'Venta\ncomercial',color=BLUE,fontsize=8.5,va='center',fontweight='medium')
a1.text(pd.Timestamp('2023-05-15'),7100,'Fondo de\napertura\n(código 0)',color='#b4531f',fontsize=7.8,ha='center',va='center',linespacing=1.1)
for yy in [2019,2020,2021,2022,2023,2024,2025]:
    r=d[d.mes==pd.Timestamp(f'{yy}-12-01')].iloc[0]
a1.annotate('Picos de diciembre',xy=(pd.Timestamp('2020-12-01'),d.loc[d.mes==pd.Timestamp('2020-12-01'),'comercial'].iat[0]+150),
            xytext=(pd.Timestamp('2020-06-01'),8300),fontsize=8,color=TX2,ha='center',arrowprops=dict(arrowstyle='-',color=TX2,lw=.7))
a1.axvline(pd.Timestamp('2022-01-01'),color=TX2,lw=.7,ls=(0,(2,3)))
a1.text(pd.Timestamp('2021-12-10'),12900,'Cambio de registro de\nla apertura de caja',fontsize=7.8,color=TX2,ha='right',va='top')
a2.plot(x,d.comprobantes/1000,color=AQUA,lw=1.7)
a2.set_ylim(0,110); a2.yaxis.set_major_locator(MultipleLocator(25))
titulo(a2,'b) Comprobantes emitidos por mes, enero 2019–junio 2026'); a2.set_ylabel('Comprobantes (miles)'); a2.set_xlabel('Año')
lo=d.loc[d.comprobantes.idxmin()]
a2.annotate('Abril de 2020',xy=(lo.mes,lo.comprobantes/1000),xytext=(lo.mes+pd.Timedelta(days=150),22),fontsize=8,color=TX2,arrowprops=dict(arrowstyle='-',color=TX2,lw=.7))
a2.axvline(pd.Timestamp('2022-01-01'),color=TX2,lw=.7,ls=(0,(2,3)))
for a in (a1,a2): a.spines['bottom'].set_color(LIGHT); a.set_xlim(pd.Timestamp('2018-12-01'),pd.Timestamp('2026-08-01'))
a1.tick_params(axis='x',labelbottom=True); a1.set_xlabel('Año')
fig.savefig(OUT+'fig_facturacion_mensual.png'); plt.close(fig)

# ---------- Figura 3.2: Pareto ----------
g=pd.read_pickle(W+'oe/caract.pkl'); g=g[g.V>0]
fig,ax=plt.subplots(figsize=(6.4,3.7))
ser=[('Carnicería',g[g.dep=='CARNICERIA'],ORANGE),('Tienda',g,TXT),('Indumentaria',g[g.dep=='INDUMENTARIA'],VIOLET),('Alimentos',g[g.dep=='ALIMENTOS'],BLUE)]
ax.axhline(80,color=TX2,lw=.7,ls=(0,(2,3)))
ends={}
for nm,xx,c in ser:
    v=np.sort(xx.V.to_numpy())[::-1]; cy=100*np.r_[0,np.cumsum(v)/v.sum()]; cx=100*np.arange(len(v)+1)/len(v)
    ax.plot(cx,cy,color=c,lw=1.8 if nm!='Tienda' else 1.4,ls='-' if nm!='Tienda' else (0,(4,2)))
    k=np.searchsorted(cy,80); ax.plot(cx[k],80,'o',ms=5,color=c,mec='white',mew=1.2,zorder=5)
    ends[nm]=(cx[k],c)
from matplotlib.lines import Line2D
vals={'Carnicería':'2,1 %','Tienda':'4,6 %','Indumentaria':'5,8 %','Alimentos':'15,1 %'}
hs=[Line2D([0],[0],color=c,lw=1.8 if nm!='Tienda' else 1.4,ls='-' if nm!='Tienda' else (0,(4,2)),marker='o',ms=5,mec='white',mew=1.2) for nm,_,c in ser]
lg=ax.legend(hs,[f'{nm}   {vals[nm]}' for nm,_,_ in ser],title='Códigos que reúnen el 80 % de la venta',loc='lower right',frameon=True,facecolor='white',edgecolor=GRID,fontsize=8.5,title_fontsize=8.5,borderpad=.8,labelspacing=.7,handlelength=2.4)
lg._legend_box.align='left'
ax.set_xlim(0,40); ax.set_ylim(0,101); ax.xaxis.set_major_formatter(FuncFormatter(lambda x,p:f'{x:.0f} %')); ax.yaxis.set_major_formatter(FuncFormatter(lambda x,p:f'{x:.0f} %'))
ax.set_xlabel('Proporción acumulada de códigos, ordenados de mayor a menor venta (%)'); ax.set_ylabel('Proporción acumulada de la venta (%)'); ax.grid(axis='x',color=GRID,lw=.7)
ax.text(40,81.5,'80 % de la venta',ha='right',fontsize=8,color=TX2)

fig.subplots_adjust(top=.82)
fig.text(.02,.985,'Concentración de la venta por códigos de producto',fontsize=11,fontweight='semibold',color=TXT,va='top')
fig.text(.02,.925,'Proporción acumulada de la venta, con los códigos ordenados de mayor a menor venta (enero 2019–junio 2026)',fontsize=8.4,color=TX2,va='top')
fig.savefig(OUT+'fig_pareto.png'); plt.close(fig)

# ---------- Figura 3.3: índice estacional ----------
dep=pd.Series(pd.read_pickle(W+'depmap.pkl'))
cm=pd.concat([pd.read_csv(W+f'codmes_{y}.csv',dtype={'codigo':str}) for y in range(2019,2026)])
cm=cm[cm.codigo!='0']; cm['dep']=dep.reindex(cm.codigo.astype(np.int64)).values
cm['m']=cm.mes.str[5:].astype(int); cm['y']=cm.mes.str[:4]
deps={'JUGUETERIA':'Juguetería','INDUMENTARIA':'Indumentaria','BEBIDAS':'Bebidas','HOGAR':'Hogar','CARNICERIA':'Carnicería','ALIMENTOS':'Alimentos','LACTEOS':'Lácteos'}
t=cm[cm.dep.isin(deps)].groupby(['dep','y','m']).venta_cent.sum().groupby(['dep','m']).mean().unstack()
ie=t.div(t.mean(axis=1),axis=0).loc[list(deps)]; ie.index=[deps[i] for i in ie.index]
cmap=LinearSegmentedColormap.from_list('div',['#2f6fbf','#f3f4f6','#e8682a'])
fig,ax=plt.subplots(figsize=(6.4,3.3))
lim=np.log(3.2); im=ax.imshow(np.log(ie.values),cmap=cmap,norm=TwoSlopeNorm(0,-lim,lim),aspect='auto')
meses=['Ene','Feb','Mar','Abr','May','Jun','Jul','Ago','Sep','Oct','Nov','Dic']
ax.set_xticks(range(12),meses); ax.set_yticks(range(len(ie)),ie.index); ax.grid(False)
ax.set_xlabel('Mes'); ax.set_ylabel('Departamento')
for s in ax.spines.values(): s.set_visible(False)
for i in range(ie.shape[0]):
    for j in range(12):
        v=ie.values[i,j]; ax.text(j,i,f'{v:.2f}'.replace('.',','),ha='center',va='center',fontsize=7.6,
                                 color='white' if (v>=1.9 or v<=0.5) else TXT,fontweight='semibold' if v>=1.5 else 'normal')
ax.set_xticks(np.arange(-.5,12,1),minor=True); ax.set_yticks(np.arange(-.5,len(ie),1),minor=True)
ax.grid(which='minor',color='white',lw=2); ax.tick_params(which='minor',length=0)
cb=fig.colorbar(im,ax=ax,fraction=.03,pad=.02,ticks=np.log([.5,.75,1,1.5,2,3])); cb.ax.set_yticklabels(['0,5','0,75','1','1,5','2','3']); cb.outline.set_visible(False); cb.ax.tick_params(labelsize=8,length=0)
cb.set_label('Índice estacional (1 = promedio mensual)',fontsize=8.5,color=TX2)
fig.subplots_adjust(top=.80)
fig.text(.02,.99,'Índice estacional mensual por departamento',fontsize=11,fontweight='semibold',color=TXT,va='top')
fig.text(.02,.925,'Venta media de cada mes dividida por la venta mensual media del departamento, 2019–2025 (1,00 = mes promedio)',fontsize=8.4,color=TX2,va='top')
fig.savefig(OUT+'fig_indice_estacional.png'); plt.close(fig)
print('ok')
