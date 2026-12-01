import csv,sys,re,collections,numpy as np,datetime as dt
sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
U='datos_originales/'
F={'2019':(['facturas_2019_ene_dic.csv'],['facturas_det_2019_ene_mar.csv','facturas_det_2019_abr_jun.csv','facturas_det_2019_jul_set.csv','facturas_det_2019_oct_dic.csv']),
'2020':(['facturas_2020_ene_dic.csv'],['facturas_det_2020_ene_may.csv','facturas_det_2020_jun_ago.csv','facturas_det_2020_set_oct.csv','facturas_det_2020_nov_dic.csv']),
'2021':(['facturas_2021_ene_dic.csv'],['facturas_det_2021_ene_mar.csv','facturas_det_2021_abr_jun.csv','facturas_det_2021_jul_set.csv','facturas_det_2021_oct_dic.csv']),
'2022':(['facturas_ene_jun.csv','facturas_jul_dic.csv'],['facturas_det_ene_mar.csv','facturas_det_abr_jun.csv','facturas_det_jul_set.csv','facturas_det_oct_dic.csv']),
'2023':(['facturas_ene_jun_2023_1.csv','facturas_jul_dic_2023_1.csv'],['facturas_det_ene_mar-2_1.csv','facturas_det_abr_jun-2_1.csv','facturas_det_jul_set-2.csv','facturas_det_oct_dic-2_1.csv']),
'2024':(['facturas_ene_jun_2024_1.csv','facturas_jul_dic_2024_1.csv'],['facturas_det_2024_ene_mar_1.csv','facturas_det_2024_abr_jun_1.csv','facturas_det_2024_jul_set_1.csv','facturas_det_2024_oct_dic.csv']),
'2025':(['facturas-2.csv'],['facturas_detalle-2.csv','facturas_det_2025_jul_set_1.csv','facturas_det_2025_oct_dic_1.csv']),
'2026':(['facturas.csv'],['facturas_detalle.csv'])}
from sim import decodificar
def rows(p):
    with open(U+p,encoding='utf-16',newline='') as f:
        r=csv.reader(f); next(r); yield from r
def vals(a):
    if len(a)==11 and a[8]=="0" and "0" not in (a[4],a[6],a[10]) and a[9]!="0":
        return int(a[4]+a[5]), int(a[9]+a[10]) if not a[9].startswith('-') else int(a[9]+a[10])
    q,p,d,v=decodificar(a[4:],(4,2,2,2)); return q,v
O=dt.date(2018,12,31)
y=sys.argv[1]; hf,df=F[y]
H={}
for p in hf:
    for a in rows(p):
        d=dt.date(int(a[1][6:]),int(a[1][3:5]),int(a[1][:2]))
        H[a[0]]=(int(a[5])*100+int(a[6]),(d-O).days//7,d.month,d.isoformat())
S=collections.defaultdict(int)
for p in df:
    for a in rows(p): S[a[0]]+=vals(a)[1]
ok={k for k,(v,w,m,dd) in H.items() if S.get(k)==v}
import pandas as pd
DEP=pd.read_pickle('trabajo/depmap.pkl')
D=collections.defaultdict(int)
W=collections.defaultdict(lambda:[0,0,0]); B_inv=[];B_code=[]; inv_ix={}; seen=None; last=None
for p in df:
    for a in rows(p):
        k=a[0]
        if k not in ok or a[2]=='0': continue
        q,v=vals(a); c=int(a[2]); w=H[k][1]
        if k!=last: seen=set(); last=k
        r=W[(c,w)]; r[0]+=q; r[1]+=v; D[(H[k][3],DEP.get(c,'Sin ficha'))]+=v
        if c not in seen:
            r[2]+=1; seen.add(c)
            if k not in inv_ix: inv_ix[k]=len(inv_ix)
            B_inv.append(inv_ix[k]); B_code.append(c)
with open(f'trabajo/panel/sem_{y}.csv','w') as f:
    f.write('codigo,semana,cantidad_10000,importe_cent,tickets\n')
    for (c,w),(q,v,t) in W.items(): f.write(f'{c},{w},{q},{v},{t}\n')
with open(f'trabajo/panel/diario_{y}.csv','w') as f:
    f.write('fecha,departamento,importe_cent\n')
    for (dd,dp),v in D.items(): f.write(f'{dd},{dp},{v}\n')
np.savez_compressed(f'trabajo/panel/cestas_{y}.npz',inv=np.array(B_inv,dtype=np.int32),code=np.array(B_code,dtype=np.int64))
print(y,'conciliadas',len(ok),'compras_comerciales',len(inv_ix),flush=True)
