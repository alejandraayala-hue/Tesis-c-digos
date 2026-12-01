"""Tablero local: python3 tablero.py y abrir http://localhost:8765"""
from pathlib import Path
from http.server import BaseHTTPRequestHandler,HTTPServer
from urllib.parse import parse_qs,urlparse,urlencode
from html import escape
import pandas as pd
import numpy as np
root=Path(__file__).resolve().parent/'resultados'
def datos(n):
    return pd.read_csv(root/n,dtype={'codigo':str})
b=datos('productos.csv.gz')
sc=datos('escenarios.csv')
hist=datos('historia.csv.gz').set_index('codigo')
fc=datos('pronosticos_por_producto.csv.gz').set_index('codigo')
sh=datos('shap_local.csv.gz').set_index('codigo')
def tabla(d):
    return d.to_html(index=False,border=0,na_rep='Sin dato',float_format=lambda x:f'{x:,.2f}'.replace(',','@').replace('.',',').replace('@','.'))
def menu(k,values,q):
    return '<select name="'+k+'">'+''.join(f'<option {"selected" if str(v)==q.get(k) else ""}>{escape(str(v))}</option>' for v in values)+'</select>'
def vista(q):
    v=q.get('vista','Resumen')
    tabs=['Resumen','Lista','Ficha','Escenarios']
    if v not in tabs:v=tabs[0]
    nav=' '.join(f'<a href="?vista={t}">{t}</a>' for t in tabs)
    content=''
    if v in ['Resumen','Lista']:
        low,mid,high=[int(q.get(k,x)) for k,x in [('bajo',30),('medio',50),('alto',80)]]
        if not 0<low<mid<high<=100:raise ValueError('Los umbrales deben estar ordenados entre 1 y 100.')
        d=b.copy()
        d['Acción']=np.select([d.meses.lt(12),d.IP.ge(high),d.IP.ge(mid)&d.tendencia.gt(0)&d.p.lt(.05),d.IP.ge(low)&d.tendencia.le(0),d.IP.lt(low)&~d.protegido&d.tendencia.le(0)],['Novedad','Núcleo','Crecimiento','Mantener','Candidato a salida'],default='Revisar')
        form='Departamento '+menu('dep',['Todos',*sorted(d.dep.unique())],q)
        if q.get('dep','Todos')!='Todos':d=d[d.dep==q['dep']]
        form+=' Familia '+menu('familia',['Todas',*sorted(d.familia.dropna().unique())],q)
        if q.get('familia','Todas')!='Todas':d=d[d.familia==q['familia']]
        form+='<p>Percentiles de revisión, crecimiento y núcleo '+''.join(f'<input type="number" min="1" max="100" name="{k}" value="{x}">' for k,x in zip(['bajo','medio','alto'],[low,mid,high]))+'</p>'
        pg=max(1,int(q.get('pagina',1)))
        if v=='Lista':form+=f' Página <input type="number" min="1" name="pagina" value="{pg}">'
        content=f'<form><input type="hidden" name="vista" value="{v}">{form} <button>Aplicar</button></form>'
        if v=='Resumen':
            content+=tabla(pd.crosstab(d.dep,d.Acción).reset_index())
        else:
            data=d.sort_values(['dep','IP','codigo'],ascending=[True,False,True]).iloc[(pg-1)*100:pg*100]
            content+=f'<p>{len(d):,} artículos · 100 por página. Abrí el código para consultar su ficha.</p>'+data[['codigo','nombre','dep','familia','IP','Acción']].assign(codigo=lambda x:x.codigo.map(lambda c:f'<a href="?vista=Ficha&codigo={c}">{c}</a>'),nombre=lambda x:x.nombre.map(escape),dep=lambda x:x.dep.map(escape),familia=lambda x:x.familia.fillna('').map(escape)).to_html(index=False,escape=False,float_format=lambda x:f'{x:.2f}')
    elif v=='Ficha':
        code=q.get('codigo',b.codigo.iloc[0])
        content='<form><input type="hidden" name="vista" value="Ficha">Código <input name="codigo" value="'+escape(code,quote=True)+'"> <button>Buscar</button></form>'
        d=b[b.codigo==code]
        if d.empty:return nav,content+'<p>Código fuera de la cohorte 2024.</p>'
        r=d.iloc[0]
        content+=f'<h2>{escape(r.nombre)}</h2><p>{escape(r.dep)} · {escape(str(r.familia))}</p><p>Prioridad por venta (M0): percentil {r.IP:.2f} dentro del departamento. Acción con umbrales originales: {r.accion}.</p>'
        content+=tabla(d[['venta','ABC','meses','tendencia','p','asociado_A_lift3','frontera','sin_membresia','estrategico']])
        content+='<h3>Venta mensual observada hasta diciembre de 2024 (Gs.)</h3>'+tabla(hist.loc[[code]].assign(Venta=lambda x:x.importe_cent/100)[['periodo','Venta']])
        content+='<h3>Pronóstico separado · enero a marzo de 2026</h3>'
        if code in fc.index and fc.loc[code].filter(regex='^2026').notna().any():
            f=fc.loc[code];content+=escape(str(f.modelo))+' · '+escape(str(f.unidad_medida))+tabla(f.filter(regex='^2026').rename_axis('Semana').reset_index(name='Cantidad'))
        else:content+='<p>Sin pronóstico disponible para este código.</p>'
        content+='<h3>SHAP del modelo alternativo LightGBM</h3><p>Aportes al margen de prioridad alta. El ranking M0 se explica por la venta.</p>'+tabla(sh.loc[code].sort_values(key=abs,ascending=False).rename_axis('Variable').reset_index(name='Aporte'))
    else:
        alpha=int(q.get('alpha','25'));rep=int(q.get('replica','1'))
        if alpha not in (0,25,50) or not 1<=rep<=1000:raise ValueError('Selección fuera de rango.')
        content='<form><input type="hidden" name="vista" value="Escenarios">Transferencia (%) '+menu('alpha',[0,25,50],dict(q,alpha=str(alpha)))+f' Réplica E4 <input type="number" name="replica" min="1" max="1000" value="{rep}"> <button>Simular</button></form><p>Retiros definidos en 2024 y ventas observadas en 2025. Los tickets afectados pierden todos sus artículos antes de la transferencia supuesta.</p>'
        content+=tabla(sc[sc.replica.isin([0,rep])][['escenario','replica','retiros','surtido_observado_restante',f'retencion_{alpha}','tickets_solo_retirados_ene_jun','retiros_A','retiros_B','retiros_C']])
    return nav,content
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        q={k:v[-1] for k,v in parse_qs(urlparse(self.path).query).items()}
        try:nav,body=vista(q)
        except ValueError as err:nav='<a href="/">Volver</a>';body=escape(str(err))
        html=f'''<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Surtido comercial</title><style>body{{font:16px system-ui;margin:3vw;color:#173333;background:#fafaf6}}nav,form{{padding:1em 0}}a{{color:#146256;margin-right:1em}}h1{{font:2.6rem Georgia}}table{{border-collapse:collapse;background:white}}td,th{{padding:.45em .65em;border-bottom:1px solid #ddd;text-align:left}}th{{background:#dce9e0}}input[type=number]{{width:5em}}button,select,input{{padding:.4em}}main{{overflow:auto}}</style><h1>Planificación del surtido</h1><nav>{nav}</nav><main>{body}</main></html>'''
        data=html.encode();self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
if __name__=='__main__':
    print('Abrí http://localhost:8765',flush=True)
    HTTPServer(('127.0.0.1',8765),Handler).serve_forever()
