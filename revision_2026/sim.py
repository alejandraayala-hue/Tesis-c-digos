import re
def partes(e,d,s):
    if not re.fullmatch(r"-?\d+",e) or not re.fullmatch(r"\d{%d}"%s,d): raise ValueError
    return int(e+d)
def numero(t,s):
    if not re.fullmatch(r"-?\d+([.,]\d{1,%d})?"%s,t): raise ValueError
    a,_,f=t.replace(',','.').partition('.'); return partes(a,f.ljust(s,'0'),s)
def decodificar(c,esc):
    if len(c)==len(esc): return tuple(numero(x,e) for x,e in zip(c,esc))
    op={0:[()]}
    for e in esc:
        sig={}
        for i,pre in op.items():
            if i>=len(c): continue
            lec=[]
            if c[i]=="0": lec.append((i+1,0))
            if i+1<len(c):
                try: lec.append((i+2,partes(c[i],c[i+1],e)))
                except ValueError: pass
            for fin,v in lec: sig.setdefault(fin,[]).extend(p+(v,) for p in pre)
        op=sig
    sol=set(op.get(len(c),[]))
    if len(sol)!=1: raise ValueError('ambiguo %d'%len(sol))
    return sol.pop()
