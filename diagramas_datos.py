import matplotlib as mpl; mpl.use('Agg')
import matplotlib.pyplot as plt, matplotlib.font_manager as fm
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle
for f in fm.findSystemFonts('fuentes/'): fm.fontManager.addfont(f)
plt.rcParams.update({'font.family':'Inter','savefig.dpi':300,'savefig.bbox':'tight','savefig.pad_inches':.08})
TXT='#1f2328'; TX2='#4b5563'; OUT='figuras/'
# ---------- relaciones entre fuentes ----------
fig,ax=plt.subplots(figsize=(6.8,5.2)); ax.set_xlim(0,100); ax.set_ylim(0,80); ax.axis('off')
def tabla(x,y,w,titulo,campos,fc,ec,clave=()):
    hh=4.6; h=hh*(len(campos)+1)
    ax.add_patch(Rectangle((x,y-h),w,h,fc='white',ec=ec,lw=1))
    ax.add_patch(Rectangle((x,y-hh),w,hh,fc=fc,ec=ec,lw=1))
    ax.text(x+w/2,y-hh/2,titulo,ha='center',va='center',fontsize=8.6,fontweight='semibold',color=TXT)
    pos={}
    for k,c in enumerate(campos):
        yy=y-hh*(k+1.5); pos[c]=yy
        ax.text(x+1.5,yy,('🔑 ' if False else '')+c,va='center',fontsize=7.6,color=TXT if c in clave else TX2,fontweight='semibold' if c in clave else 'normal')
    return pos
cab=tabla(2,76,27,'Cabeceras de facturas',['id_factura','fecha_compra','hora_compra','id_cliente','medio_pago','total_factura','estado'],'#fff4ec','#f3c6a5',('id_factura','id_cliente'))
det=tabla(37,76,27,'Detalle de facturas',['id_factura','item','cod_producto','codigo_barras','cantidad','precio_unitario','descuento','total_linea'],'#eef4fd','#b9cff2',('id_factura','cod_producto'))
pro=tabla(71,76,27,'Maestro de productos',['codigo_interno','codigo_barras','nombre','categoria','sub_categoria','marca','unidad_medida','precio'],'#ecfdf5','#a7dcc7',('codigo_interno',))
cli=tabla(2,32,27,'Clientes',['id_cliente','fecha_nacimiento','genero','localidad'],'#f5f3ff','#cfc6f5',('id_cliente',))
def rel(x0,y0,x1,y1,l0,l1,rad=0):
    ax.add_patch(FancyArrowPatch((x0,y0),(x1,y1),arrowstyle='-',color='#6b7280',lw=1.1,connectionstyle=f'arc3,rad={rad}'))
    ax.text(x0+(1.2 if x1>x0 else -1.2),y0+1.4,l0,fontsize=7.6,color='#b45309',fontweight='semibold',ha='left' if x1>x0 else 'right')
    ax.text(x1+(-1.2 if x1>x0 else 1.2),y1+1.4,l1,fontsize=7.6,color='#b45309',fontweight='semibold',ha='right' if x1>x0 else 'left')
rel(29,cab['id_factura'],37,det['id_factura'],'1','N')
y0=det['cod_producto']; y1=pro['codigo_interno']
ax.plot([64,67.5,67.5,71],[y0,y0,y1,y1],color='#6b7280',lw=1.1)
ax.text(65.2,y0+1.4,'N',fontsize=7.6,color='#b45309',fontweight='semibold'); ax.text(69.6,y1+1.4,'1',fontsize=7.6,color='#b45309',fontweight='semibold')
ax.add_patch(FancyArrowPatch((15.5,76-4.6*8),(15.5,32),arrowstyle='-',color='#6b7280',lw=1.1))
ax.text(17,76-4.6*8-2,'N',fontsize=7.6,color='#b45309',fontweight='semibold'); ax.text(17,33.5,'1',fontsize=7.6,color='#b45309',fontweight='semibold')
ax.text(37,24,'Claves de unión (en negrita):\n• id_factura une cada línea con su cabecera.\n• cod_producto = codigo_interno une cada línea con su ficha.\n• id_cliente une la cabecera con el registro de clientes\n  (sin atributos: fecha, género y localidad vacíos).\n\nCódigo 0 en cod_producto: fondo de apertura de caja,\nno es un producto del maestro.',fontsize=7.6,color=TX2,va='top',linespacing=1.35)
fig.savefig(OUT+'fig_relaciones_fuentes.png'); plt.close(fig)

# ---------- proceso de preparación y conciliación ----------
fig,ax=plt.subplots(figsize=(7.0,9.2)); ax.set_xlim(0,104); ax.set_ylim(0,146); ax.axis('off')
def caja(x,y,w,h,t,b,fc,ec):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0,rounding_size=1.2',fc=fc,ec=ec,lw=1))
    ax.text(x+2,y+h-2.2,t,fontsize=8.4,fontweight='semibold',color=TXT,va='top')
    if b: ax.text(x+2,y+h-6.2,b,fontsize=7.4,color=TX2,va='top',linespacing=1.3)
def arr(p0,p1,col='#6b7280'): ax.add_patch(FancyArrowPatch(p0,p1,arrowstyle='-|>',mutation_scale=10,color=col,lw=1.05))
pasos=[('Archivos exportados del ERP','UTF-16, coma como separador de columnas y de decimales,\npor año, semestre o trimestre'),
('1. Lectura y decodificación','Reconstrucción de cantidad (4 decimales) y de precio,\ndescuento y total (2 decimales); solo lecturas únicas'),
('2. Validación de cabeceras','Fecha dentro del año del archivo, clave no repetida\ny archivos duplicados descartados'),
('3. Vínculo línea–cabecera','Cada línea se une con su comprobante por id_factura'),
('4. Ítems repetidos','Copias idénticas: se conserva una; copias distintas:\nel comprobante queda sin conciliar'),
('5. Conciliación','Suma de las líneas = total de la cabecera'),
('6. Separación del código 0','El fondo de apertura se conserva en los totales\ny se excluye de la venta comercial'),
('7. Paneles y verificación','Producto–semana, producto–mes y departamento–día;\nla suma de los paneles se contrasta con el control mensual')]
lados={1:'Líneas ambiguas o incompletas\n→ registro de revisión',2:'Cabeceras inválidas\n→ el proceso se detiene',3:'Líneas sin cabecera (2019–2021)\n→ separadas y analizadas aparte',4:'Ítems en conflicto\n→ comprobante excluido',5:'Comprobantes con descuadre\n→ excluidos (0,04 % del importe)',6:'Comprobantes solo con código 0\n→ fuera de las compras comerciales'}
h=13.4; gap=3.6; y=146-h-1; xs=2; w=60
for k,(t,b) in enumerate(pasos):
    fc,ec=(('#fff4ec','#f3c6a5') if k==0 else ('#ecfdf5','#a7dcc7') if k==7 else ('#eef4fd','#b9cff2'))
    caja(xs,y,w,h,t,b,fc,ec)
    if k in lados:
        ax.add_patch(FancyBboxPatch((xs+w+5,y+1.6),37,h-3.2,boxstyle='round,pad=0,rounding_size=1.2',fc='#fdf2f2',ec='#f2b8b8',lw=.9))
        ax.text(xs+w+6.5,y+h/2,lados[k],fontsize=7.0,color=TX2,va='center',linespacing=1.3)
        arr((xs+w,y+h/2),(xs+w+5,y+h/2),'#d97777')
    if k<len(pasos)-1: arr((xs+w/2,y),(xs+w/2,y-gap))
    y-=h+gap
fig.savefig(OUT+'fig_proceso_conciliacion.png'); plt.close(fig)
print('ok')
