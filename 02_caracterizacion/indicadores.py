"""Construye paneles, controles, clasificación, estacionalidad y tablas de evidencia."""
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
from stl_semanal import calcular as calcular_stl

ORIGEN=pd.Timestamp('2018-12-31')
MESES=pd.period_range('2019-01',periods=90,freq='M').astype(str)
MEDIDAS=['cantidad_10000','importe_cent','tickets']
def escribir(df,path):
    df.to_csv(path,sep=';',decimal=',',encoding='utf-8-sig',float_format='%.8f')

def anual(agregados,nombre):
    return pd.concat([pd.read_csv(agregados/str(a)/f'{nombre}.tsv',sep='\t') for a in range(2019,2027)],ignore_index=True)

def panel(agregados,nombre):
    datos=anual(agregados,nombre)
    return datos.groupby(['codigo','periodo'],sort=True,as_index=False)[MEDIDAS].sum()

def guardar_panel(df,path):
    datos={}
    for c in df:
        a=df[c].to_numpy()
        if c in ('codigo','periodo','tickets'):a=a.astype(np.int32)
        # La separación por posición del byte mejora la compresión sin alterar los enteros.
        a=np.ascontiguousarray(a.astype(a.dtype.newbyteorder('<'),copy=False))
        datos[c]=a.view(np.uint8).reshape(len(a),a.dtype.itemsize).T.copy()
    np.savez_compressed(path,**datos)

def abrir_panel(path):
    with np.load(path,allow_pickle=False) as datos:
        return pd.DataFrame({c:np.ascontiguousarray(datos[c].T).view('<i'+str(datos[c].shape[0])).ravel() for c in datos})

def clasificar_abc(posicion,a,b):
    return np.select([posicion<=a,posicion<=b],['A','B'],default='C')

def clasificar_xyz(cv,x,y):
    return np.select([cv.isna(),cv<=x,cv<=y],['Sin clase','X','Y'],default='Z')

def sumar_36(ag,maestro,ev):
    sel=range(2023,2026)
    ss=pd.concat([pd.read_csv(ag/str(a)/'semanal.tsv',sep='\t') for a in sel]).groupby(['codigo','periodo'],as_index=False)[MEDIDAS].sum()
    ss=ss[ss.codigo!=0]
    n=anual(ag,'control').query('48<=mes<84').conciliadas.sum()
    ii=resumir(ss,n)
    orden=ii.sort_values('venta_Gs',ascending=False)
    fila_pareto=int(np.searchsorted(orden.venta_Gs.cumsum(),.8*orden.venta_Gs.sum())+1)
    salida=pd.DataFrame({'codigos':[len(ii)],'codigos_para_80':[fila_pareto],'porcentaje_codigos_para_80':[100*fila_pareto/len(ii)],
        'lider_frecuencia':[ii.frecuencia.idxmax()],'lider_venta':[ii.venta_Gs.idxmax()],'patron_mas_numeroso':[ii.patron.value_counts().idxmax()]},index=['2023-2025'])
    escribir(salida,ev/'verificacion_36_meses.csv')

def resumir(semanal,tickets):
    tot=semanal.groupby('codigo')[MEDIDAS].sum().rename(columns={'tickets':'frecuencia','importe_cent':'venta_Gs','cantidad_10000':'cantidad'})
    tot['venta_Gs']/=100;tot['cantidad']/=10000;tot['penetracion_pct']=100*tot.frecuencia/tickets
    s=semanal.loc[semanal.cantidad_10000>0,['codigo','periodo','cantidad_10000']].copy()
    s['q']=s.cantidad_10000/10000;s['cuadrado']=s.q**2;s['logq']=np.log1p(s.q);s['tlogq']=s.periodo*s.logq
    pos=s.groupby('codigo').agg(primera=('periodo','min'),ultima=('periodo','max'),semanas_con_venta=('periodo','count'),q=('q','sum'),q2=('cuadrado','sum'),logq=('logq','sum'),tlogq=('tlogq','sum'))
    d=tot.join(pos)
    n=d.ultima-d.primera+1;k=d.semanas_con_venta
    d['semanas_activas']=n;d['fraccion_semanas_con_venta']=k/n
    d['CV']=np.sqrt(((d.q2-d.q**2/n)/(n-1).where(n>1)).clip(lower=0))/(d.q/n)
    d['ADI']=(n-1)/(k-1).where(k>1)
    d['CV_pos_cuadrado']=((d.q2-d.q**2/k)/(k-1).where(k>1)).clip(lower=0)/(d.q/k)**2
    d['pendiente_log_semanal']=(d.tlogq-(d.primera+d.ultima)/2*d.logq)/(n*(n*n-1)/12).where(n>1)
    d['XYZ']=clasificar_xyz(d.CV,.5,1)
    cv2=d.CV_pos_cuadrado
    d['patron']=np.select([d.ADI.isna(),(d.ADI<=1.32)&(cv2<=.49),d.ADI<=1.32,cv2<=.49],['Sin clase','Suave','Errático','Intermitente'],default='Irregular')
    return d.drop(columns=['q','q2','logq','tlogq'])

def indices(datos,maestro,niveles,ev):
    m=datos.loc[(datos.codigo!=0)&(datos.periodo<84)].join(maestro[niveles],on='codigo')
    m[niveles]=m[niveles].fillna('Sin ficha')
    por_mes=m.groupby(niveles+['periodo']).importe_cent.sum().unstack(fill_value=0).reindex(columns=range(84),fill_value=0)/100
    prom=pd.DataFrame({k+1:por_mes.iloc[:,k::12].mean(axis=1) for k in range(12)})
    ix=prom.div(prom.mean(axis=1),axis=0);ix.columns=['mes_'+str(i).zfill(2) for i in ix]
    escribir(ix,ev/('indices_'+niveles[-1]+'.csv'))
    delta=prom[12]-prom.loc[:,1:11].mean(axis=1)
    diciembre=pd.DataFrame({'diciembre_promedio_Gs':prom[12],'enero_noviembre_promedio_Gs':prom.loc[:,1:11].mean(axis=1),
          'exceso_diciembre_Gs':delta,'aporte_al_exceso_pct':delta/delta.sum()*100,'mes_mayor':prom.idxmax(axis=1)})
    escribir(diciembre.sort_values('exceso_diciembre_Gs',ascending=False),ev/('diciembre_'+niveles[-1]+'.csv'))
    if len(niveles)==1:
        por_mes.columns=MESES[:84];escribir(por_mes,ev/'ventas_departamento_2019_2025.csv')

def ejecutar(ag,maestro_path,raiz):
    ev=raiz/'evidencia';pp=raiz/'paneles'
    ev.mkdir(exist_ok=True,parents=True);pp.mkdir(exist_ok=True)
    s=panel(ag,'semanal');m=panel(ag,'mensual')
    guardar_panel(s,pp/'producto_semanal.npz');guardar_panel(m,pp/'producto_mensual.npz')
    for datos,nombre in ((s,'semanal'),(m,'mensual')):
        pd.testing.assert_frame_equal(datos,abrir_panel(pp/f'producto_{nombre}.npz'),check_dtype=False)
    c=anual(ag,'control').sort_values('mes').set_index('mes');c.index=MESES[c.index]
    c.index.name='mes'
    c['registrado_Gs']=c.pop('importe_reg_cent')/100;c['conciliado_Gs']=c.pop('conciliado_cent')/100
    c['codigo_0_Gs']=m[m.codigo==0].groupby('periodo').importe_cent.sum().reindex(range(90),fill_value=0).values/100
    c['sin_0_Gs']=c.conciliado_Gs-c.codigo_0_Gs
    c['brecha_interna_pct']=100*(1-c.conciliado_Gs/c.registrado_Gs)
    c['ticket_promedio_Gs']=c.registrado_Gs/c.registradas
    np.testing.assert_array_equal(m.groupby('periodo').importe_cent.sum().values,c.conciliado_Gs.values*100)
    np.testing.assert_array_equal(s.groupby('codigo')[MEDIDAS].sum(),m.groupby('codigo')[MEDIDAS].sum())
    escribir(c,ev/'control_mensual.csv')
    anios=range(2019,2027)
    clave_huerfana=set()
    por_anio={}
    for a in anios:
        path=ag/str(a)/'huerfanas.tsv'
        arr=dict(linea.rstrip().split('\t') for linea in path.open())
        por_anio[a]=arr;clave_huerfana.update(arr)
    con_cab=set()
    for a in anios:
        with (ag/str(a)/'claves.txt').open() as f:
            con_cab.update(k for line in f if (k:=line.rstrip()) in clave_huerfana)
    calidad=anual(ag,'lectura');calidad.index=pd.Index(anios,name='año')
    calidad['lineas_sin_cabecera_anual']=[sum(map(int,por_anio[a].values())) for a in anios]
    calidad['id_sin_cabecera_anual']=[len(por_anio[a]) for a in anios]
    calidad['id_con_cabecera_en_otro_año']=[len(set(por_anio[a])&con_cab) for a in anios]
    escribir(calidad,ev/'lectura_y_claves.csv')
    maestro=pd.read_csv(maestro_path,dtype={'codigo_interno':int},keep_default_na=False,usecols=['codigo_interno','nombre','categoria','sub_categoria','unidad_medida']).rename(columns={'codigo_interno':'codigo','categoria':'departamento','sub_categoria':'familia'}).set_index('codigo')
    for col in maestro:maestro[col]=maestro[col].str.strip()
    indices(m,maestro,['departamento'],ev);indices(m,maestro,['departamento','familia'],ev)
    sumar_36(ag,maestro,ev)
    d=resumir(s[s.codigo!=0],c.conciliadas.sum()).join(maestro,how='left')
    d['ficha_en_maestro']=d.index.isin(maestro.index)
    d[['departamento','familia','nombre','unidad_medida']]=d[['departamento','familia','nombre','unidad_medida']].fillna('Sin ficha')
    for col,desde,hasta in (('anterior_Gs',66,77),('reciente_Gs',78,89)):
        d[col]=m[m.periodo.between(desde,hasta)].groupby('codigo').importe_cent.sum().div(100).reindex(d.index,fill_value=0)
    d['crecimiento_12_meses_pct']=100*(d.reciente_Gs/d.anterior_Gs.where(d.anterior_Gs>0)-1)
    d=d.sort_index().sort_values('venta_Gs',ascending=False,kind='stable')
    d['aporte_pct']=100*d.venta_Gs/d.venta_Gs.sum();d['acumulado_pct']=100*d.venta_Gs.cumsum()/d.venta_Gs.sum()
    d['ABC']=clasificar_abc(d.acumulado_pct,80,95)
    g=d.groupby('departamento');rel=100*g.venta_Gs.cumsum()/g.venta_Gs.transform('sum')
    d['ABC_departamento']=clasificar_abc(rel,80,95)
    sensibilidad=[]
    for dept,sub in [('Tienda',d),*list(g)]:
        pos=100*sub.venta_Gs.cumsum()/sub.venta_Gs.sum()
        for modo,xx,yy in [('ABC',80,95),('ABC',75,95),('ABC',70,90),('XYZ',.5,1),('XYZ',.4,.9),('XYZ',.6,1.1)]:
            base=clasificar_abc(pos,80,95) if modo=='ABC' else sub.XYZ.to_numpy()
            alt=clasificar_abc(pos,xx,yy) if modo=='ABC' else clasificar_xyz(sub.CV,xx,yy)
            sensibilidad.append((dept,modo,xx,yy,int((base!=alt).sum()),len(sub),100*np.mean(base!=alt)))
    escribir(pd.DataFrame(sensibilidad,columns=['grupo','clasificacion','corte_1','corte_2','cambian','codigos','cambian_pct']).set_index('grupo'),ev/'sensibilidad.csv')
    pareto=[]
    for dept,sub in [('Tienda',d),*list(g)]:
        k=int(np.searchsorted(sub.venta_Gs.cumsum(),.8*sub.venta_Gs.sum())+1)
        pareto.append((dept,len(sub),k,100*k/len(sub)))
    escribir(pd.DataFrame(pareto,columns=['departamento','codigos','para_80','porcentaje']).set_index('departamento'),ev/'pareto_departamentos.csv')
    print('Calculando STL',flush=True)
    stl=calcular_stl(s,d);d=d.join(stl)
    for campo in ['patron','XYZ']:
        for local,abc in [(False,'ABC'),(True,'ABC_departamento')]:
            tab=d.groupby((['departamento'] if local else [])+[abc,campo]).agg(codigos=('venta_Gs','size'),venta_Gs=('venta_Gs','sum'))
            escribir(tab,ev/f'{abc}_{campo}.csv')
    metricas=['venta_Gs','cantidad','frecuencia','penetracion_pct','fraccion_semanas_con_venta','crecimiento_12_meses_pct','pendiente_log_semanal','CV']
    correl=[]
    for dept,v in [('Tienda',d),*list(d.groupby('departamento'))]:
        corr=v[metricas].corr(method='spearman')
        for i,x in enumerate(metricas):
            for j,y in enumerate(metricas[:i]):correl.append((dept,x,y,corr.iloc[i,j],len(v[[x,y]].dropna())))
    escribir(pd.DataFrame(correl,columns=['departamento','indicador_1','indicador_2','rho','pares']).set_index('departamento'),ev/'correlaciones.csv')
    d['primera_semana']=(ORIGEN+pd.to_timedelta(d.primera*7,unit='D')).dt.strftime('%Y-%m-%d')
    d['ultima_semana']=(ORIGEN+pd.to_timedelta(d.ultima*7,unit='D')).dt.strftime('%Y-%m-%d')
    escribir(d.drop(columns=['primera','ultima']),ev/'indicadores_producto.csv')
    print('Listo',len(d),len(stl),c.conciliadas.sum(),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for c in ['agregados','maestro_limpio','salida']:p.add_argument(c,type=Path)
    a=p.parse_args();ejecutar(a.agregados,a.maestro_limpio,a.salida)
