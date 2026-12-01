"""Uso: python3 unir_productos.py ruta/a/Tesis_limpieza carpeta_de_salida_nueva"""
from pathlib import Path
import sys
import gzip
import tempfile
import pandas as pd

MEDIDAS = ["importe_cent", "cantidad_10000", "tickets"]
CAMPOS = ["codigo_interno", "nombre", "categoria", "sub_categoria", "unidad_medida"]


def unir(raiz, destino):
    maestro = pd.read_csv(raiz/"maestros/productos.csv", usecols=CAMPOS, dtype=str, keep_default_na=False)
    if maestro.codigo_interno.eq("").any() or maestro.codigo_interno.duplicated().any():
        raise ValueError("Revisá los códigos vacíos o repetidos del maestro.")
    mensual = pd.read_csv(raiz/"paneles/consulta/producto_mensual.csv.gz", sep=";", dtype={"codigo": str})
    claves = ["codigo", "periodo"]
    if mensual.duplicated(claves).any() or mensual[claves+MEDIDAS].isna().any().any():
        raise ValueError("Revisá claves repetidas o campos vacíos en el panel.")
    base = mensual.merge(maestro, how="left", left_on="codigo", right_on="codigo_interno",
                         validate="many_to_one", indicator=True, sort=False)
    pd.testing.assert_frame_equal(mensual, base[mensual.columns])
    base["estado_ficha"] = base.pop("_merge").map({"both":"Con ficha","left_only":"Sin ficha"})
    base.drop(columns="codigo_interno", inplace=True)
    base[CAMPOS[1:]] = base[CAMPOS[1:]].fillna("Sin ficha")
    base["codigo_0"] = base.codigo.eq("0").astype(int)
    if destino.exists():
        raise FileExistsError("Elegí una carpeta de salida nueva.")
    destino.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destino.parent) as tmp:
        out = Path(tmp)/"salida"
        out.mkdir()
        base.to_csv(out/"base_producto_mes.csv.gz", sep=";", index=False,
                    compression={"method":"gzip","compresslevel":4})
        faltantes = base.loc[base.estado_ficha.eq("Sin ficha")]
        faltantes.groupby("codigo").agg(primer_mes=("periodo","min"),ultimo_mes=("periodo","max"),
            meses_con_movimiento=("periodo","size"),venta_cent=("importe_cent","sum")).to_csv(
                out/"productos_sin_ficha.csv",sep=";",encoding="utf-8-sig")
        resumen = base.groupby("periodo").agg(productos=("codigo","size"),venta_cent=("importe_cent","sum"))
        resumen["productos_sin_ficha"] = faltantes.groupby("periodo").size().reindex(resumen.index,fill_value=0)
        resumen["venta_sin_ficha_cent"] = faltantes.groupby("periodo").importe_cent.sum().reindex(resumen.index,fill_value=0)
        resumen["venta_codigo_0_cent"] = base.loc[base.codigo_0.eq(1)].groupby("periodo").importe_cent.sum().reindex(resumen.index,fill_value=0)
        for campo in [c for c in resumen if c.endswith("_cent")]:
            resumen[campo[:-5]+"_Gs"] = resumen.pop(campo)/100
        resumen.to_csv(out/"control_mensual.csv",sep=";",decimal=",",encoding="utf-8-sig")
        ultimo = base.loc[base.periodo.eq(base.periodo.max())].nlargest(25,"importe_cent").copy()
        ultimo["venta_Gs"] = ultimo.importe_cent/100
        ultimo["cantidad"] = ultimo.cantidad_10000/10000
        ultimo[["periodo","codigo","nombre","categoria","sub_categoria","unidad_medida","cantidad","venta_Gs","tickets","estado_ficha","codigo_0"]].to_csv(
            out/"muestra_junio_2026.csv",sep=";",decimal=",",encoding="utf-8-sig",index=False)
        out.rename(destino)
    print(len(base),base.codigo.nunique(),faltantes.codigo.nunique(),base.importe_cent.sum(),len(resumen))


if __name__=="__main__":
    unir(Path(sys.argv[1]),Path(sys.argv[2]))
