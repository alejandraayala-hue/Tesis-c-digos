from pathlib import Path
import pandas as pd
from ejecutar import ejecutar
from canastas import reglas
from prioridad import comparar
raiz = Path.cwd()
ejecutar("demo", raiz / "salidas/demo")

pd.read_csv("salidas/demo/reglas.csv").head()

pd.read_csv("salidas/demo/metricas_por_categoria.csv").round(3)

usar_datos_reales = False
if usar_datos_reales:
    ejecutar("canastas", raiz / "salidas/canastas", ventas=raiz / "datos/Ventas_2019_2021.zip", inicio=2019)

if usar_datos_reales:
    ejecutar("modelos", raiz / "salidas/modelos", panel=raiz / "datos/producto_mes.csv", inicio=2019)
