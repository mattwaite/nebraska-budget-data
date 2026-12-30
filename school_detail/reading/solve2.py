"""Pages the first pass could not prove: add Apple's reader, then let the sums decide."""
import csv,json,os
from collections import defaultdict,Counter
from concurrent.futures import ThreadPoolExecutor
import sch_vision as V,sch_grid as G,sch_funds as F,sch_solve as X,sch_ocr as O
chk={os.path.basename(r['report_link']):r for r in csv.DictReader(open('../../validation/school_filings_2025_check.csv'))}
R=json.load(open('sch_solved.json')); by=defaultdict(list)
for r in R: by[(r[0],r[2])].append(r)
jobs=[]
for f in chk:
    if f.startswith('Learning_Comm'): continue
    for i,y in enumerate(X.YEARS[::-1]):
        v=by.get((f,y),[])
        if any(not r[4] for r in v): continue
        jobs+=[(f,r[1],y) for r in v] or [(f,p,y) for p in range(2+i,5+i)]
def go(j):
    f,p,y=j
    try:
        s=float(chk[f]['budget_filing']); vs=[V.vis(f,p),V.vis(f,p,220,True),V.vis(f,p,300)]
        if not any(k[2]==y for k in []) and not by.get((f,y)) and F.kind(vs[0]['words'])!=y: return j,None,['other page: %s'%F.kind(vs[0]['words'])],'skip'
        reads=[]; g=None
        for v in vs:
            g=G.grid(v,y) or g
            if G.grid(v,y): reads.append(G.tidy(G.place(v['words'],G.grid(v,y),3300,y)))
        for t in reads:
            T,b,fx=X.judge(t,y,s)
            if not b: return j,T,b,'apple alone'
        if not g: return j,None,['no grid'],''
        d=O.page_words(f,p,300,6); k=d['size'][0]/3300
        gg=dict(g,cols=[c*k for c in g['cols']],ys=[c*k for c in g['ys']],x0=g['x0']*k)
        reads.append(G.tidy(G.place(d['words'],gg,d['size'][0],y)))
        for dpi,psm in((300,6),(400,6),(350,4)):
            if os.path.exists(f'{O.W}{f}.{p}.strip{dpi}_{psm}.json'): reads.append(G.tidy(G.place_strips(G.strips(f,p,gg,3300,dpi,psm),gg,y)))
        m=X.merge(reads,y)
        if m is None: return j,None,['nothing'],''
        T,b,fx=X.judge(m,y,s); return j,T,b,'combined'
    except Exception as e: return j,None,['error '+repr(e)[:90]],''
if __name__=='__main__':
    with ThreadPoolExecutor(6) as ex: Q=list(ex.map(go,jobs))
    json.dump(Q,open('sch_solved2.json','w'))
    done={(j[0],j[2]) for j,T,b,h in Q if T and not b}
    print(len(jobs),'pages;',len(done),'more tables proved', Counter(h for j,T,b,h in Q if T and not b))
    for j,T,b,h in Q:
        if (j[0],j[2]) not in done and h!='skip': print(j[2][2:4],j[0][:28],j[1],len(b),[x[:58] for x in b[:2]])
    print('missing',{(j[0][:24],j[2][:4]) for j,T,b,h in Q}-{(j[0][:24],j[2][:4]) for j,T,b,h in Q if h!='skip'})
