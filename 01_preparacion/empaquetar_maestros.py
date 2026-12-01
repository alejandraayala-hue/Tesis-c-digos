import csv,zipfile,time
from pathlib import Path
import sys
base=Path(sys.argv[1]);data=base/'datos'
def pack(years,name):
 with zipfile.ZipFile(name,'w',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
  for year in years:
   control=data/f'control_tickets_{year}.csv'
   lookup={}
   with control.open(encoding='utf-8-sig') as f:
    for r in csv.DictReader(f):lookup[r['id_factura']]=r['resultado']
   z.write(control,control.name)
   for kind in ['facturas','detalles']:
    p=data/f'{kind}_{year}.csv'
    with z.open(p.name,'w',force_zip64=True) as dst,p.open('rb') as src:
     dst.write(next(src).rstrip(b'\r\n')+b',resultado_ticket\r\n')
     for line in src:
      key=line.partition(b',')[0].decode()
      status=lookup.get(key,'sin_cabecera')
      dst.write(line.rstrip(b'\r\n')+b','+status.encode()+b'\r\n')
   print('empacado',year,flush=True)
pack([2019,2020,2021],'Ventas_2019_2021.zip')
pack([2022,2024,2025,2026],'Ventas_2022_2026.zip')
