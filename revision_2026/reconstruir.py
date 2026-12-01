"""Reconstrucción de la cadena del capítulo 3 (objetivos 2 y 3) a partir de la
facturación conciliada y el maestro de productos. Uso:
python3 reconstruir.py ruta_maestro.csv"""
import sys, csv, re, json, numpy as np, pandas as pd
from scipy.spatial.distance import cdist
from scipy.stats import t as student, chi2_contingency
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score, calinski_harabasz_score, davies_bouldin_score, f1_score
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline

W = 'trabajo/'
OUT = W + 'oe/'
import os; os.makedirs(OUT, exist_ok=True)
O = pd.Timestamp('2018-12-31')

# ---------------- maestro ----------------
def leer_maestro(p):
    with open(p, 'rb') as f: bom = f.read(2)
    enc = 'utf-16' if bom in (b'\xff\xfe', b'\xfe\xff') else 'utf-8-sig'
    rows = []
    with open(p, encoding=enc, newline='') as f:
        r = csv.reader(f); h = [x.strip() for x in next(r)]
        for a in r:
            a = [x.strip() for x in a]
            if len(a) < 7: continue
            rows.append(a[:7])
    m = pd.DataFrame(rows, columns=['codigo','codigo_barras','nombre','dep','familia','marca','unidad'])
    m = m[m.codigo.str.fullmatch(r'\d+')]
    m['codigo'] = m.codigo.astype(np.int64)
    m = m.drop_duplicates('codigo').set_index('codigo')
    m['dep'] = m.dep.replace({'': np.nan, 'NO DEFINIDO': np.nan}); m['familia'] = m.familia.replace('', np.nan)
    return m

M = leer_maestro(sys.argv[1])

# ---------------- paneles ----------------
def semanal(y):
    s = pd.read_csv(W + f'panel/sem_{y}.csv')
    return s
anual = {}
for y in ['2022','2023','2024','2025']:
    c = pd.read_csv(W + f'codes_{y}.csv', dtype={'codigo': str})
    c = c[c.codigo != '0']; c['codigo'] = c.codigo.astype(np.int64)
    anual[y] = c.set_index('codigo')
cm = pd.concat([pd.read_csv(W + f'codmes_{y}.csv', dtype={'codigo': str}) for y in range(2019, 2027)])
cm = cm[(cm.codigo != '0') & (cm.venta_cent > 0)]; cm['codigo'] = cm.codigo.astype(np.int64)

def criterios(y):
    """Matriz de criterios del año y (venta, unidades, frecuencia, crecimiento, tendencia, -CV)."""
    s = semanal(y)
    a0 = (pd.Timestamp(f'{y}-01-01') - O).days // 7
    s = s[s.semana >= a0].copy()
    s['q'] = s.cantidad_10000 / 10000
    s['x'] = s.semana - a0
    s['lq'] = np.log1p(s.q.clip(lower=0)); s['q2'] = s.q ** 2; s['xlq'] = s.x * s.lq
    g = s.groupby('codigo').agg(V=('importe_cent', 'sum'), Q=('q', 'sum'), F=('tickets', 'sum'),
                               a=('x', 'min'), z=('x', 'max'), lq=('lq', 'sum'), lq2=('lq', lambda v: (v**2).sum()),
                               xlq=('xlq', 'sum'), q2=('q2', 'sum'))
    g['V'] /= 100
    n = g.z - g.a + 1
    g['n'] = n
    sxx = n * (n * n - 1) / 12
    g['tendencia'] = ((g.xlq - (g.a + g.z) / 2 * g.lq) / sxx).where(n > 1)
    sse = (g.lq2 - g.lq ** 2 / n - g.tendencia ** 2 * sxx).clip(lower=0)
    with np.errstate(divide='ignore', invalid='ignore'):
        g['p'] = 2 * student.sf(abs(g.tendencia) / np.sqrt(sse / (n - 2) / sxx), n - 2)
    cv = np.sqrt(((g.q2 - g.Q ** 2 / n) / (n - 1)).where(n > 1).clip(lower=0)) / (g.Q / n)
    g['estabilidad'] = -cv
    prev = anual[str(int(y) - 1)].venta_cent / 100
    pv = prev.reindex(g.index)
    g['crecimiento'] = (g.V / pv - 1).where(pv > 0)
    g = g.join(M[['dep', 'familia', 'nombre']])
    g = g[(g.V > 0) & g.dep.notna()]
    return g

CR = ['V', 'Q', 'F', 'crecimiento', 'tendencia', 'estabilidad']
def normalizar(g):
    z = pd.DataFrame(index=g.index)
    for c in CR:
        x = np.log1p(g[c].clip(lower=0)) if c in ('V', 'Q', 'F') else g[c].astype(float)
        lo = x.groupby(g.dep).transform(lambda v: v.quantile(.01)); hi = x.groupby(g.dep).transform(lambda v: v.quantile(.99))
        x = x.clip(lo, hi)
        mn = x.groupby(g.dep).transform('min'); mx = x.groupby(g.dep).transform('max')
        z[c] = ((x - mn) / (mx - mn)).where(mx > mn, .5).fillna(.5)
    return z

def futuro(y, idx):
    a = anual[y].reindex(idx).fillna(0)
    return a.venta_cent / 100, a.tickets

def contribucion(V, F, dep):
    return .5 * V.groupby(dep).rank(pct=True) + .5 * F.groupby(dep).rank(pct=True)

def terciles(score, dep):
    r = score.groupby(dep).rank(method='first', pct=True)
    return pd.Series(np.select([r > 2/3, r > 1/3], ['Alta', 'Media'], 'Baja'), index=score.index)

# ---------------- años ----------------
tr = criterios('2023'); te = criterios('2024')
ztr = normalizar(tr); zte = normalizar(te)
Vtr, Ftr = futuro('2024', tr.index); Vte, Fte = futuro('2025', te.index)
tr['clase'] = terciles(contribucion(Vtr, Ftr, tr.dep), tr.dep)
te['venta_futura'] = Vte; te['tickets_futuros'] = Fte
te['ycont'] = contribucion(Vte, Fte, te.dep)
print('universo 2023', len(tr), 'universo 2024', len(te), 'departamentos', te.dep.nunique(), flush=True)

# ---------------- M4 logística (6) ----------------
rng = np.random.default_rng(42)
estr = tr.dep + '|' + tr.clase
val = []
for k, ix in tr.groupby(estr).groups.items():
    ix = list(ix)
    if len(ix) < 2: continue
    nv = int(round(.2 * len(ix)))
    val += list(rng.choice(ix, nv, replace=False))
val = pd.Index(val); trn = tr.index.difference(val)
best = None
for C in [.01, .1, 1, 10]:
    mod = make_pipeline(StandardScaler(), LogisticRegression(C=C, max_iter=1000)).fit(ztr.loc[trn, CR], tr.loc[trn, 'clase'])
    f = f1_score(tr.loc[val, 'clase'], mod.predict(ztr.loc[val, CR]), average='macro')
    if best is None or f > best[0]: best = (f, C)
mod = make_pipeline(StandardScaler(), LogisticRegression(C=best[1], max_iter=1000)).fit(ztr[CR], tr.clase)
prob = mod.predict_proba(zte[CR]); alta = list(mod.classes_).index('Alta')
te['M4'] = prob[:, alta] * 100
# contribuciones exactas del modelo lineal al logit de la clase Alta
sc = mod.named_steps['standardscaler']; lr = mod.named_steps['logisticregression']
contrib = (zte[CR] - sc.mean_) / sc.scale_ * lr.coef_[alta]
print('logística C', best[1], 'F1 validación', round(best[0], 3), flush=True)

# ---------------- evaluación ----------------
te['M0'] = te.V
def evaluar(score):
    sel = []; hits = 0
    real = te.ycont
    for d, g in te.groupby('dep'):
        k = int(np.ceil(.2 * len(g)))
        top = score[g.index].sort_values(ascending=False, kind='stable').index[:k]
        rtop = real[g.index].sort_values(ascending=False, kind='stable').index[:k]
        hits += len(set(top) & set(rtop)); sel += list(top)
    cap = te.venta_futura[sel].sum() / te.venta_futura.sum()
    return len(sel), hits, 100 * hits / len(sel), 100 * cap
for nm in ['M0', 'M4']:
    print(nm, 'seleccionados, aciertos, precisión, captura', evaluar(te[nm]), flush=True)

# ---------------- ABC 2024 por departamento, reglas y protecciones ----------------
def abc(g):
    o = g.sort_values('V', ascending=False)
    pos = 100 * o.V.cumsum() / o.V.sum()
    return pd.Series(np.select([pos <= 80, pos <= 95], ['A', 'B'], 'C'), index=o.index)
te['ABC'] = pd.concat([abc(g) for _, g in te.groupby('dep')])
R = pd.read_csv(W + 'panel/reglas_2024.csv')
claseA = set(te.index[te.ABC == 'A'])
depmap = te.dep.to_dict()
def comp_y_lift3(R, te):
    ci = pd.Series(0., index=te.index); l3 = pd.Series(False, index=te.index)
    for r in R.itertuples():
        for i, o in ((r.X, r.Y), (r.Y, r.X)):
            if i in ci.index and o in claseA and depmap.get(o) == depmap.get(i):
                pass
    # índice: suma sobre reglas en que participa i, contraparte A de su departamento
    for r in R.itertuples():
        for i, o in ((r.X, r.Y), (r.Y, r.X)):
            if i in ci.index and o in claseA:
                ci[i] += r.soporte * np.log(r.lift)
                if r.lift >= 3: l3[i] = True
    return ci, l3
te['CI'], te['asociado_A_lift3'] = comp_y_lift3(R, te)
print('índice positivo', int((te.CI > 0).sum()), 'asociados lift3', int(te.asociado_A_lift3.sum()), flush=True)

# primera necesidad (anexo H.1)
f = te.familia.fillna(''); n = te.nombre.str.upper().fillna('')
com = te.dep.isin(['ALIMENTOS','BEBIDAS','LACTEOS','LECHE GRANJA','PANADERIA','PANES Y CIA','VERDURAS','GRANJA',
                   'VERDULERIA Y FRUTERIA','CARNICERIA','FRUTAS','OFERTA','NO DEFINIDOS'])
rules = {
 'Agua de bebida': f.eq('AGUA') | (com & n.str.match(r'AGUA (?:MINERAL|POTABLE|DE MESA|SIN GAS|CON GAS)')),
 'Pan de consumo': com & (f.isin(['PAN GRANEL', 'PANIFICADOS']) | n.str.match(r'PAN\b|GALLETA CUARTEL')),
 'Leche': com & (f.eq('LECHE') | n.str.match(r'LECHE\b')),
 'Aceite comestible': com & n.str.match(r'ACEITE\b') & ~n.str.contains('MOTOR|LUBRIC|CORPORAL|CAPILAR'),
 'Verduras': te.dep.eq('VERDURAS') | f.eq('VERDURAS') | (te.dep.eq('VERDULERIA Y FRUTERIA') & n.str.contains(r'TOMATE|CEBOLLA|PAPA|MANDIOCA|ZANAHORIA|LOCOTE|LECHUGA')),
 'Básicos de despensa': com & (f.isin(['ARROZ','HARINA','FIDEOS','HUEVO','AZUCAR','GRANOS, CEREALES Y LEGUMBRES']) | n.str.match(r'SAL (?:FINA|GRUESA|YODADA)')),
 'Alimento fresco de compra frecuente': te.dep.isin(['CARNICERIA','FRUTAS','GRANJA','VERDULERIA Y FRUTERIA']) & te.F.ge(te.groupby('dep').F.transform('median'))}
te['criterio'] = ''
for motivo, mask in rules.items(): te.loc[mask & te.criterio.eq(''), 'criterio'] = motivo
te['estrategico'] = te.criterio.ne('')
print('primera necesidad', int(te.estrategico.sum()), flush=True)

# c-medias difuso por departamento (anexo E.8) para frontera
te['frontera'] = pd.Series(np.nan, index=te.index, dtype=object); te['umax']=np.nan
for dep, g in zte.groupby(te.dep):
    x = g[CR].to_numpy() / np.sqrt(len(CR))
    nu = len(np.unique(x, axis=0)); cand = []
    for k in range(3, min(7, nu - 1) + 1):
        km = KMeans(n_clusters=k, n_init=50, max_iter=500, random_state=42).fit(x)
        cen = km.cluster_centers_
        for it in range(1000):
            d = np.maximum(cdist(x, cen, 'sqeuclidean'), 1e-20); u = 1 / d; u /= u.sum(axis=1, keepdims=True)
            new = (u ** 2).T @ x / (u ** 2).sum(axis=0)[:, None]
            ch = np.max(abs(new - cen)); cen = new
            if ch < 1e-5: break
        d = np.maximum(cdist(x, cen, 'sqeuclidean'), 1e-20); u = 1 / d; u /= u.sum(axis=1, keepdims=True)
        lab = u.argmax(axis=1)
        if len(np.unique(lab)) < 2: continue
        rg = np.random.default_rng(42)
        mu = np.unique(np.r_[rg.choice(len(x), size=min(len(x), 1200), replace=False), [np.flatnonzero(lab == c)[0] for c in np.unique(lab)]])
        cand.append((k, silhouette_score(x[mu], lab[mu]), davies_bouldin_score(x, lab), calinski_harabasz_score(x, lab), u.max(axis=1)))
    if not cand: continue
    t = pd.DataFrame([c[1:4] for c in cand])
    i = (t[0].rank(ascending=False) + t[1].rank() + t[2].rank(ascending=False)).idxmin()
    te.loc[g.index, 'frontera'] = cand[i][4] < .6; te.loc[g.index,'umax']=cand[i][4]
te['sin_membresia'] = te.frontera.isna(); te['frontera'] = te.frontera.eq(True)
print('frontera', int(te.frontera.sum()), 'sin membresía', int(te.sin_membresia.sum()), flush=True)

# ---------------- acciones ----------------
meses = cm[(cm.mes < '2025')].groupby('codigo').mes.nunique()
te['meses'] = meses.reindex(te.index).fillna(0)
te['protegido'] = te.asociado_A_lift3 | te.frontera | te.estrategico | te.sin_membresia
def clasificar(b, col, alto=80, medio=50, bajo=30):
    IP = 100 * b.groupby('dep')[col].rank(method='average', pct=True)
    return IP, np.select([b.meses.lt(12), IP.ge(alto), IP.ge(medio) & b.tendencia.gt(0) & b.p.lt(.05),
                          IP.ge(bajo) & b.tendencia.le(0), IP.lt(bajo) & ~b.protegido & b.tendencia.le(0)],
                         ['Novedad', 'Núcleo', 'Crecimiento', 'Mantener', 'Candidato a salida'], default='Revisar')
te['IP'], te['accion'] = clasificar(te, 'M0')
te['IP_M4'], te['accion_M4'] = clasificar(te, 'M4')
s = te.sort_index().sort_values('venta_futura', kind='stable'); pos = s.groupby('dep').cumcount()
te['tercil'] = (1 + (3 * pos // s.groupby('dep').dep.transform('size'))).astype(int)
for col in ['accion', 'accion_M4']:
    ct = pd.crosstab(te[col], te.tercil)
    v = np.sqrt(chi2_contingency(ct, correction=False).statistic / (ct.values.sum() * (min(ct.shape) - 1)))
    nuc = ct.loc['Núcleo']; sal = ct.loc['Candidato a salida']
    print(col, dict(te[col].value_counts()), 'núcleo en tercil 3', int(nuc[3]), round(100*nuc[3]/nuc.sum(),2),
          'salida en tercil 1', int(sal[1]), round(100*sal[1]/sal.sum(),2), 'V', round(v,3), flush=True)
    ct.to_csv(OUT + f'contingencia_{col}.csv')

te.to_pickle(OUT + 'te.pkl'); zte.to_pickle(OUT+'zte.pkl'); ztr.to_pickle(OUT+'ztr.pkl'); tr.to_pickle(OUT+'tr.pkl'); contrib.to_pickle(OUT + 'contrib.pkl')
json.dump({'C': best[1], 'F1val': best[0]}, open(OUT + 'm4.json', 'w'))
print('listo', flush=True)
