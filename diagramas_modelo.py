import matplotlib as mpl; mpl.use('Agg')
import matplotlib.pyplot as plt, matplotlib.font_manager as fm
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Polygon
for f in fm.findSystemFonts('fuentes/'): fm.fontManager.addfont(f)
plt.rcParams.update({'font.family':'Inter','savefig.dpi':300,'savefig.bbox':'tight','savefig.pad_inches':.08})
TXT='#1f2328'; TX2='#4b5563'; OUT='figuras/'
C={'datos':('#fff4ec','#f3c6a5'),'ana':('#eef4fd','#b9cff2'),'sal':('#ecfdf5','#a7dcc7'),'tienda':('#f5f3ff','#cfc6f5')}
def box(ax,x,y,w,h,fc,ec,title,body=None,fs=8.2):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0,rounding_size=1.2',fc=fc,ec=ec,lw=1))
    if body:
        ax.text(x+2,y+h-2.2,title,fontsize=8.8,fontweight='semibold',color=TXT,va='top')
        ax.text(x+2,y+h-5.6,body,fontsize=fs,color=TX2,va='top',linespacing=1.3)
    else:
        ax.text(x+w/2,y+h/2,title,fontsize=8.6,color=TXT,ha='center',va='center',linespacing=1.25)
def arrow(ax,p0,p1,rad=0,col='#6b7280'):
    ax.add_patch(FancyArrowPatch(p0,p1,arrowstyle='-|>',mutation_scale=11,color=col,lw=1.1,connectionstyle=f'arc3,rad={rad}'))

# ---------- Diagrama general ----------
fig,ax=plt.subplots(figsize=(6.6,9.4)); ax.set_xlim(0,100); ax.set_ylim(0,142); ax.axis('off')
etapas=[('datos','1. Exportación de los registros','Cabeceras y detalle de facturas, maestro de productos','Soporte del ERP · quincenal'),
 ('datos','2. Preparación y conciliación','Lectura de decimales, conciliación cabecera = líneas,\nexclusión del código 0 y controles de calidad','Responsable de datos · quincenal'),
 ('ana','3. Paneles por producto','Venta, cantidad y compras por semana y por mes','Responsable de datos · quincenal'),
 ('ana','4. Indicadores y patrones','Venta, frecuencia, CV, ADI, ABC–XYZ, tendencia\ny reglas de pares de productos','Responsable de datos · quincenal'),
 ('ana','5. Priorización y protecciones','Percentil de venta en el departamento (M0), modelo\nalternativo (M4); básicos, complementos y frontera','Responsable de datos · quincenal'),
 ('ana','6. Reglas de acción','Núcleo, crecimiento, mantener, revisar,\nnovedad o candidato a salida','Gerencia aprueba los umbrales · revisión anual'),
 ('sal','7. Salidas para decidir','Lista por departamento, ficha por producto,\nescenarios de retiro y planilla del plan','Responsable de datos · quincenal'),
 ('tienda','8. Decisión y ejecución en tienda','Pedidos, reposición, control de góndola\ny revisión de candidatos a salida','Gerencia, encargados y repositores · semanal'),
 ('tienda','9. Seguimiento','Disponibilidad, quiebres, merma, error de pronóstico\ny avance de las revisiones','Gerencia y encargados · quincenal')]
h=12.6; gap=2.6; y=142-h-1
xs=12; w=58
for k,(cat,t,b,r) in enumerate(etapas):
    fc,ec=C[cat]; box(ax,xs,y,w,h,fc,ec,t,b,fs=7.6)
    ax.text(xs+w+2.5,y+h/2,r.replace(' · ','\n'),fontsize=7.6,color=TX2,va='center',linespacing=1.3)
    if k<len(etapas)-1: arrow(ax,(xs+w/2,y),(xs+w/2,y-gap))
    if k==0: ytop=y+h
    ylast=y; y-=h+gap
# retroalimentación
ax.add_patch(FancyArrowPatch((xs,ylast+h/2),(xs,ytop-h/2),arrowstyle='-|>',mutation_scale=11,color='#00a383',lw=1.2,connectionstyle='bar,fraction=-0.08'))
ax.text(3.2,(ylast+ytop)/2,'Nuevo corte de datos y ajuste de umbrales',rotation=90,fontsize=7.6,color='#00a383',ha='center',va='center')
from matplotlib.patches import Patch
ax.legend(handles=[Patch(fc=C[k][0],ec=C[k][1],label=l) for k,l in [('datos','Datos'),('ana','Análisis'),('sal','Salidas'),('tienda','Ejecución en tienda')]],
          loc='lower center',bbox_to_anchor=(.5,-.04),ncol=4,frameon=False,fontsize=7.8)
fig.savefig(OUT+'fig_modelo_general.png'); plt.close(fig)

# ---------- Diagrama de flujo de la acción ----------
fig,ax=plt.subplots(figsize=(6.6,8.8)); ax.set_xlim(0,100); ax.set_ylim(-14,122); ax.axis('off')
def diamond(cx,cy,w,h,text):
    ax.add_patch(Polygon([(cx,cy+h/2),(cx+w/2,cy),(cx,cy-h/2),(cx-w/2,cy)],closed=True,fc='#eef4fd',ec='#b9cff2',lw=1))
    ax.text(cx,cy,text,fontsize=7.7,ha='center',va='center',color=TXT,linespacing=1.25)
def out(x,y,text,fc,ec):
    ax.add_patch(FancyBboxPatch((x,y-3.6),24,7.2,boxstyle='round,pad=0,rounding_size=1.2',fc=fc,ec=ec,lw=1))
    ax.text(x+12,y,text,fontsize=8.4,fontweight='semibold',ha='center',va='center',color=TXT)
def lab(x,y,t): ax.text(x,y,t,fontsize=7.4,color=TX2,ha='center',va='center',bbox=dict(fc='white',ec='none',pad=.6))
cx=34; dw=44; dh=13.5
box(ax,cx-20,112,40,7,'#f3f4f6','#d1d5db','Producto con datos del último corte')
ys=[97,80,63,46,29]
qs=['¿Menos de 12 meses\ncon venta?','¿Percentil de venta\n≥ 80?','¿Percentil ≥ 50 y tendencia\npositiva significativa?','¿Percentil ≥ 30 y tendencia\nnula o negativa?','¿Percentil < 30 y tendencia\nnula o negativa?']
outs=[('Novedad','#f3f4f6','#d1d5db'),('Núcleo','#ecfdf5','#a7dcc7'),('Crecimiento','#ecfdf5','#a7dcc7'),('Mantener','#eef4fd','#b9cff2')]
arrow(ax,(cx,112),(cx,ys[0]+dh/2))
for i,(y,q) in enumerate(zip(ys,qs)):
    diamond(cx,y,dw,dh,q)
    if i<4:
        out(70,y,*outs[i]); arrow(ax,(cx+dw/2,y),(70,y)); lab(63,y+2.2,'Sí')
        arrow(ax,(cx,y-dh/2),(cx,ys[i+1]+dh/2)); lab(cx+3.5,y-dh/2-2.2,'No')
# último rombo
y=ys[4]
out(70,y,'Revisar','#fff7e6','#f3d18a'); arrow(ax,(cx+dw/2,y),(70,y)); lab(63,y+2.2,'No')
diamond(cx,12,dw,dh,'¿Protegido? (básico,\ncomplemento de un A,\nfrontera o sin pertenencia)')
arrow(ax,(cx,y-dh/2),(cx,12+dh/2)); lab(cx+3.5,y-dh/2-2.2,'Sí')
out(70,12,'Candidato a salida','#fdecec','#f2b8b8'); arrow(ax,(cx+dw/2,12),(70,12)); lab(63,14.2,'No')
ax.add_patch(FancyBboxPatch((cx-12,-12.6),24,7.2,boxstyle='round,pad=0,rounding_size=1.2',fc='#fff7e6',ec='#f3d18a',lw=1))
ax.text(cx,-9,'Revisar',fontsize=8.4,fontweight='semibold',ha='center',va='center',color=TXT)
arrow(ax,(cx,12-dh/2),(cx,-5.4)); lab(cx+3.5,12-dh/2-2.2,'Sí')
fig.savefig(OUT+'fig_flujo_accion.png'); plt.close(fig)
print('ok')
