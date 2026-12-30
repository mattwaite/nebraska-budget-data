"""Fund tables for every filing. python sch_solve.py -> sch_solved.json"""
import csv,glob,itertools,json,os,re,sys,copy
from collections import defaultdict,Counter
from concurrent.futures import ProcessPoolExecutor
import sch_grid as G,sch_funds as F,sch_ocr as O
S=O.S; YEARS=('2023-2024','2024-2025','2025-2026')
def total(T,c): return (T['TOTAL'].get(c) or 0)
def variants(v):
    """Grid lines sometimes read as an extra first digit, or a minus sign or bracket."""
    out=[v]; 
    if v:
        s='%.2f'%abs(v)
        if len(s)>5: out.append(float(s[1:]))
        out.append(-v)
    return out
def rowopts(reads,names,year):
    adopted=year=='2025-2026'; use=[c for c in names if c not in('beg','sped','non')]; o={}
    for c in use:
        cnt=Counter()
        for r in reads:
            x=r.get(c)
            if x is None: cnt[0]+=.4; continue
            for k,v in enumerate(variants(x)): cnt[round(v,2)]+=1 if k==0 else .25 if k==1 else .1
        o[c]=cnt.most_common(7)
    good=[]
    for combo in itertools.product(*[o[c] for c in use]):
        g={c:x[0] for c,x in zip(use,combo)}
        if abs(g['pre']+g['tax']-g['res'])>1.01: continue
        if adopted:
            if abs(g['spend']+g['reserve']-g['req'])>1.01 or abs(g['res']-g['req'])>1.01: continue
        elif abs(g['res']-g['spend']-g['end'])>1.01: continue
        good.append((sum(x[1] for x in combo),g))
    good.sort(key=lambda x:-x[0]); return good[:6]
def merge(reads,year):
    names=F.A if year=='2025-2026' else F.B; opts={}; checks=[c for c in names if c not in('beg','sped','non')]
    rows=[n for n in G.ROWS if any(n in t for t in reads)]
    for n in rows:
        rs=[t.get(n,{}) for t in reads]; opts[n]=rowopts(rs,names,year)
        if not opts[n]:
            opts[n]=[(0,{c:Counter(r.get(c) or 0 for r in rs).most_common(1)[0][0] for c in checks})]
    if 'TOTAL' not in opts or 'General' not in opts: return None
    funds=[n for n in rows if n!='TOTAL']; best=None
    def score(ch): return sum(abs(sum(ch[n][1][c] for n in funds)-ch['TOTAL'][1][c])<=2 for c in checks)
    base={n:opts[n][0] for n in rows}; cands=[base]
    for n in rows:
        for o in opts[n][1:]: cands.append({**base,n:o})
    for a,b in itertools.combinations(rows,2):
        for x in opts[a][1:4]:
            for y in opts[b][1:4]: cands.append({**base,a:x,b:y})
    best=max(cands,key=lambda ch:(score(ch),sum(v[0] for v in ch.values())))
    T={n:dict(v[1]) for n,v in best.items()}
    for n in rows:
        b=Counter(t[n]['beg'] for t in reads if n in t and t[n].get('beg') is not None)
        if b: T[n]['beg']=b.most_common(1)[0][0]
    # special education split, General Fund only
    pairs=Counter()
    for m in ('General','TOTAL'):
        A=Counter(); B=Counter()
        for t in reads:
            for c,q in(('sped',A),('non',B)):
                v=t.get(m,{}).get(c)
                if v is not None:
                    for k,x in enumerate(variants(v)[:2]): q[x]+=1 if k==0 else .25
        A[0]+=.1;B[0]+=.1
        for a in A:
            for b in B:
                if abs(a+b-T['General']['spend'])<=1.01 : pairs[(a,b)]+=A[a]+B[b]
    if pairs: T['General']['sped'],T['General']['non']=pairs.most_common(1)[0][0]
    return G.tidy(T)
def judge(T,year,state):
    T=copy.deepcopy(T); bad,fixed=F.prove(T,year)
    if year=='2025-2026' and state is not None and abs(total(T,'spend')-state)>2: bad.append('total is not the filed budget')
    return T,bad,fixed
def one(a):
    f,p,y,state=a
    try:
        d=O.page_words(f,p,300,6); W=d['size'][0]
        T0,_=F.table(d,y); reads=[]
        if T0:
            T0={('Other fund: not named' if n.startswith('Other') else n):r for n,r in T0.items()}; reads.append(G.tidy(T0))
        g=G.grid(d,y)
        if g: reads.append(G.tidy(G.place(d['words'],g,W,y)))
        for t in reads:
            T,bad,fx=judge(t,y,state)
            if not bad: return f,p,y,T,bad,fx,'first read'
        if not g:
            d4=O.page_words(f,p,400,6); g=G.grid(d4,y)
            if not g: return f,p,y,None,['no grid'],[],''
            g=dict(g,cols=[c*.75 for c in g['cols']],ys=[c*.75 for c in g['ys']],x0=g['x0']*.75)
            reads.append(G.tidy(G.place(d['words'],g,W,y)))
        for dpi,psm in((300,6),(400,6),(350,4)):
            reads.append(G.tidy(G.place_strips(G.strips(f,p,g,W,dpi,psm),g,y)))
            m=merge(reads,y)
            if not m: continue
            T,bad,fx=judge(m,y,state)
            if not bad: return f,p,y,T,bad,fx,'column reads'
        return (f,p,y,T,bad,fx,'column reads') if m else (f,p,y,None,['nothing read'],[],'')
    except Exception as e: return f,p,y,None,['error '+repr(e)[:120]],[],''
if __name__=='__main__':
    chk={os.path.basename(r['report_link']):r for r in csv.DictReader(open('../../validation/school_filings_2025_check.csv'))}
    assert len(chk)==245
    jobs=[]
    for q in glob.glob(S+'sch_words/*.300.6.c.json'):
        f,p=re.match(r'(.*\.pdf)\.(\d+)\.300',os.path.basename(q)).groups(); p=int(p)
        if p==1: continue
        y=F.kind(json.load(open(q))['words'])
        if y: jobs.append((f,p,y,float(chk[f]['budget_filing'])))
    print('pages',len(jobs),flush=True)
    with ProcessPoolExecutor(10) as ex: R=list(ex.map(one,sorted(jobs),chunksize=2))
    json.dump(R,open(S+'sch_solved.json','w'))
    by=defaultdict(list)
    for r in R: by[(r[0],r[2])].append(r)
    c=Counter()
    for f in chk:
        for y in YEARS:
            v=by.get((f,y)); c[(y,'none' if not v else 'proved' if any(not r[4] for r in v) else 'problem')]+=1
    for k in sorted(c): print(k,c[k])
    print(Counter(r[6] for r in R if not r[4]))
