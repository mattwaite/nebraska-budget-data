"""Name rows by their place on the form, when the printed label did not read."""
import json,os
import sch_ocr as O, sch_grid as G, sch_vision as V, sch_funds as F
def grids(f,p,y):
    d=O.page_words(f,p,300,6); g=G.grid(d,y); out=[]
    if g: out.append(G.place(d['words'],g,d['size'][0],y))
    v=V.vis(f,p); g=G.grid(v,y)
    if g: out.append(G.place(v['words'],g,3300,y))
    return out
def fix(a):
    f,p,y,T=a; odd=[n for n in T if n.startswith('Other')]
    if not odd: return f,p,y,T,[]
    log=[]; pl=grids(f,p,y)
    for n in odd:
        r=T[n]; best=(0,None)
        for P in pl:
            for m,q in P.items():
                if m=='TOTAL' or m=='General': continue
                hit=sum(1 for c in ('beg','pre','res','spend','end','req') if r.get(c) and q.get(c) and abs(r[c]-q[c])<1)
                if hit>best[0]: best=(hit,m)
        m=best[1]
        if m and m!='Other fund: not named' and m not in T: T={(m if k==n else k):v for k,v in T.items()}; log.append((n,m,best[0]))
        elif m=='Other fund: not named': T={(m if k==n else k):v for k,v in T.items()}; log.append((n,'really unnamed',best[0]))
        else: log.append((n,'UNRESOLVED %s'%(m,),best[0],[r.get('spend'),r.get('res')]))
    return f,p,y,T,log
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    from collections import Counter
    import assemble as A
    by=A.load(); jobs=[(f,p,y,t[0]) for (f,y),v in by.items() for p,t in v.items() if t[1]=='software']
    with ProcessPoolExecutor(10) as ex: R=list(ex.map(fix,jobs,chunksize=4))
    json.dump(R,open('sch_named.json','w'))
    print(Counter(l[1].split(' ')[0] if 'UNRES' in l[1] else l[1] for r in R for l in r[4]))
    for r in R:
        for l in r[4]:
            if 'UNRES' in l[1] or 'really' in l[1]: print(r[0][:26],r[1],r[2][:4],l[0][:30],l[1:],r[3].get('Other fund: not named',{}).get('spend'))
