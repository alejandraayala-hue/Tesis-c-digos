"""Comparación técnica inicial: venta histórica, regresión logística y bosque."""
import math
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import f1_score

VARIABLES = ["venta","tickets","meses","penetracion","rango_venta","rango_tickets"]
def anual(panel, anio):
    df = panel[panel.mes.str.startswith(str(anio)+"-")].copy()
    esperados = {f"{anio}-{i:02}" for i in range(1,13)}
    if set(df.mes) != esperados:
        raise ValueError(f"{anio} requiere los 12 meses con observaciones")
    if df.duplicated(["codigo","mes"]).any():
        raise ValueError("Código y mes repetidos. Revisá la unión de paneles.")
    df["categoria"] = df.categoria.fillna("SIN CATEGORÍA")
    if df.groupby("codigo").categoria.nunique().max()>1:
        raise ValueError("Un código cambia de categoría en el año")
    tabla = df.groupby(["categoria","codigo"],as_index=False).agg(
        venta=("venta_Gs","sum"),tickets=("tickets_producto","sum"),meses=("mes","nunique"))
    total_tickets = df.groupby("mes").tickets_mes.first().sum()
    tabla["penetracion"] = tabla.tickets / total_tickets
    for v in ["venta","tickets"]:
        tabla["rango_"+v] = tabla.groupby("categoria")[v].rank(pct=True)
    tabla["contribucion"] = (tabla.rango_venta + tabla.rango_tickets)/2
    percentil = tabla.groupby("categoria").contribucion.rank(pct=True)
    tabla["clase"] = np.select([percentil>2/3,percentil>1/3],["Alta","Media"],default="Baja")
    return tabla

def alinear(actual, futuro):
    # La categoría es la del maestro común. Solo se prioriza el surtido ya observado.
    columnas = ["codigo","categoria","venta","contribucion","clase"]
    objetivo = futuro[columnas].rename(columns={v:v+"_futura" for v in columnas[2:]})
    t = actual.merge(objetivo,on=["codigo","categoria"],how="left",validate="one_to_one")
    t["ausente_en_objetivo"] = t.clase_futura.isna()
    t["clase_futura"] = t.clase_futura.fillna("Baja")
    t[["venta_futura","contribucion_futura"]] = t[["venta_futura","contribucion_futura"]].fillna(0)
    return t

def comparar(panel, inicio=2019, arboles=500):
    b1,b2,b3 = [anual(panel,a) for a in range(inicio,inicio+3)]
    train,test = alinear(b1,b2),alinear(b2,b3)
    if set(train.clase_futura)!={"Alta","Media","Baja"}:
        raise ValueError("El entrenamiento necesita ejemplos de las tres clases")
    modelos = {"Logistica":make_pipeline(StandardScaler(),LogisticRegression(max_iter=1500)),
               "RandomForest":RandomForestClassifier(n_estimators=arboles,min_samples_leaf=5,
                                                      random_state=42,n_jobs=-1)}
    test["M0_ventas"] = test.venta
    for nombre,modelo in modelos.items():
        modelo.fit(train[VARIABLES],train.clase_futura)
        test[nombre] = modelo.predict_proba(test[VARIABLES])[:,list(modelo.classes_).index("Alta")]
        test[nombre+"_clase"] = modelo.predict(test[VARIABLES])
    ventas_totales = b3.groupby("categoria").venta.sum()
    ideales = b3.sort_values("venta",ascending=False).groupby("categoria").venta.apply(list)
    resultados = []
    for dep,g in test.groupby("categoria"):
        k = max(1,math.ceil(0.2*len(g)))
        descuento = 1/np.log2(np.arange(k)+2)
        mejor = np.zeros(k)
        if dep in ideales:
            importes = ideales[dep][:k]
            mejor[:len(importes)] = importes
        for nombre in ["M0_ventas",*modelos]:
            orden = g.sort_values([nombre,"codigo"],ascending=[False,True])
            ventas = orden.venta_futura.iloc[:k].to_numpy()
            den = ventas_totales.get(dep,0)
            rho = spearmanr(g[nombre],g.contribucion_futura).statistic if min(g[nombre].nunique(),g.contribucion_futura.nunique())>1 else np.nan
            f1 = f1_score(g.clase_futura,g[nombre+"_clase"],labels=["Alta","Media","Baja"],average="macro",zero_division=0) if nombre in modelos else np.nan
            resultados.append([dep,nombre,len(g),k,rho,ventas@descuento/(mejor@descuento) if mejor@descuento>0 else np.nan,
                               ventas.sum()/den if den>0 else np.nan,f1])
    metricas=pd.DataFrame(resultados,columns=["categoria","modelo","candidatos","k","spearman","ndcg_20","venta_capturada_20","f1_macro"])
    return metricas,test
