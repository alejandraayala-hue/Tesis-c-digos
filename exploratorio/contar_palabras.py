"""Cuenta palabras visibles de la sección y de las figuras. Omite los entornos table."""
from pathlib import Path
import argparse
import re

def contar(texto):
    texto=re.sub(r'\\begin\{table\*?\}.*?\\end\{table\*?\}', ' ', texto, flags=re.S)
    texto=re.sub(r'\\includegraphics(?:\[[^\]]*\])?\{[^}]*\}|\\label\{[^}]*\}|\\(?:begin|end)\{[^}]*\}(?:\[[^\]]*\])?', ' ',texto)
    texto=re.sub(r'\\ref\{[^}]*\}', '1',texto)
    texto=re.sub(r'\\[A-Za-z]+\*?', ' ',texto)
    return len(re.findall(r'[^\W_]+(?:[.,][0-9]+)*',texto,re.UNICODE))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('archivos',type=Path,nargs='+');args=p.parse_args()
    for f in args.archivos:print(f.name,contar(f.read_text(encoding='utf-8')))
