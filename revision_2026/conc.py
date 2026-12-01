import sys,csv,collections,json
U='datos_originales/'
def rows(p):
    with open(p,encoding='utf-16',newline='') as f:
        r=csv.reader(f); next(r)
        yield from r
def money(a):  # último importe: entero,centavos
    return int(a[-2])*100+int(a[-1]) if len(a[-1])==2 and len(a)>=9 else int(round(float(a[-1].replace(',','.'))*100))
year=sys.argv[1]; hdr=sys.argv[2]; dets=sys.argv[3:]
H={}
for a in rows(U+hdr):
    imp=int(a[5])*100+int(a[6]) if len(a)==8 else int(round(float(a[5].replace(',','.'))*100))
    H[a[0]]=(imp,a[1][3:5])
D=collections.defaultdict(int); Z=collections.defaultdict(int); nl=0; z0=0; orphan=0; codes=set()
for d in dets:
    for a in rows(U+d):
        nl+=1; v=money(a); D[a[0]]+=v
        if a[2]=='0': Z[a[0]]+=v
        else: codes.add(a[2])
ok=okimp=totimp=0; mm=collections.defaultdict(lambda:[0,0]); z_ok=0; only0=0
for k,(imp,m) in H.items():
    totimp+=imp; mm[m][1]+=imp
    if k in D and D[k]==imp:
        ok+=1; okimp+=imp; mm[m][0]+=imp; z_ok+=Z.get(k,0)
        if Z.get(k,0)==imp and imp!=0: only0+=1
orphan=sum(1 for k in D if k not in H)
gap=max(abs(1-v[0]/v[1]) for v in mm.values() if v[1])
print(json.dumps(dict(year=year,facturas=len(H),lineas=nl,conciliadas=ok,pct_fact_conciliada=round(100*okimp/totimp,3),
  max_brecha_mensual_pct=round(100*gap,3),importe_mill=round(totimp/1e8,1),codigo0_mill=round(z_ok/1e8,1),
  pct_codigo0=round(100*z_ok/okimp,2),solo_codigo0=only0,lineas_huerfanas_facturas=orphan,codigos_distintos=len(codes))))
