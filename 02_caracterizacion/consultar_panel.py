"""Exporta la serie temporal de un producto con ceros entre primera y última aparición."""
import argparse
from pathlib import Path
import pandas as pd
from indicadores import ORIGEN, MESES, MEDIDAS, abrir_panel, escribir
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('panel',type=Path,help='producto_mensual.npz o producto_semanal.npz')
    p.add_argument('codigo',type=int)
    p.add_argument('salida',type=Path)
    a=p.parse_args()
    df=abrir_panel(a.panel)
    serie=df.loc[df.codigo==a.codigo].set_index('periodo')[MEDIDAS]
    if serie.empty:p.error('El producto no tiene movimiento en el panel')
    serie=serie.reindex(range(serie.index.min(),serie.index.max()+1),fill_value=0)
    if a.panel.name=='producto_semanal.npz':serie.index=(ORIGEN+pd.to_timedelta(serie.index*7,unit='D')).strftime('%Y-%m-%d')
    elif a.panel.name=='producto_mensual.npz':serie.index=MESES[serie.index]
    else:p.error('Conserve el nombre original del panel para distinguir la escala temporal')
    serie.index.name='periodo'
    serie['cantidad']=serie.cantidad_10000/10000
    serie['importe_Gs']=serie.importe_cent/100
    escribir(serie[['cantidad','importe_Gs','tickets']],a.salida)
