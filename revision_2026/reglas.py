import numpy as np, pandas as pd, sys
from scipy.sparse import csr_matrix
for y in sys.argv[1:]:
    z=np.load(f'trabajo/panel/cestas_{y}.npz'); inv=z['inv']; code=z['code']
    N=inv.max()+1; minc=int(np.ceil(0.0005*N))
    u,cnt=np.unique(code,return_counts=True); fr=u[cnt>=minc]
    m=np.isin(code,fr); ix=np.searchsorted(fr,code[m])
    X=csr_matrix((np.ones(m.sum(),dtype=np.int32),(inv[m],ix)),shape=(N,len(fr)))
    C=(X.T@X).toarray().astype(np.int64); s=np.diag(C).astype(float).copy(); np.fill_diagonal(C,0)
    i,j=np.nonzero(np.triu(C)>=minc)
    rows=[]
    for a,b in zip(i,j):
        n=C[a,b]
        for x,yy in ((a,b),(b,a)):
            conf=n/s[x]; lift=n*N/(s[x]*s[yy])
            if conf>=0.10 and lift>=1.5: rows.append((fr[x],fr[yy],n,n/N,conf,lift))
    r=pd.DataFrame(rows,columns=['X','Y','juntos','soporte','confianza','lift'])
    r.to_csv(f'trabajo/panel/reglas_{y}.csv',index=False)
    print(y,'compras',N,'items_frecuentes',len(fr),'reglas',len(r))
