"""Extrae del maestro original los cinco campos usados para caracterizar el surtido."""
import argparse
import csv
from pathlib import Path
COLUMNAS=['codigo_interno','nombre','categoria','sub_categoria','unidad_medida']
def extraer(origen,destino):
    claves=set()
    with origen.open('rb') as f: encoding='utf-16' if f.read(2) in (b'\xff\xfe',b'\xfe\xff') else 'utf-8-sig'
    with origen.open(encoding=encoding,newline='') as entrada,destino.open('w',encoding='utf-8-sig',newline='') as salida:
        reader=csv.reader(entrada)
        cabecera=next(reader)
        indices=[cabecera.index(c) for c in COLUMNAS]
        writer=csv.writer(salida);writer.writerow(COLUMNAS)
        for fila in reader:
            campos=[fila[pos].strip() for pos in indices]
            if campos[0] in claves or len(fila) not in (8,9):raise ValueError(f'Revisar registro del maestro {reader.line_num}')
            claves.add(campos[0]);writer.writerow(campos)
    print(f'{len(claves)} códigos del maestro')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('original',type=Path);p.add_argument('salida',type=Path)
    a=p.parse_args();extraer(a.original,a.salida)
