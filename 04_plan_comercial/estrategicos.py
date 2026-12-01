"""Construye el resguardo comercial con información disponible al cierre de 2024."""
from pathlib import Path
import pandas as pd
out=Path(__file__).resolve().parent
b=pd.read_csv('fondo/respaldo/matriz_prueba.csv.gz',sep=';',decimal=',',dtype={'codigo':str})
f=b.familia.fillna('');n=b.nombre.str.upper().fillna('')
com=b.dep.isin(['ALIMENTOS','BEBIDAS','LACTEOS','LECHE GRANJA','PANADERIA','PANES Y CIA','VERDURAS','GRANJA','VERDULERIA Y FRUTERIA','CARNICERIA','FRUTAS','OFERTA','NO DEFINIDOS'])
rules={
'Agua de bebida':f.eq('AGUA') | (com & n.str.match(r'AGUA (?:MINERAL|POTABLE|DE MESA|SIN GAS|CON GAS)')),
'Pan de consumo':(com & (f.isin(['PAN GRANEL','PANIFICADOS'])|n.str.match(r'PAN\b|GALLETA CUARTEL'))),
'Leche':(com & (f.eq('LECHE')|n.str.match(r'LECHE\b'))),
'Aceite comestible':(com & n.str.match(r'ACEITE\b') & ~n.str.contains('MOTOR|LUBRIC|CORPORAL|CAPILAR')),
'Verduras':b.dep.eq('VERDURAS')|f.eq('VERDURAS')|(b.dep.eq('VERDULERIA Y FRUTERIA') & n.str.contains(r'TOMATE|CEBOLLA|PAPA|MANDIOCA|ZANAHORIA|LOCOTE|LECHUGA')),
'Básicos de despensa':com & (f.isin(['ARROZ','HARINA','FIDEOS','HUEVO','AZUCAR','GRANOS, CEREALES Y LEGUMBRES'])|n.str.match(r'SAL (?:FINA|GRUESA|YODADA)')),
'Alimento fresco de compra frecuente':b.dep.isin(['CARNICERIA','FRUTAS','GRANJA','VERDULERIA Y FRUTERIA']) & b.frecuencia.ge(b.groupby('dep').frecuencia.transform('median'))}
b['criterio']=''
for motivo,mask in rules.items():b.loc[mask & b.criterio.eq(''),'criterio']=motivo
b.loc[b.criterio.ne(''),['codigo','nombre','dep','familia','criterio']].to_csv(out/'estrategicos.csv',index=False)
