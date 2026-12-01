"""Genera M0 para cada año y departamento usando el panel del paso 2."""
from pathlib import Path
import pandas as pd

salida=Path(__file__).resolve().parent
base=pd.read_csv("paso_2/resultados/base_producto_mes.csv.gz",sep=";",dtype={"codigo":str},keep_default_na=False)
base["anio"]=base.periodo.str[:4]
categoria=base.categoria.str.strip().str.upper()
base["grupo"]="Elegible"
base.loc[categoria.isin(["","NO DEFINIDO","SIN DEFINIR","SIN FICHA"]),"grupo"]="Departamento pendiente"
base.loc[base.estado_ficha.eq("Sin ficha"),"grupo"]="Sin ficha"
base.loc[base.codigo.eq("0"),"grupo"]="Código 0"
control=base.groupby(["anio","grupo"]).importe_cent.sum().unstack(fill_value=0)
control["Total conciliado"]=control.sum(axis=1)
assert control["Total conciliado"].sum()==base.importe_cent.sum()
(control/100).to_csv(salida/"control_anual_Gs.csv",sep=";",decimal=",",encoding="utf-8-sig")
claves=["anio","categoria","codigo","nombre","unidad_medida"]
r=base[base.grupo.eq("Elegible")].groupby(claves,as_index=False).agg(
    importe_cent=("importe_cent","sum"),cantidad_10000=("cantidad_10000","sum"),tickets=("tickets","sum"))
assert r.groupby("anio").importe_cent.sum().eq(control["Elegible"]).all()
r=r.sort_values(["anio","categoria","importe_cent","codigo"],ascending=[True,True,False,True])
r["posicion_M0"]=r.groupby(["anio","categoria"]).cumcount()+1
r["venta_Gs"]=r.pop("importe_cent")/100
r["cantidad"]=r.pop("cantidad_10000")/10000
r.to_csv(salida/"ranking_M0.csv.gz",index=False,sep=";",decimal=",")
r[(r.anio=="2025") & (r.posicion_M0<=10)].to_excel(salida/"Primeros_10_por_departamento_2025.xlsx",index=False)
print(control)
