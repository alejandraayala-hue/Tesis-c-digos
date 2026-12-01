"""Incorpora reportes de 2023–2024 y verifica ventas mensuales."""
import csv
import hashlib
import sys
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'codigo'))
from procesar import process, HEADERS
from panel import construir

def clasificar(path):
    with path.open('rb') as f:
        enc='utf-16' if f.read(2) in (b'\xff\xfe',b'\xfe\xff') else 'utf-8-sig'
    with path.open(encoding=enc) as f:
        header=f.readline().strip()
    for kind in ('facturas','facturas_detalle'):
        if header.replace(';',',').split(',')==HEADERS[kind].split():
            return kind
    raise ValueError(f'Columnas desconocidas en {path.name}. Revisar la exportación.')

def ejecutar(root):
    base=root/'base'
    header_files={};detail_files={};duplicates=[]
    for year in (2023,2024):
        incoming=sorted((root/'recibidos'/str(year)).glob('*.[cC][sS][vV]'))
        if not incoming:continue
        inputs=sorted(base.glob('facturas_det_2024_*.csv')) if year==2024 else []
        header_files[year]=[];detail_files[year]=[]
        seen=set()
        for p in [*inputs,*incoming]:
            kind=clasificar(p)
            digest=hashlib.sha256()
            with p.open('rb') as f:
                for chunk in iter(lambda:f.read(2**20),b''):digest.update(chunk)
            if digest.digest() in seen:
                duplicates.append(p.relative_to(root));continue
            seen.add(digest.digest())
            files=header_files if kind=='facturas' else detail_files
            files[year].append(str(p.relative_to(root)))
    years=sorted(header_files)
    if not years:
        print('Colocá los CSV nuevos en recibidos/2023 o recibidos/2024.');return
    name='actualizacion_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid4().hex[:6]
    with TemporaryDirectory(dir=root) as tmp:
        out=Path(tmp)/'resultado'
        # process lee los maestros relativos a src. Los demás reportes se identifican por ruta.
        heads={y:[str((root/p).resolve()) for p in values] for y,values in header_files.items()}
        details={y:[str((root/p).resolve()) for p in values] for y,values in detail_files.items()}
        process(base,out,years,heads,details)
        construir(out/'datos',years,out/'panel')
        with (out/'cobertura.csv').open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.writer(f);w.writerow(['mes','cabeceras','conciliadas','estado'])
            with (out/'control/resumen_mensual.csv').open(encoding='utf-8-sig') as h:
                rows=list(csv.DictReader(h))
            for y in years:
                for n in range(1,13):
                    m=f'{y}-{n:02}';group=[r for r in rows if r['mes']==m]
                    total=sum(int(r['tickets']) for r in group)
                    ok=sum(int(r['tickets']) for r in group if r['resultado']=='conciliada')
                    w.writerow([m,total,ok,'con tickets conciliados' if ok else ('sin conciliaciones' if total else 'sin cabecera fechada')])
        (out/'copias_omitidas.txt').write_text('\n'.join(map(str,duplicates)),encoding='utf-8')
        out.rename(root/name)
    print('Listo. Abrí',root/name/'cobertura.csv')
if __name__=='__main__':ejecutar(ROOT)
