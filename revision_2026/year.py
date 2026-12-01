import csv,collections,json,sys,re
U='datos_originales/'
FILES={
'2019':(['facturas_2019_ene_dic.csv'],['facturas_det_2019_ene_mar.csv','facturas_det_2019_abr_jun.csv','facturas_det_2019_jul_set.csv','facturas_det_2019_oct_dic.csv']),
'2020':(['facturas_2020_ene_dic.csv'],['facturas_det_2020_ene_may.csv','facturas_det_2020_jun_ago.csv','facturas_det_2020_set_oct.csv','facturas_det_2020_nov_dic.csv']),
'2021':(['facturas_2021_ene_dic.csv'],['facturas_det_2021_ene_mar.csv','facturas_det_2021_abr_jun.csv','facturas_det_2021_jul_set.csv','facturas_det_2021_oct_dic.csv']),
'2022':(['facturas_ene_jun.csv','facturas_jul_dic.csv'],['facturas_det_ene_mar.csv','facturas_det_abr_jun.csv','facturas_det_jul_set.csv','facturas_det_oct_dic.csv']),
'2023':(['facturas_ene_jun_2023_1.csv','facturas_jul_dic_2023_1.csv'],['facturas_det_ene_mar-2_1.csv','facturas_det_abr_jun-2_1.csv','facturas_det_jul_set-2.csv','facturas_det_oct_dic-2_1.csv']),
'2024':(['facturas_ene_jun_2024_1.csv','facturas_jul_dic_2024_1.csv'],['facturas_det_2024_ene_mar_1.csv','facturas_det_2024_abr_jun_1.csv','facturas_det_2024_jul_set_1.csv','facturas_det_2024_oct_dic.csv']),
'2025':(['facturas-2.csv'],['facturas_detalle-2.csv','facturas_det_2025_jul_set_1.csv','facturas_det_2025_oct_dic_1.csv']),
'2026':(['facturas.csv'],['facturas_detalle.csv'])}
def rows(p):
    with open(U+p,encoding='utf-16',newline='') as f:
        r=csv.reader(f); next(r); yield from r
INT=re.compile(r'[+-]?\d+$')
def total(a):
    if len(a)>=9 and re.fullmatch(r'\d{2}',a[-1]) and INT.match(a[-2]): 
        v=int(a[-2]); return v*100+(int(a[-1]) if v>=0 and not a[-2].startswith('-') else -int(a[-1]))
    return int(round(float(a[-1].replace(',','.'))*100))
y=sys.argv[1]; hf,df=FILES[y]
H={}
for p in hf:
    for a in rows(p): H[a[0]]=(int(a[5])*100+(int(a[6]) if not a[5].startswith('-') else -int(a[6])),a[1][-4:]+'-'+a[1][3:5])
D=collections.defaultdict(int); bad=0; nl=0; orphan=0
for p in df:
    for a in rows(p):
        nl+=1
        try: D[a[0]]+=total(a)
        except Exception: bad+=1
        if a[0] not in H: orphan+=1
ok={k for k,(v,m) in H.items() if D.get(k)==v}
mon=collections.defaultdict(lambda:[0,0,0,0])  # cabecera, conciliado, codigo0, n_fact
for k,(v,m) in H.items():
    mon[m][0]+=v; mon[m][3]+=1
    if k in ok: mon[m][1]+=v
# pase 2: por código, solo facturas conciliadas
sales=collections.defaultdict(int); tick=collections.defaultdict(int); cm=collections.defaultdict(int)
seen=set(); last=None; z0=collections.defaultdict(int); hasnz=set(); has0=set()
for p in df:
    for a in rows(p):
        k=a[0]
        if k not in ok: continue
        try: v=total(a)
        except Exception: continue
        c=a[2]; m=H[k][1]
        if k!=last: seen=set(); last=k
        if c=='0': z0[m]+=v; has0.add(k)
        else: hasnz.add(k)
        sales[c]+=v; cm[(c,m)]+=v
        if c not in seen: tick[c]+=1; seen.add(c)
for m in z0: mon[m][2]=z0[m]
out=dict(year=y,facturas=len(H),lineas=nl,lineas_sin_factura=orphan,lineas_no_leidas=bad,conciliadas=len(ok),
  compras_comerciales=len(hasnz),solo_codigo0=len(has0-hasnz),meses={m:v for m,v in sorted(mon.items())})
json.dump(out,open(f'trabajo/y{y}.json','w'))
with open(f'trabajo/codes_{y}.csv','w') as f:
    f.write('codigo,venta_cent,tickets\n')
    for c in sales: f.write(f'{c},{sales[c]},{tick[c]}\n')
with open(f'trabajo/codmes_{y}.csv','w') as f:
    f.write('codigo,mes,venta_cent\n')
    for (c,m),v in cm.items(): f.write(f'{c},{m},{v}\n')
print(y,'ok',len(ok),len(H),'orphan',orphan,'bad',bad,flush=True)
