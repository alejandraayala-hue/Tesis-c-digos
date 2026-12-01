from pathlib import Path
import pandas as pd
import numpy as np
q=Path(__file__).resolve().parent
out=q.parent/'overleaf'
def fmt(x,n=2):return f'{x:.{n}f}'.replace('.',',')
def ms(x):return f'{int(x):,}'.replace(',','.')
def tex(n,s): (out/(n+'.tex')).write_text(s,encoding='utf8')
nombres={'M0':'M0: venta','M1':'M1: ABC--XYZ','M2_EQ':'M2: pesos iguales','M3_KM_EQ':'M3: k-medias','M3_FCM_EQ':'M3: c-medias difuso','M4_LR':'M4: logística (6)','LR12':'M4: logística (12)','RF12':'M4: bosque (12)','HGB12':'M4: histogramas (12)','LGB12':'M4: LightGBM (12)'}
r=pd.read_csv(q/'comparacion.csv').set_index('modelo')
texto=r'''\begin{table}[htbp]\centering\small
\caption{Prioridad asignada al cierre de 2024 y desempeño observado en 2025.}\label{tab:oe2-resultados}
\begin{tabular}{lrrrr}\toprule
Modelo & Precisión (\%) & Captura (\%) & NDCG@20\% & Spearman\\\midrule
'''
for nm,row in r.iterrows():
    texto+=' & '.join([nombres[nm],fmt(100*row.precision),fmt(100*row.captura),fmt(row.ndcg,3),fmt(row.spearman,3)])+r'\\'+'\n'
tex('oe2_tabla_rank',texto+r'''\bottomrule\end{tabular}\par\smallskip
\footnotesize Fuente: elaboración propia con los archivos de caja. Entre paréntesis se indica el número de entradas del clasificador.
\end{table}''')
tests=pd.read_csv(q/'contrastes.csv')
pasan=tests.groupby('modelo').supera.sum()
stab=pd.read_csv(q/'estabilidad.csv').groupby('modelo').tau.mean()
cand=r.loc[pasan[pasan>=2].index].sort_values('ndcg',ascending=False)
winner='M0' if cand.empty else cand.index[0]
if len(cand)>1 and stab[winner]<stab[cand.index[1]]-.1:winner=cand.index[1]
if len(cand)>1:print('Revisar comparación entre finalistas',cand.index.tolist())
pr=r.precision.idxmax()
lig=pd.read_csv(q/'clasificacion_lightgbm.csv').iloc[0]
rf=pd.read_csv(q/'clasificacion.csv').set_index('modelo').loc['RF12']
imp=pd.read_csv(q/'shap_lightgbm.csv',index_col=0).index[:2].tolist() if (q/'shap_lightgbm.csv').exists() else []
names={'antiguedad':'la antigüedad observada','meses_mov':'los meses con movimiento','z_frecuencia':'la frecuencia en tickets','z_venta':'la venta','dep_freq':'la frecuencia del departamento en el catálogo elegible','familia_freq':'la frecuencia de la familia en el catálogo elegible','precio':'el precio medio','cambio_precio':'el cambio de precio','z_crecimiento':'el crecimiento','z_estabilidad':'la estabilidad','z_tendencia':'la tendencia','z_unidades':'las unidades'}
res=r.loc['M0']
texto=f"""El ranking por venta concentró el {fmt(100*res.captura)}\\,\\% de la facturación futura de los candidatos. El intervalo bootstrap del 95\\,\\% para esa captura fue de 79,85 a 84,20\\,\\%. El mismo cupo representó el {fmt(100*res.captura_total)}\\,\\% de toda la venta conciliada de 2025 al incluir en el denominador los nuevos códigos, los productos sin departamento y el código 0. La mayor precisión correspondió a {nombres[pr]}: {ms(r.loc[pr,'aciertos'])} aciertos frente a {ms(res.aciertos)} para M0. El bosque obtuvo un F1 macro de {fmt(rf.F1_2025,3)} y LightGBM de {fmt(lig.F1,3)} en 2025. Las contribuciones TreeSHAP de LightGBM \\cite{{oe2lundberg2020}} permiten descomponer el margen de prioridad alta en aportes de sus variables.

Se compararon los modelos por departamento mediante la prueba de Friedman y, cuando resultó significativa, mediante Wilcoxon unilateral frente a M0 con corrección de Holm \\cite{{oe2demsar2006}}. Se calcularon intervalos percentiles del 95\\,\\% con 1.000 remuestreos estratificados de productos y se evaluó la estabilidad del orden en códigos comunes a 2023 y 2024 mediante $\\tau$ de Kendall. """
if cand.empty:texto+="Ninguna alternativa superó significativamente a M0 en dos de las tres métricas principales. Bajo la regla metodológica de la tesis se conserva M0 como referencia para el surtido evaluable."
else:texto+=f"La regla de dos mejoras significativas admitió {len(cand)} alternativas. La primera opción por NDCG y estabilidad fue {nombres[winner]}."
if imp: texto+=f' Las mayores contribuciones absolutas medias en LightGBM correspondieron a {names[imp[0]]} y {names[imp[1]]}.'
tex('oe2_seleccion',texto)
f=pd.read_csv(q/'demanda.csv').query("nivel=='Producto'").sort_values('MASE_mediana').groupby(['patron','origen']).first().reset_index()
texto=r'''\begin{table}[htbp]\centering\small
\caption{Pronóstico por producto: menor MASE mediano por patrón y origen.}\label{tab:oe2-demanda}
\begin{tabular}{llrr}\toprule
Patrón & Método & Julio 2023 & Octubre 2023\\\midrule
'''
for pat,g in f.groupby('patron'):
    assert g.modelo.nunique()==1
    texto+=f"{pat} & {g.modelo.iloc[0]} & {fmt(g.MASE_mediana.iloc[0],3)} & {fmt(g.MASE_mediana.iloc[1],3)}"+r'\\'+'\n'
tex('oe2_tabla_demanda',texto+r'''\bottomrule\end{tabular}\par\smallskip\footnotesize Fuente: elaboración propia. Los valores menores indican menor error escalado.
\end{table}''')
pred=pd.read_csv(q/'pronosticos_por_producto.csv.gz')
tex('oe2_aplicacion',f"Como aplicación retrospectiva se generaron trece pronósticos semanales por producto desde el 5 de enero de 2026 para {ms(pred.modelo.notna().sum())} de los {ms(len(pred))} productos del cupo M0 de 2025. Los {ms(pred.modelo.isna().sum())} restantes carecían de historia positiva suficiente para asignarles un patrón con la regla adoptada. Cada estimación se expresa en la unidad del artículo.")
print('Selección',winner)
