import matplotlib as mpl; mpl.use('Agg')
import matplotlib.pyplot as plt, matplotlib.font_manager as fm
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
for f in fm.findSystemFonts('fuentes/'): fm.fontManager.addfont(f)  # carpeta con la fuente Inter (opcional)
plt.rcParams.update({'font.family':'Inter','savefig.dpi':300,'savefig.bbox':'tight','savefig.pad_inches':.08})
TXT='#1f2328'; TX2='#4b5563'
fig,ax=plt.subplots(figsize=(6.6,5.0)); ax.set_xlim(0,100); ax.set_ylim(0,100); ax.axis('off')
def caja(x,y,w,h,fc,ec,titulo=None,texto=None,fs=8.5,bold=False):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0,rounding_size=1.6',fc=fc,ec=ec,lw=1))
    if titulo: ax.text(x+w/2,y+h-3.2,titulo,ha='center',va='top',fontsize=9.5,fontweight='semibold',color=TXT)
    if texto: ax.text(x+w/2,y+(h-8)/2 if titulo else y+h/2,texto,ha='center',va='center',fontsize=fs,color=TX2 if titulo else TXT,linespacing=1.3,fontweight='semibold' if bold else 'normal')
def flecha(y0,y1):
    ax.add_patch(FancyArrowPatch((50,y0),(50,y1),arrowstyle='-|>',mutation_scale=12,color='#6b7280',lw=1.2))
ax.text(50,2,'Sistema de facturación (ERP) y maestro de productos',ha='center',va='center',fontsize=8.5,color=TX2)
flecha(5,10)
caja(5,10,90,19,'#fff4ec','#f3c6a5','Capa de datos','Lectura, depuración y conciliación de cabeceras y detalle;\npaneles por producto, semana y mes')
flecha(29,33)
caja(5,33,90,40,'#eef4fd','#b9cff2','Capa analítica')
mods=[['Indicadores y patrones\nde demanda','Priorización (M0) y\nmodelo alternativo (M4)','Complementariedad\ny protecciones'],['Pronóstico semanal','Reglas de acción','Escenarios de retiro']]
for r,fila in enumerate(mods):
    for c,t in enumerate(fila):
        caja(9+c*28.3,52-r*16,25,12,'white','#b9cff2',texto=t,fs=8)
flecha(73,78)
caja(5,78,90,19,'#ecfdf5','#a7dcc7','Capa de salida','Listas priorizadas por departamento, fichas por producto,\nescenarios de retiro y planilla del plan comercial')
fig.savefig('figuras/fig_arquitectura.png'); print('ok')
