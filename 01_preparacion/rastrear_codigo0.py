"""Ejecutar desde la carpeta que contiene Tesis_limpieza y paso_2."""
import csv
import gzip
from pathlib import Path
from collections import defaultdict

base = Path("Tesis_limpieza")
out = Path(__file__).resolve().parent
with (base/"originales/2026/facturas.csv").open(encoding="utf-16",newline="") as f:
    junio={r[0] for r in csv.reader(f) if len(r)>1 and r[1].endswith("/06/2026")}
with gzip.open(base/"resultados/2026/control_tickets.csv.gz","rt",encoding="utf-8-sig") as f:
    validos={r["id"] for r in csv.DictReader(f,delimiter=";") if r["resultado"]=="conciliada" and r["id"] in junio}
origen=defaultdict(set)
with (base/"originales/2026/facturas_detalle.csv").open(encoding="utf-16",newline="") as f:
    filas=csv.reader(f)
    header=next(filas)
    assert header[:3]==["id_factura","item","cod_producto"]
    for registro,r in enumerate(filas,1):
        if r[0] in junio and r[2]=="0":
            origen[r[0]].add((r[1],registro))
limpio=defaultdict(set)
total=0
with gzip.open(base/"resultados/2026/lineas_conciliadas.csv.gz","rt",encoding="utf-8-sig") as f:
    for r in csv.DictReader(f,delimiter=";"):
        if r["producto"]=="0" and r["id"] in junio:
            limpio[r["id"]].add((r["item"],int(r["registro"])))
            total+=int(r["importe_cent"])
assert {k:v for k,v in origen.items() if k in validos}==dict(limpio)
with (out/"evidencia_junio.csv").open("w",encoding="utf-8-sig",newline="") as f:
    w=csv.writer(f,delimiter=";")
    w.writerow(["id_factura","item","cod_producto_original","registro_original_sin_encabezado","conciliada"])
    for ticket,items in origen.items():
        for item,n in sorted(items):
            w.writerow([ticket,item,"0",n,"Sí" if ticket in validos else "En revisión"])
print(len(origen),len(limpio),total,next(iter(limpio.items())))
