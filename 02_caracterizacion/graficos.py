"""Genera las figuras del artículo y el anexo exploratorio desde los CSV de evidencia."""
from pathlib import Path
import argparse
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.dates as md
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.colors import LinearSegmentedColormap,TwoSlopeNorm
from matplotlib.ticker import FuncFormatter

VERDE='#126661'; AZUL='#234765'; GRIS='#51606C'; ORO='#a65819'
MESES=['Ene','Feb','Mar','Abr','May','Jun','Jul','Ago','Sep','Oct','Nov','Dic']
PALETA=LinearSegmentedColormap.from_list('ventas',['#f5f5ed','#c9e2d9','#77b6ac','#246f72','#163d58'])
def leer(p):return pd.read_csv(p,sep=';',decimal=',')
def forma(x):return f'{x:.1f}'.replace('.',',')
def base(ax):
    ax.spines[['top','right','left']].set_visible(False)
    ax.spines['bottom'].set_color('#a9b4b9')
    ax.tick_params(length=0,labelcolor=GRIS,pad=5)
    ax.grid(axis='y',color='#dde4e4',linewidth=.65);ax.set_axisbelow(True)
def ejecutar(raiz):
    e=raiz/'evidencia'
    c=leer(e/'control_mensual.csv');t=pd.to_datetime(c.mes);dic=t.dt.month==12
    ix=leer(e/'indices_departamento.csv').set_index('departamento')
    mostradas=['INDUMENTARIA','CARNICERIA','BEBIDAS','ALIMENTOS','JUGUETERIA','HOGAR']
    plt.rcParams.update({'font.size':10,'axes.labelcolor':AZUL,'text.color':AZUL,'font.family':'DejaVu Sans','pdf.fonttype':42})
    with PdfPages(raiz/'ventas_mensuales.pdf') as pdf:
        fig,(a,b)=plt.subplots(2,1,figsize=(8.45,4.25),sharex=True,gridspec_kw={'height_ratios':[2.2,1]})
        fig.subplots_adjust(left=.105,right=.985,top=.84,bottom=.115,hspace=.34)
        for ax in (a,b):base(ax);ax.margins(x=.006)
        a.plot(t,c.registrado_Gs/1e9,color=AZUL,lw=1.7,label='Facturación registrada')
        a.plot(t,c.sin_0_Gs/1e9,color=VERDE,lw=1.9,label='Facturación conciliada sin código 0')
        a.scatter(t[dic],c.sin_0_Gs[dic]/1e9,color=ORO,s=13,zorder=4,label='Diciembre, sin código 0')
        a.yaxis.set_major_formatter(FuncFormatter(lambda valor,_: f'{valor:g}'.replace('.',',')))
        a.set_ylabel('Miles de millones\nde guaraníes',fontsize=9)
        a.legend(loc='lower left',bbox_to_anchor=(-.02,1.04),ncol=3,frameon=False,fontsize=8.8,columnspacing=1.25)
        a.set_ylim(0,1.10*(c.registrado_Gs/1e9).max())
        b.plot(t,c.registradas/1000,color=AZUL,lw=1.55);b.set_ylabel('Miles de\ntickets',fontsize=9)
        b.xaxis.set_major_locator(md.YearLocator());b.xaxis.set_major_formatter(md.DateFormatter('%Y'))
        pdf.savefig(fig);plt.close(fig)
        fig,ax=plt.subplots(figsize=(8.45,3.15));fig.subplots_adjust(left=.151,right=.986,top=.85,bottom=.22)
        v=ix.loc[mostradas].to_numpy()
        ax.imshow(v,aspect='auto',cmap=PALETA,vmin=.5,vmax=2.4)
        ax.set(xticks=np.arange(12),xticklabels=MESES,yticks=np.arange(len(mostradas)),
               yticklabels=['Indumentaria','Carnicería','Bebidas','Alimentos','Juguetería','Hogar'])
        ax.xaxis.tick_top();ax.tick_params(length=0,pad=6,labelsize=9)
        for i in range(v.shape[0]):
            for j in range(12):ax.text(j,i,forma(v[i,j]),ha='center',va='center',fontsize=8,color='white' if v[i,j]>1.55 else '#173c47')
        ax.spines[:].set_visible(False)
        fig.text(.15,.105,'1,0 = venta mensual media del departamento. Un índice de 2,0 indica el doble de ese importe.',fontsize=8.9)
        pdf.savefig(fig);plt.close(fig)
    d=leer(e/'indicadores_producto.csv')
    with PdfPages(e/'diagnosticos_graficos.pdf') as pdf:
        departamentos=list(d.groupby('departamento'))
        for desde in range(0,len(departamentos),9):
            fig,axes=plt.subplots(3,3,figsize=(10,9));fig.subplots_adjust(left=.09,right=.97,top=.90,bottom=.10,hspace=.55,wspace=.30)
            fig.suptitle('Concentración de la facturación por departamento',x=.09,ha='left',fontweight='bold',fontsize=15)
            for ax,(depto,sub) in zip(axes.flat,departamentos[desde:desde+9]):
                su=sub.venta_Gs.sort_values(ascending=False)
                x=np.r_[0,np.arange(1,len(su)+1)/len(su)*100];y=np.r_[0,su.cumsum()/su.sum()*100]
                ax.plot(x,y,color=VERDE,lw=1.8);ax.axhline(80,color=ORO,lw=.8,ls='--')
                ax.set(title=depto,xticks=[0,50,100],yticks=[0,50,100],ylim=(0,105));ax.title.set_fontsize(9);base(ax)
            for ax in list(axes.flat)[len(departamentos[desde:desde+9]):]:ax.set_visible(False)
            fig.supxlabel('Porcentaje acumulado de productos');fig.supylabel('Porcentaje acumulado de facturación');pdf.savefig(fig);plt.close(fig)
        def mapa(data,etiquetas,titulo,leyenda,escala):
            fig,ax=plt.subplots(figsize=(11,9));fig.subplots_adjust(left=.27,right=.94,top=.91,bottom=.12)
            img=ax.imshow(data,aspect='auto',cmap=PALETA,vmin=0)
            ax.set_yticks(range(len(data)));ax.set_yticklabels(etiquetas,fontsize=7.7);ax.tick_params(length=0)
            ax.set_title(titulo,loc='left',pad=12,fontsize=13)
            if escala=='meses':ax.set_xticks(range(12));ax.set_xticklabels(MESES,fontsize=8)
            else:ax.set_xticks(np.arange(0,data.shape[1],12));ax.set_xticklabels([str(a) for a in range(2019,2027)],fontsize=8)
            fig.colorbar(img,ax=ax,orientation='horizontal',shrink=.55,pad=.055,aspect=40,label=leyenda)
            pdf.savefig(fig);plt.close(fig)
        mapa(ix.to_numpy(),ix.index,'Índice mensual por departamento, 2019–2025','1 = media de los doce meses','meses')
        dias=leer(e/'venta_diaria_departamentos.csv').set_index('fecha').drop(columns='Tienda sin código 0')
        dias.index=pd.to_datetime(dias.index);mensual=dias.resample('MS').sum().T
        mapa(np.log10(1+mensual),mensual.index,'Facturación nominal mensual por departamento, 2019–2026','logaritmo decimal de 1 + guaraníes','historico')
        etiquetas={'venta_Gs':'Facturación (Gs)','cantidad':'Cantidad (unidad propia de cada código)','frecuencia':'Tickets con el producto','penetracion_pct':'Penetración (%)','fraccion_semanas_con_venta':'Fracción de semanas con venta','crecimiento_12_meses_pct':'Variación interanual (%)','pendiente_log_semanal':'Pendiente semanal de log(1 + cantidad)','CV':'Coeficiente de variación semanal'}
        lista=list(etiquetas)
        for i in range(0,len(lista),2):
            fig,axes=plt.subplots(1,2,figsize=(11.7,10.2),sharey=True);fig.subplots_adjust(left=.23,right=.96,top=.91,bottom=.10,wspace=.18)
            fig.suptitle('Distribuciones por departamento',x=.23,ha='left',fontweight='bold',fontsize=15)
            for col,ax in zip(lista[i:i+2],axes):
                valores=[v[col].dropna().to_numpy() for _,v in departamentos]
                ax.boxplot(valores,vert=False,showfliers=False,widths=.64,patch_artist=True,boxprops={'facecolor':'#b2d8cf'},medianprops={'color':AZUL},manage_ticks=False)
                ax.set_yticks(range(1,len(valores)+1));ax.set_yticklabels([n for n,g in departamentos],fontsize=7)
                if col in ['crecimiento_12_meses_pct','pendiente_log_semanal','CV','cantidad']:
                    ax.set_xscale('symlog',linthresh={'pendiente_log_semanal':.001,'CV':.1}.get(col,1))
                else:ax.set_xscale('log')
                ax.set_title(etiquetas[col],fontsize=10);ax.tick_params(labelsize=7);ax.grid(axis='x',color='#dbe3e3',lw=.6)
            fig.text(.23,.033,'Cajas entre cuartiles 1 y 3. Línea central = mediana. Se omiten puntos extremos. Escala logarítmica o simétrica si incluye cero.',fontsize=8)
            pdf.savefig(fig);plt.close(fig)
        z=d[lista].corr(method='spearman')
        fig,ax=plt.subplots(figsize=(8.5,7.4));fig.subplots_adjust(left=.22,bottom=.22,top=.89,right=.95)
        ax.imshow(z,aspect='auto',cmap='BrBG',vmin=-1,vmax=1)
        tit=['Ventas','Cantidad','Tickets','Penetración','Sem. con venta','Crecimiento','Pendiente','CV']
        ax.set_xticks(range(len(tit)),tit,rotation=42,ha='right');ax.set_yticks(range(len(tit)),tit)
        for i in range(len(tit)):
            for j in range(len(tit)):ax.text(j,i,forma(z.iloc[i,j]),ha='center',va='center',color='white' if abs(z.iloc[i,j])>.65 else '#183a42')
        ax.set_title('Correlaciones de Spearman entre indicadores',pad=12);pdf.savefig(fig);plt.close(fig)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('entrega',type=Path);a=p.parse_args();ejecutar(a.entrega)
