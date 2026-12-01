"""Sensibilidad de la comparacion de modelos a la variable objetivo.
Entrada: tabla por producto (universo 2024) con dep, V y F de 2024, venta_futura y
tickets_futuros de 2025, ycont (contribucion compuesta) y los puntajes M2EQ y M4.
Uso: python3 sensibilidad_objetivo.py trabajo/evaluacion_2024.csv"""
import sys
import numpy as np
import pandas as pd
from scipy.stats import spearmanr, wilcoxon

te = pd.read_csv(sys.argv[1], index_col='codigo')
modelos = {'M0 venta': te.V, 'Ranking por frecuencia': te.F,
           'M2-EQ': te.M2EQ, 'M4 logistica': te.M4}
ganancias = {'venta': te.venta_futura, 'frecuencia': te.tickets_futuros}
deps = te.groupby('dep').groups


def top(score, ix):
    k = int(np.ceil(0.2 * len(ix)))            # cupo del 20 % por departamento
    return score[ix].sort_values(ascending=False, kind='stable').index[:k]


def ndcg(score, gan, ix):
    o = top(score, ix)
    d = 1 / np.log2(np.arange(2, len(o) + 2))
    ideal = (np.sort(gan[ix].values)[::-1][:len(o)] * d).sum()
    return (gan[o].values * d).sum() / ideal if ideal > 0 else np.nan


filas, por_dep = [], {}
for gn, g in ganancias.items():
    for mn, s in modelos.items():
        sel = [i for ix in deps.values() for i in top(s, ix)]
        cap = np.array([g[top(s, ix)].sum() / g[ix].sum() for ix in deps.values()])
        por_dep[(gn, mn)] = cap
        filas.append([gn, mn, 100 * g[sel].sum() / g.sum(),
                      np.nanmean([ndcg(s, g, ix) for ix in deps.values()])])
print(pd.DataFrame(filas, columns=['ganancia', 'modelo', 'captura', 'ndcg']).round(3))

# Precision sobre la contribucion compuesta (tercio superior = 20 % superior)
for mn, s in modelos.items():
    hits = sum(len(set(top(s, ix)) & set(top(te.ycont, ix))) for ix in deps.values())
    n = sum(len(top(s, ix)) for ix in deps.values())
    print(mn, 'precision', round(100 * hits / n, 2))

# Comparacion por departamento frente a M0 (Wilcoxon bilateral)
for gn in ganancias:
    b = por_dep[(gn, 'M0 venta')]
    for mn in list(modelos)[1:]:
        a = por_dep[(gn, mn)]
        print(gn, mn, 'gana', (a > b).sum(), 'pierde', (a < b).sum(),
              'p', round(wilcoxon(a, b).pvalue, 4))

# Persistencia de la venta entre 2024 y 2025 dentro de cada departamento
rho = [spearmanr(te.V[ix], te.venta_futura[ix]).statistic
       for ix in deps.values() if len(ix) > 20]
print('Spearman mediano venta 2024-2025', round(np.median(rho), 3))
