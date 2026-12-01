from pathlib import Path
import argparse
import csv
import pandas as pd
from canastas import leer_canastas,reglas
from prioridad import comparar

ROOT=Path(__file__).resolve().parent
def guardar_reglas(cestas,dest):
    filas=reglas(cestas)
    if filas!=reglas(cestas,"fpgrowth"):
        raise RuntimeError("Los dos algoritmos discrepan")
    with (dest/"reglas.csv").open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.writer(f);w.writerow(["antecedente","consecuente","tickets_juntos","tickets_muestra","soporte","confianza","lift"]);w.writerows(filas)
    return len(filas)

def ejecutar(modo,dest,ventas=None,panel=None,inicio=2019,muestra=250,arboles=500):
    dest=Path(dest);dest.mkdir(parents=True,exist_ok=True)
    if modo in ("demo","canastas"):
        if modo=="demo":
            with (ROOT/"ejemplo/canastas.csv").open() as f:
                cestas=[set(r["productos"].split("|")) for r in csv.DictReader(f)]
        else:
            cestas,control=leer_canastas(ventas,inicio,muestra)
            pd.DataFrame(control,columns=["mes","disponibles","muestreados"]).to_csv(dest/"muestra.csv",index=False)
        print(len(cestas),"tickets;",guardar_reglas(cestas,dest),"reglas comunes a Apriori y FP-Growth.")
    if modo in ("demo","modelos"):
        path=ROOT/"ejemplo/producto_mes.csv" if modo=="demo" else panel
        df=pd.read_csv(path,dtype={"codigo":str,"mes":str})
        metricas,puntajes=comparar(df,inicio,arboles)
        metricas.to_csv(dest/"metricas_por_categoria.csv",index=False)
        puntajes.to_csv(dest/"prioridad_por_producto.csv",index=False)
        print("Comparación guardada en",dest)
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("modo",choices=["demo","canastas","modelos"])
    p.add_argument("--ventas",type=Path,default=ROOT/"datos/Ventas_2019_2021.zip")
    p.add_argument("--panel",type=Path,default=ROOT/"datos/producto_mes.csv")
    p.add_argument("--inicio",type=int,default=2019)
    p.add_argument("--por-mes",type=int,default=250,help="0 incluye todos los tickets")
    p.add_argument("--arboles",type=int,default=500)
    p.add_argument("--salida",type=Path)
    a=p.parse_args()
    ejecutar(a.modo,a.salida or ROOT/"salidas"/a.modo,a.ventas,a.panel,a.inicio,a.por_mes or None,a.arboles)
