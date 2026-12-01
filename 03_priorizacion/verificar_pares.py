from pathlib import Path
import sys
import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix,triu
from array import array
out=Path(__file__).resolve().parent
for year in (2023,2024):
    d=pd.read_csv(f'paso_4/matriz_{year}.csv.gz',sep=';',decimal=',')
    n=int(pd.read_csv(out/f'movimientos_{year}.csv').compras.sum())
    eligible=d.loc[d.frecuencia>=n*.0005,'codigo'].to_numpy()
    ix={code:i for i,code in enumerate(eligible)}
    ptr=array('i',[0]);columns=array('i')
    with open(Path(sys.argv[1])/str(year)/'compras.txt') as f:
        for line in f:
            columns.extend(ix[i] for i in map(int,line.split()) if i in ix)
            ptr.append(len(columns))
    assert len(ptr)==n+1
    x=csr_matrix((np.ones(len(columns),dtype=np.int32),columns,ptr),shape=(n,len(ix)))
    pairs=triu(x.T@x,k=1,format='coo')
    f=np.asarray(x.sum(axis=0)).ravel()
    reglas=set()
    for i,j,v in zip(pairs.row,pairs.col,pairs.data):
        if v<n*.0005 or int(v)*n<1.5*int(f[i])*int(f[j]):continue
        for a,b in [(i,j),(j,i)]:
            if v*10>=f[a]:reglas.add((eligible[a],eligible[b],v))
    r=pd.read_csv(out/f'reglas_{year}.csv')
    assert reglas==set(r[['X','Y','juntos']].itertuples(index=False,name=None))
    print(year,len(reglas),'reglas verificadas')
