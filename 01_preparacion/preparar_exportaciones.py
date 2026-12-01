"""Concilia las facturas originales. Ejecutar con Python 3, iconv y un compilador C++17."""
from pathlib import Path
import argparse
import subprocess
import pandas as pd

def fuentes(a, originales, ampliados):
    d=ampliados/str(a) if (ampliados/str(a)).is_dir() else originales/str(a)
    if d.is_dir():
        files = sorted(d.glob('*.csv'))
        return ([x for x in files if x.name.startswith('facturas') and 'det' not in x.name],
                [x for x in files if x.name.startswith('facturas') and 'det' in x.name])
    if a == 2026:
        return [originales/'facturas.csv'], [originales/'facturas_detalle.csv']
    if a == 2022:
        return [originales/'facturas_ene_jun.csv', originales/'facturas_jul_dic.csv'], sorted(originales.glob('facturas_det_[a-z]*_*.csv'))
    return [originales/f'facturas_{a}_ene_dic.csv'], sorted(originales.glob(f'facturas_det_{a}_*.csv'))

def procesar(a, ejecutable, opciones):
    dest=opciones.salidas/str(a)
    dest.mkdir(exist_ok=True)
    cab,det=fuentes(a,opciones.originales,opciones.ampliaciones)
    if not cab or not det:
        raise FileNotFoundError(f'Sin cabeceras o detalles en {a}')
    print(a, [f.name for f in cab+det],flush=True)
    with subprocess.Popen([ejecutable,str(a),dest,opciones.salidas/'departamentos.tsv'],stdin=subprocess.PIPE) as proceso:
        for marca,archivos in ((b'@CAB\n',cab),(b'@DET\n',det)):
            for archivo in archivos:
                with archivo.open('rb') as f: encoding='UTF-16' if f.read(2) in (b'\xff\xfe',b'\xfe\xff') else 'UTF-8'
                proceso.stdin.write(marca)
                proceso.stdin.flush()
                subprocess.run(['iconv','-f',encoding,'-t','UTF-8',archivo],stdout=proceso.stdin,check=True)
                proceso.stdin.write(b'\n')
        proceso.stdin.close()
        if proceso.wait()!=0: raise RuntimeError(f'Conciliación incompleta en {a}')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for arg in ('originales','ampliaciones','maestro_limpio','salidas'):p.add_argument(arg,type=Path)
    args=p.parse_args()
    args.salidas.mkdir(exist_ok=True,parents=True)
    maestro=pd.read_csv(args.maestro_limpio,dtype={'codigo_interno':int},usecols=['codigo_interno','categoria'],keep_default_na=False)
    if maestro.codigo_interno.duplicated().any():raise ValueError('Códigos duplicados en el maestro')
    tipos=sorted(maestro.categoria.unique())
    pd.Series(tipos,name='departamento').rename_axis('grupo').to_csv(args.salidas/'grupos.csv')
    maestro['grupo']=maestro.categoria.map({v:i for i,v in enumerate(tipos)})
    maestro[['codigo_interno','grupo']].to_csv(args.salidas/'departamentos.tsv',sep='\t',header=False,index=False)
    exe=(args.salidas/'conciliar').resolve()
    subprocess.run(['c++','-std=c++17','-O2',Path(__file__).with_name('conciliar.cpp'),'-o',exe],check=True)
    for anio in range(2019,2027):procesar(anio,exe,args)
