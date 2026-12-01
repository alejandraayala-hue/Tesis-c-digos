"""Contrasta el detalle recalculado con el panel revisado, por producto y mes."""
import argparse
from decimal import Decimal
from pathlib import Path
import pandas as pd
from verificar_paneles import ROOT, MEDIDAS, panel

def verificar(ruta):
    resumen=pd.read_csv(ruta/"resumen_mensual.csv",sep=";")
    control=pd.read_csv(ROOT/"controles/control_mensual.csv",sep=";",dtype=str)
    ref=control[control.mes.str.startswith("2026")].set_index("mes")
    cab=resumen.groupby("mes").tickets.sum()
    pd.testing.assert_series_equal(cab,ref.registradas.astype(int),check_names=False)
    conc=resumen[resumen.resultado=="conciliada"].set_index("mes")
    pd.testing.assert_series_equal(conc.tickets,ref.conciliadas.astype(int),check_names=False)
    importe=ref.conciliado_Gs.map(lambda x:int(Decimal(x.replace(",","."))*100))
    pd.testing.assert_series_equal(conc.importe_cabecera_cent,importe,check_names=False)
    # Un mismo ticket y producto puede atravesar dos bloques de lectura.
    # Se cuentan claves distintas sobre el conjunto entero.
    import sqlite3,tempfile
    from contextlib import closing
    with tempfile.TemporaryDirectory() as tmp, closing(sqlite3.connect(Path(tmp)/"sumas.db")) as db:
        for bloque in pd.read_csv(ruta/"lineas_conciliadas.csv.gz",sep=";",chunksize=150000,
                    dtype={"id":str,"producto":int},usecols=["id","fecha","producto","cantidad_10000","importe_cent"]):
            bloque["mes"]=bloque.fecha.str.slice(0,7)
            bloque.drop(columns="fecha").to_sql("d",db,if_exists="append",index=False)
        calc=pd.read_sql_query("""SELECT producto codigo,mes,sum(cantidad_10000) cantidad_10000,
                              sum(importe_cent) importe_cent,count(distinct id) tickets FROM d GROUP BY 1,2""",db)
    mensual=panel("mensual").query("periodo >= 84").copy()
    mensual["mes"]=mensual.periodo.map(lambda i:f"2026-{i-83:02d}")
    def ordenar(df):
        return df.astype({c:"int64" for c in ["codigo",*MEDIDAS]}).set_index(["codigo","mes"])[MEDIDAS].sort_index()
    pd.testing.assert_frame_equal(ordenar(calc),ordenar(mensual))
    print(len(calc),"combinaciones producto-mes de 2026 verificadas.")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("ruta",type=Path,nargs="?",default=ROOT/"resultados/2026")
    verificar(p.parse_args().ruta)
