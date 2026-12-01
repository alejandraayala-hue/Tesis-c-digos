from pathlib import Path
import argparse
import numpy as np
import pandas as pd

def leer_anio(ruta):
    columnas = ['codigo','semana','cantidad','importe','tickets']
    datos = pd.read_csv(ruta, sep='\t', names=columnas, dtype={'codigo': str})
    datos['cantidad'] /= 10000
    datos['importe'] /= 100
    datos['cantidad2'] = datos.cantidad ** 2
    a = datos.groupby('codigo').agg(venta=('importe','sum'), frecuencia=('tickets','sum'), cantidad=('cantidad','sum'), cuadrados=('cantidad2','sum'), primera=('semana','min'), ultima=('semana','max'))
    semanas = a.ultima - a.primera + 1
    media = a.cantidad / semanas
    a['cv'] = np.sqrt(((a.cuadrados - a.cantidad * media) / (semanas - 1)).clip(lower=0)) / media.where(media > 0)
    return a

def evaluar(antes, despues, catalogo, periodo):
    t=antes.join(catalogo,how='inner')
    t.index.name='codigo'
    t=t[(t.index!='0') & (t.venta>0)].copy()
    t=t.sort_values(['categoria','venta','codigo'],ascending=[True,False,True])
    grupo=t.groupby('categoria')
    fraccion=grupo.venta.cumsum()/grupo.venta.transform('sum')
    abc=np.select([fraccion<=.8,fraccion<=.95],[2,1],default=0)
    xyz=np.select([t.cv<=.5,t.cv<=1,t.cv.notna()],[3,2,1],default=0)
    # Sin CV: último lugar dentro de su propia clase ABC.
    t['prioridad']=4*abc+xyz
    t[['venta_futura','tickets_futuros']]=despues[['venta','frecuencia']].reindex(t.index).fillna(0)
    t['contribucion']=(grupo.venta_futura.rank(pct=True)+grupo.tickets_futuros.rank(pct=True))/2
    t['cupo']=np.ceil(grupo.venta.transform('size')*.20).astype(int)
    def seleccion(cols):
        orden=t.sort_values(['categoria',*cols,'codigo'],ascending=[True,*([False]*len(cols)),True])
        return orden.groupby('categoria').cumcount()<orden.cupo
    mejor=seleccion(['contribucion','venta_futura'])
    # Si un departamento pequeño no tiene movimiento futuro, no se considera un acierto.
    t['objetivo']=mejor.reindex(t.index) & (t.tickets_futuros>0)
    filas=[]
    for nombre,cols in [('M0',['venta']),('M1',['prioridad','venta'])]:
        sel=seleccion(cols).reindex(t.index)
        t[nombre]=sel
        filas.append([periodo,nombre,len(t),len(grupo),sum(sel),sum(sel&t.objetivo),100*(sel&t.objetivo).sum()/sel.sum(),100*t.loc[sel,'venta_futura'].sum()/t.venta_futura.sum(),t.cv.isna().sum()])
    return filas,t

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('panel',type=Path,help='Carpeta con los TSV semanales de 2023, 2024 y 2025')
    p.add_argument('maestro',type=Path)
    p.add_argument('salida',type=Path)
    args=p.parse_args()
    catalogo=pd.read_csv(args.maestro,usecols=['codigo_interno','categoria','nombre'],dtype=str).set_index('codigo_interno')
    catalogo.categoria=catalogo.categoria.fillna('SIN CATEGORIA')
    anios={y:leer_anio(args.panel/f'{y}.tsv') for y in (2023,2024,2025)}
    filas=[]
    for y in (2023,2024):
        resumen,detalle=evaluar(anios[y],anios[y+1],catalogo,f'{y}-{y+1}')
        filas.extend(resumen)
        detalle[['categoria','nombre','venta','cv','venta_futura','tickets_futuros','objetivo','M0','M1']].to_csv(args.salida/f'detalle_{y}_{y+1}.csv',index_label='codigo',sep=';',decimal=',')
    res=pd.DataFrame(filas,columns=['ventana','modelo','elegibles','departamentos','seleccionados','aciertos','precision_pct','cobertura_venta_pct','sin_cv'])
    res.to_csv(args.salida/'comparacion.csv',index=False,sep=';',decimal=',')
    print(res.to_string(index=False))
