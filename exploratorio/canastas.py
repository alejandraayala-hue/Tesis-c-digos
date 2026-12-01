"""Reglas entre dos productos con Apriori o FP-Growth, a profundidad dos."""
import csv
import io
import math
import random
from collections import Counter, defaultdict
from contextlib import contextmanager
from itertools import combinations
from pathlib import Path
from zipfile import ZipFile

@contextmanager
def abrir(origen, nombre):
    origen = Path(origen)
    if origen.is_dir():
        with (origen / nombre).open(encoding="utf-8-sig", newline="") as f:
            yield f
    else:
        with ZipFile(origen) as z, z.open(nombre) as raw, io.TextIOWrapper(raw, encoding="utf-8-sig", newline="") as f:
            yield f

def leer_canastas(origen, anio, por_mes=250, semilla=42):
    """Muestra uniforme sin reposición dentro de cada mes. None usa todos."""
    if por_mes is not None and por_mes < 1:
        raise ValueError("por_mes debe ser positivo o None")
    rng = random.Random(semilla)
    muestra, total = defaultdict(list), Counter()
    with abrir(origen, f"control_tickets_{anio}.csv") as f:
        for r in csv.DictReader(f):
            if r["resultado"] != "conciliada":
                continue
            mes = r["mes"]
            total[mes] += 1
            if por_mes is None or len(muestra[mes]) < por_mes:
                muestra[mes].append(r["id_factura"])
            else:
                j = rng.randrange(total[mes])
                if j < por_mes:
                    muestra[mes][j] = r["id_factura"]
    cestas = {i:set() for ids in muestra.values() for i in ids}
    with abrir(origen, f"detalles_{anio}.csv") as f:
        for r in csv.DictReader(f):
            if r["id_factura"] in cestas and float(r["cantidad"]) > 0:
                cestas[r["id_factura"]].add(r["cod_producto"])
    if not cestas:
        raise ValueError("El período no tiene tickets conciliados")
    return list(cestas.values()), [(m,total[m],len(muestra[m])) for m in sorted(total)]

def contar_fp(cestas, frecuentes):
    # Árbol de prefijos. El contador de cada nodo aporta a todos sus pares
    # con ancestros: equivale a contar los prefijos condicionales de longitud 1.
    raiz = {}
    for cesta in cestas:
        hijos = raiz
        for p in sorted(cesta & frecuentes.keys(), key=lambda x:(-frecuentes[x],x)):
            nodo = hijos.setdefault(p, [0, {}])
            nodo[0] += 1
            hijos = nodo[1]
    pares = Counter()
    pendientes = [(raiz, ())]
    while pendientes:
        hijos, prefijo = pendientes.pop()
        for p,(n,ramas) in hijos.items():
            for a in prefijo:
                pares[tuple(sorted((a,p)))] += n
            pendientes.append((ramas,prefijo+(p,)))
    return pares

def reglas(cestas, metodo="apriori", soporte=0.0005, confianza=0.1, lift_min=1.5):
    if not cestas or not 0 < soporte <= 1 or not 0 <= confianza <= 1 or lift_min < 0:
        raise ValueError("Revisá las canastas y los umbrales")
    n = len(cestas)
    minimo = math.ceil(n * soporte)
    conteos = Counter(p for c in cestas for p in c)
    frecuentes = {p:v for p,v in conteos.items() if v >= minimo}
    if metodo == "apriori":
        # Nivel 1: poda por soporte individual. Nivel 2: pares candidatos observados.
        pares = Counter(par for c in cestas for par in combinations(sorted(c & frecuentes.keys()),2))
    elif metodo == "fpgrowth":
        pares = contar_fp(cestas, frecuentes)
    else:
        raise ValueError("Elegí apriori o fpgrowth")
    salida = []
    for (a,b),v in pares.items():
        if v < minimo:
            continue
        for x,y in [(a,b),(b,a)]:
            conf = v / conteos[x]
            lift = conf / (conteos[y] / n)
            if conf >= confianza and lift >= lift_min:
                salida.append((x,y,v,n,v/n,conf,lift))
    return sorted(salida,key=lambda r:(-r[2],r[0],r[1]))
