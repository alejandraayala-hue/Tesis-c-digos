"""Construye trabajo/depmap.pkl (código -> departamento) a partir del maestro de
productos. Uso: python3 revision_2026/mapa_departamentos.py datos_originales/productos.csv"""
import sys, csv, os, numpy as np, pandas as pd
p = sys.argv[1]
with open(p, 'rb') as f: bom = f.read(2)
enc = 'utf-16' if bom in (b'\xff\xfe', b'\xfe\xff') else 'utf-8-sig'
rows = []
with open(p, encoding=enc, newline='') as f:
    r = csv.reader(f); next(r)
    for a in r:
        a = [x.strip() for x in a]
        if len(a) >= 4 and a[0].isdigit(): rows.append((int(a[0]), a[3]))
m = pd.DataFrame(rows, columns=['codigo', 'dep']).drop_duplicates('codigo').set_index('codigo').dep
m = m.replace('', np.nan).dropna()  # 'NO DEFINIDO' se conserva aquí y se excluye en reconstruir.py
os.makedirs('trabajo', exist_ok=True)
pd.to_pickle(m.to_dict(), 'trabajo/depmap.pkl')
print(len(m), 'códigos con departamento')
