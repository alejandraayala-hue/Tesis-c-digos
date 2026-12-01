import sys,subprocess
from pathlib import Path
from decimal import Decimal
import pandas as pd
import numpy as np
out=Path(__file__).resolve().parent
tmp=Path(sys.argv[1])
ref=pd.read_csv('Tesis_limpieza/controles/control_mensual.csv',sep=';',dtype=str)
for year in [2023,2024]:
    folder=tmp/str(year)
    control=pd.read_csv(folder/'control.tsv',sep='\t')
    esperado=ref[ref.mes.str.startswith(str(year))].sort_values('mes')
    assert len(control)==len(esperado)==12
    for k in ['registradas','conciliadas','lineas']:
        assert list(control[k])==list(esperado[k].astype(int))
    assert list(control.conciliado_cent)==[int(Decimal(s.replace(',','.'))*100) for s in esperado.conciliado_Gs]
    control.insert(0,'periodo',esperado.mes.to_list());control.to_csv(out/f'control_{year}.csv',index=False)
    base=pd.read_csv(f'paso_4/matriz_{year}.csv.gz',sep=';',decimal=',',dtype={'codigo':str}).set_index('codigo')
    (folder/'candidatos.txt').write_text('\n'.join(base.index))
    # Solo se excluyen del denominador tickets íntegramente de apertura.
    with (folder/'cestas.txt').open() as datos, (folder/'compras.txt').open('w') as dest:
        total=solo=mixtos=0
        for linea in datos:
            art=set(linea.split());total+=1
            if art=={'0'}:solo+=1;continue
            mixtos+=int('0' in art);dest.write(linea)
    assert total==control.conciliadas.sum()
    pd.DataFrame([dict(anio=year,conciliados=total,solo_apertura=solo,mixtos=mixtos,compras=total-solo)]).to_csv(out/f'movimientos_{year}.csv',index=False)
    subprocess.run([str(tmp/'fp_pares'),str(folder/'compras.txt'),str(folder/'candidatos.txt'),str(folder/'pares.csv')],check=True)
    r=pd.read_csv(folder/'pares.csv',dtype={'X':str,'Y':str})
    assert (r.tickets==total-solo).all()
    for k in ['X','Y']:
        assert (r[k].map(base.frecuencia)==r['freq_'+k]).all()
    r['soporte']=r.juntos/r.tickets;r['confianza']=r.juntos/r.freq_X;r['lift']=r.confianza/(r.freq_Y/r.tickets)
    r['nombre_X']=r.X.map(base.nombre);r['nombre_Y']=r.Y.map(base.nombre)
    ci=pd.Series(0.,index=base.index);band=pd.Series(False,index=ci.index)
    for x,y in [('X','Y'),('Y','X')]:
        sub=r[r[y].map(base.ABC)=='A']
        ci=ci.add((sub.soporte*np.log(sub.lift)).groupby(sub[x]).sum(),fill_value=0)
        band.loc[sub.loc[sub.lift>=3,x].unique()]=True
    r.sort_values(['juntos','X','Y'],ascending=[False,True,True]).to_csv(out/f'reglas_{year}.csv',index=False)
    pd.DataFrame({'CI':ci,'asociado_A_lift3':band}).to_csv(out/f'indice_{year}.csv',index_label='codigo')
    print(year,len(r),ci.gt(0).sum(),control.conciliadas.sum())
