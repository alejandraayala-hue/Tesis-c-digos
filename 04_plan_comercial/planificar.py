"""Ejecutar desde la raíz de los respaldos de tesis con python3 oe3_plan/planificar.py."""
from pathlib import Path
import pandas as pd
import numpy as np
out=Path(__file__).resolve().parent
f='fondo/respaldo/Canastas_enero_junio_2026.xlsx'
r=pd.read_excel(f,sheet_name='Reglas')
prod=pd.read_excel(f,sheet_name='Productos').set_index('codigo')
pairs=[(23198,90530),(52002,90530),(60084,60093),(50953,59962)]
hist={year:pd.read_csv(f'fondo/respaldo/reglas_{year}.csv').set_index(['X','Y']) for year in [2023,2024]}
rows=[]
for x,y in pairs:
    rr=r[(r.X==x)&(r.Y==y)].iloc[0]
    for yr,h in hist.items():
        if (x,y) in h.index:
            a=h.loc[(x,y)]
            rows.append([yr,x,a.nombre_X,y,a.nombre_Y,a.juntos,a.soporte,a.confianza,a.lift])
    rows.append(['2026 S1',x,rr.nombre_X,y,rr.nombre_Y,rr.tickets_juntos,rr.soporte,rr.confianza,rr.lift])
rules=pd.DataFrame(rows,columns=['Período','X','Producto X','Y','Producto Y','Tickets conjuntos','Soporte','Confianza X a Y','Elevación'])
codes=list(dict.fromkeys(c for pair in pairs for c in pair))
wk=pd.read_csv('Tesis_limpieza/paneles/consulta/producto_semanal.csv.gz',sep=';')
weeks=pd.date_range('2024-01-01','2026-06-22',freq='W-MON')
wk=wk[wk.codigo.isin(codes)].pivot(index='codigo',columns='periodo',values='cantidad_10000').reindex(index=codes,columns=weeks.strftime('%Y-%m-%d')).fillna(0)/10000
# Cuatro ventanas consecutivas de 13 semanas; igual horizonte que el plan.
def prever(x,i):
    return np.stack([np.repeat(x[:,i-4:i].mean(1)[:,None],13,axis=1),np.repeat(x[:,i-13:i].mean(1)[:,None],13,axis=1),x[:,i-51:i-38]])
x=wk.to_numpy();end=x.shape[1];errors=[]
for i in range(end-53,end-1,13):errors.append(abs(prever(x,i)-x[:,i+1:i+14]).sum(axis=2))
err=sum(errors)/52
idx=err.argmin(axis=0)
names=['Media móvil 4 semanas','Media móvil 13 semanas','Misma semana año previo']
fc=prever(x,end)[idx,np.arange(len(codes))]
dates=pd.date_range('2026-07-06',periods=13,freq='W-MON')
rows=[]
for j,c in enumerate(codes):
    p=prod.loc[c]
    for i,date in enumerate(dates):
        rows.append([date.date(),c,p.nombre,p.unidad_medida,names[idx[j]],err[idx[j],j],fc[j,i]])
forecast=pd.DataFrame(rows,columns=['Lunes','Código','Producto','Unidad ERP','Método','Error absoluto medio','Demanda prevista'])
check=pd.DataFrame(err.T,index=codes,columns=names).rename_axis('Código').reset_index()
print(rules.to_string(index=False));print(forecast.head(1));print(forecast.groupby(['Código','Producto','Unidad ERP','Método']).agg({'Demanda prevista':['first','sum']}).to_string())
m=pd.read_csv('paso_2/resultados/base_producto_mes.csv.gz',sep=';',usecols=['codigo','periodo','importe_cent','tickets','categoria','sub_categoria','nombre'])
recent=m[m.periodo.between('2026-01','2026-06')].groupby('codigo').agg(venta_S1=('importe_cent','sum'),apariciones_S1=('tickets','sum'),meses_S1=('periodo','nunique'))
b=pd.read_csv('oe3/resultados/productos.csv.gz').set_index('codigo')
rev=b[b.dep.eq('INDUMENTARIA')&b.accion.eq('Candidato a salida')&~b.protegido].join(recent,how='inner')
rev=rev[rev.venta_S1.gt(0)&~rev.index.isin(prod.index[prod.asociado_A_lift_3.eq(True)])].copy()
rev['venta_S1']/=100
rev=rev[rev.nombre.str.contains(r'REMERA|PANTALON|CAMISA|BLUSA|VESTIDO|CAMPERA|SHORT|POLLERA',regex=True,na=False)]
rev=rev.sort_values(['apariciones_S1','venta_S1','codigo']).head(10)[['nombre','familia','venta','venta_futura','venta_S1','apariciones_S1','meses_S1']].reset_index()
print(rev.head(3).to_string(index=False))
agenda=prod.reset_index().copy()
agenda=agenda[agenda.codigo.ne(0)&agenda.venta_Gs.gt(0)].copy()
agenda['Básico identificado en 2024']=agenda.codigo.isin(b.index[b.estrategico])
agenda['Cupo departamental']=np.ceil(.2*agenda.groupby('categoria').codigo.transform('size'))
agenda['atencion']=np.select([agenda.codigo.isin(codes),agenda['Básico identificado en 2024']|agenda.asociado_A_lift_3,agenda.posicion_M0.le(agenda['Cupo departamental']),agenda.codigo.isin(rev.codigo)],['Piloto semanal','Resguardar disponibilidad','Control comercial semanal','Revisar stock y temporada'],default='Seguimiento mensual')
summary=agenda.groupby(['categoria','atencion']).agg(Artículos=('codigo','size'),Venta_Gs=('venta_Gs','sum')).reset_index()
print('Cohorte',len(agenda),agenda.categoria.nunique(),agenda.atencion.value_counts())
with pd.ExcelWriter(out/'Plan_operativo.xlsx',engine='xlsxwriter',date_format='dd/mm/yyyy') as w:
    calendario=pd.DataFrame([
        ['1–2','6 al 19 de julio','Gerencia, Compras y Sala','Validar códigos, unidades, plazos y básicos nuevos. Medir línea base.','Dos observaciones por par y día abierto. Registrar faltantes y merma.'],
        ['3–6','20 de julio al 16 de agosto','Frescos, Panadería, Fiambres y Lácteos','Exhibir verduras por tandas, coordinar pan y fiambre, controlar leche y pan.','Cotejo los lunes con compras. Cierre los viernes con tickets.'],
        ['7–10','17 de agosto al 13 de septiembre','Compras y responsables de sala','Ajustar frecuencia o tamaño de entrega según faltantes y merma.','Si disponibilidad <95 % dos semanas, identificar causa y asignar corrección.'],
        ['11–13','14 de septiembre al 4 de octubre','Gerencia y jefes de categoría','Decidir continuidad de cada acción y revisar remanentes de temporada.','Informar merma/venta, disponibilidad, confianza y error por código.']
    ],columns=['Semanas','Fechas de 2026','Responsable propuesto','Acción','Punto de control'])
    sheets={'Calendario':calendario,'Departamentos':summary,'Agenda por producto':agenda[['codigo','categoria','nombre','venta_Gs','tickets','posicion_M0','Básico identificado en 2024','asociado_A_lift_3','atencion']],'Canastas':rules,'Demanda semanal':forecast,'Prueba de pronósticos':check,'Revisión de prendas':rev}
    for name,frame in sheets.items():
        frame.to_excel(w,sheet_name=name,index=False)
        ws=w.sheets[name];ws.freeze_panes(1,2);ws.autofilter(0,0,len(frame),len(frame.columns)-1)
        if name=='Calendario':
            wrap=w.book.add_format({'text_wrap':True,'valign':'top'})
            for i in range(1,5):ws.set_row(i,62,wrap)
        for n,col in enumerate(frame):ws.set_column(n,n,min(42,max(len(col)+3,frame[col].astype(str).str.len().max()+2)))
    sht=w.book.add_worksheet('Reposición');headers=['Semana','Código','Producto','Demanda semana','Stock utilizable','Recepciones confirmadas','Reserva objetivo','Múltiplo de compra','Pedido sugerido','Unidad ERP','Venta real en cantidad','Error absoluto semanal']
    title=w.book.add_format({'bold':True,'bg_color':'#16645B','font_color':'white'});entry=w.book.add_format({'bg_color':'#FFF4D2','num_format':'0.00'});datefmt=w.book.add_format({'num_format':'dd/mm/yyyy'})
    sht.write_row(0,0,headers,title)
    for i,rw in forecast.iterrows():
        n=i+1;t=n+1;sht.write_datetime(n,0,rw.iloc[0],datefmt);sht.write_row(n,1,[rw.iloc[1],rw.iloc[2],rw.iloc[6]])
        for k in range(4,8):sht.write_blank(n,k,None,entry)
        sht.write_formula(n,8,f'=IF(OR(COUNT(E{t}:H{t})<4,H{t}<=0),"",ROUNDUP(MAX(0,D{t}+G{t}-E{t}-F{t})/H{t},0)*H{t})',None,'')
        sht.write(n,9,rw.iloc[3]);sht.write_blank(n,10,None,entry)
        sht.write_formula(n,11,f'=IF(ISNUMBER(K{t}),ABS(K{t}-D{t}),"")',None,'')
    sht.set_column(0,11,22);sht.set_column(2,2,34);sht.freeze_panes(1,3)
    pctfmt=w.book.add_format({'num_format':'0.0%'})
    sht=w.book.add_worksheet('Seguimiento');sht.write_row(0,0,['Semana','X','Y','Tickets con X','Tickets con X e Y','Confianza observada','Controles realizados','Ambos disponibles','Disponibilidad conjunta','Merma Gs.','Venta familia Gs.','Decisión y responsable','Merma / venta','Precio o promoción','Controles omitidos'],title)
    for i,d in enumerate(dates):
        for j,(a,b) in enumerate(pairs):
            n=1+i*len(pairs)+j;t=n+1;sht.write_datetime(n,0,d.date(),datefmt);sht.write_row(n,1,[a,b])
            for k in [3,4,6,7,9,10,11,13,14]:sht.write_blank(n,k,None,entry)
            for k,u,v in [(5,'E','D'),(8,'H','G'),(12,'J','K')]:sht.write_formula(n,k,f'=IF(OR(COUNT({u}{t},{v}{t})<2,{v}{t}<=0),"",{u}{t}/{v}{t})',pctfmt,'')
    sht.set_column(0,14,23);sht.freeze_panes(1,3)
