"""Reproduce el control de las dos matrices 3 x 3 del cuestionario confirmado."""
import numpy as np

dimensiones = [[1, 1/8, 5], [8, 1, 7], [1/5, 1/7, 1]]
dinamica = [[1, 8, 9], [1/8, 1, 1], [1/9, 1, 1]]
for bloque, matriz in [('Dimensiones', dimensiones), ('Dinamica', dinamica)]:
    lambda_max = np.linalg.eigvals(matriz).real.max()
    indice = (lambda_max - 3) / 2
    razon = indice / 0.58
    print(f'{bloque}: RC = {razon:.6f}; cumple el umbral: {razon < 0.10}')
