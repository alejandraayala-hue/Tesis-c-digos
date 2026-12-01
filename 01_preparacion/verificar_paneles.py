"""Verifica ambos paneles y opcionalmente exporta sus filas observadas a CSV."""
import argparse
import csv
import gzip
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
MEDIDAS=["cantidad_10000","importe_cent","tickets"]


def panel(nombre):
    with np.load(ROOT/"paneles"/f"producto_{nombre}.npz",allow_pickle=False) as archivo:
        columnas={}
        for c in ("codigo","periodo",*MEDIDAS):
            a=archivo[c]
            columnas[c]=np.ascontiguousarray(a.T).view("<i"+str(a.shape[0])).ravel()
        return pd.DataFrame(columnas)


def dinero(x):
    return int(Decimal(x.replace(",","."))*100)


def comprobar(condicion, mensaje):
    if not condicion:
        raise ValueError(mensaje)


def main(exportar):
    with (ROOT/"controles/control_mensual.csv").open(encoding="utf-8-sig") as f:
        control=list(csv.DictReader(f,delimiter=";"))
    with (ROOT/"referencia/Ventas_mensuales_2019_2026.csv").open(encoding="utf-8-sig") as f:
        referencia={r["Mes"]:r for r in csv.DictReader(f,delimiter=";")}
    meses=pd.period_range("2019-01","2026-06",freq="M").astype(str).tolist()
    comprobar([r["mes"] for r in control]==meses and set(referencia)==set(meses),"Cobertura mensual distinta")
    resumen=None
    for escala in ("mensual","semanal"):
        df=panel(escala)
        comprobar(not df.duplicated(["codigo","periodo"]).any(),"Producto y período repetidos")
        comprobar((df.tickets>0).all(),"Frecuencia inválida")
        totales=df.groupby("codigo")[MEDIDAS].sum().sort_index()
        if escala=="mensual":
            ventas=df.groupby("periodo").importe_cent.sum().to_dict()
            comprobar(set(ventas)==set(range(len(meses))),"Meses de panel inesperados")
            for i,r in enumerate(control):
                mes=r["mes"]
                ref=referencia[mes]
                comprobar(dinero(r["conciliado_Gs"])==ventas[i],f"Descuadre del panel en {mes}")
                comprobar(int(ref["Facturas registradas"])==int(r["registradas"]) and
                          dinero(ref["Importe registrado (Gs)"])==dinero(r["registrado_Gs"]),
                          f"Descuadre con el resumen registrado en {mes}")
                comprobar(int(r["registradas"])==sum(int(r[k]) for k in
                          ("conciliadas","lectura","descuadre","sin_detalle","item_conflictivo")),f"Balance de tickets en {mes}")
            resumen=totales
            periodos=dict(enumerate(meses))
        else:
            pd.testing.assert_frame_equal(totales,resumen)
            periodos={i:(date(2018,12,31)+timedelta(weeks=int(i))).isoformat() for i in df.periodo.unique()}
        if exportar:
            exportar.mkdir(parents=True,exist_ok=True)
            df["periodo"]=df.periodo.map(periodos)
            df.to_csv(exportar/f"producto_{escala}.csv.gz",index=False,sep=";",compression={"method":"gzip","compresslevel":1})
        print(escala,len(df),"filas;",len(totales),"productos")
    print(f"{len(meses)} meses verificados; cantidades, importes y frecuencias coinciden por producto.")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--exportar",type=Path,help="Carpeta de destino para los CSV comprimidos")
    main(p.parse_args().exportar)
