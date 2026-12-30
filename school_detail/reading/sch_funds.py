"""Fund tables: pick each year's page, assign cells to columns, prove the sums.

A figure is only repaired when its row's sum and its column's sum both give the same answer.
"""
import csv,glob,json,os,re,sys
from collections import defaultdict,Counter
import sch_parse as P
S=P.S
A=['beg','pre','tax','res','sped','non','spend','reserve','req']; B=['beg','pre','tax','res','sped','non','spend','end']
def kind(words):
    t=' '.join(w[0] for w in sorted(words,key=lambda w:(round(w[2]/18),w[1])))
    head=t[:1500]
    if re.search(r'2023\s*.?\s*2024\s+ACTUAL',head): return '2023-2024'
    if re.search(r'2024\s*.?\s*2025\s+ACTUAL',head): return '2024-2025'
    if re.search(r'2025\s*.?\s*2026\s+BUDGET|ADOPTED',head): return '2025-2026'
    if re.search(r'BEGINNING|DISBURSE',head) and not re.search(r'CORRESPOND|GROWTH|Schedule',head):
        if re.search(r'ESTIMATED|2024.{0,3}2025',head): return '2024-2025'
        if re.search(r'2023.{0,3}2024|ACTUAL',head): return '2023-2024'
        if re.search(r'NECESSARY|REQUIREMENTS',head): return '2025-2026'
    return None
TA=[633,953,1273,1589,1913,2233,2553,2873,3192]; TB=[834,1184,1511,1834,2164,2491,2817,3143]
def fit(edges,W,tmpl):
    """Slide and stretch the form's known column layout onto the figures found."""
    best=(0,0,None); e=sorted(edges); u=[x for i,x in enumerate(e) if not i or x-e[i-1]>4]
    for sc in [x/200*W/3300 for x in range(176,226)]:
        off=[(x-t*sc) for x in u for t in tmpl]
        for o in set(round(x/6)*6 for x in off):
            if abs(o)>W*.12: continue
            cs=[t*sc+o for t in tmpl]; d=[min(abs(c-x) for c in cs) for x in e]
            h=sum(v<W*.006 for v in d); q=(h,-sum(min(v,40) for v in d))
            if q>best[:2]: best=q+(cs,)
    return best[2],best[0]
def table(d,year):
    W=d['size'][0]; R=P.parse(d['words'],W); names=A if year=='2025-2026' else B
    g=[i for i,r in enumerate(R) if r[1]=='General']; t=[i for i,r in enumerate(R) if r[1]=='TOTAL']
    if not t: return None,'no total row'
    if not g: g=[i for i,r in enumerate(R) if r[1]=='Depreciation' and i and len(R[i-1][3])>5]; g=[i-1 for i in g]
    if not g: return None,'no general row'
    g=g[0]; t=[i for i in t if i>g]
    if not t: return None,'no total row'
    t=t[0]
    cols,hits=fit([c[2] for r in R[g:t+1] for c in r[3]],W,TA if year=='2025-2026' else TB)
    if cols is None or hits<12: return None,'columns unclear'
    out={}
    def put(r,name):
        row=out.setdefault(name,{})
        for v,a,b in r[3]:
            i=min(range(len(cols)),key=lambda i:abs(cols[i]-b))
            if abs(cols[i]-b)<W*.022:
                if row.get(names[i]) and v and row[names[i]]!=v: row['_clash']=1
                if v or names[i] not in row: row[names[i]]=v
    n=0
    for i in range(g,t+1):
        r=R[i]
        name='General' if i==g else r[1]
        if name is None:
            if not any(c[0] for c in r[3]): continue
            # figures printed between the two lines of a long fund name
            near=[q for q in R[g:t+1] if q[1]=='Qualified Capital Purpose Undertaking']
            if near and min(q[0] for q in near)-30<=r[0]<=max(q[0] for q in near)+30 and not any(any(c[0] for c in q[3]) for q in near): name='Qualified Capital Purpose Undertaking'
            else: n+=1; name='Other fund: '+(re.sub(r'[^A-Za-z &/-]','',r[2]).strip() or 'not named')+(' %d'%n if n>1 else '')
        put(r,name)
    return out,''
def prove(T,year,state=None):
    """Repairs in place. Returns list of problems."""
    names=A if year=='2025-2026' else B; tot=T.get('TOTAL',{}); funds=[k for k in T if k!='TOTAL']; fixed=[]; bad=[]
    def rowval(r,c):
        g=lambda k:r.get(k,0) or 0
        if c=='res': return g('pre')+g('tax')
        if c=='pre': return g('res')-g('tax')
        if c=='tax': return g('res')-g('pre')
        if year=='2025-2026':
            if c=='spend': return g('req')-g('reserve')
            if c=='reserve': return g('req')-g('spend')
            if c=='req': return g('spend')+g('reserve')
        else:
            if c=='spend': return g('res')-g('end')
            if c=='end': return g('res')-g('spend')
    for c in ('pre','tax','res','spend')+(('reserve','req') if year=='2025-2026' else ('end',)):
        s=sum(T[f].get(c,0) or 0 for f in funds)
        if tot.get(c) is None or abs(s-tot[c])>2:
            # one funds cell wrong?
            hit=[]
            if tot.get(c) is not None:
                for f in funds:
                    want=round((T[f].get(c,0) or 0)+tot[c]-s,2)
                    if abs(want-rowval(T[f],c))<=1.01: hit.append((f,want))
            if len(hit)==1: fixed.append((hit[0][0],c,T[hit[0][0]].get(c),hit[0][1])); T[hit[0][0]][c]=hit[0][1]
            elif abs(rowval(tot,c)-s)<=1.01: fixed.append(('TOTAL',c,tot.get(c),s)); tot[c]=s
            else: bad.append('%s adds to %.2f, total %s'%(c,s,tot.get(c)))
    for f in funds+['TOTAL']:
        r=T[f]
        g=lambda k:r.get(k,0) or 0
        if abs(g('pre')+g('tax')-g('res'))>2: bad.append(f+': money in')
        if year=='2025-2026':
            if abs(g('spend')+g('reserve')-g('req'))>2: bad.append(f+': requirements')
            if abs(g('res')-g('req'))>2: bad.append(f+': not balanced')
        elif abs(g('res')-g('spend')-g('end'))>2: bad.append(f+': ending balance')
        if r.get('_clash'): bad.append(f+': two figures in one cell')
    G=T['General']
    if abs((G.get('sped') or 0)+(G.get('non') or 0)-(G.get('spend') or 0))>2: bad.append('General: special education split')
    return bad,fixed
def main():
    chk={os.path.basename(r['report_link']):r for r in csv.DictReader(open('../../validation/school_filings_2025_check.csv'))}
    by=defaultdict(list)
    for p in glob.glob(S+'sch_words/*.300.6.c.json'):
        f,pg=re.match(r'(.*\.pdf)\.(\d+)\.300',os.path.basename(p)).groups(); by[f].append((int(pg),p))
    res={}; tally=defaultdict(Counter)
    for f in sorted(by):
        state=float(chk[f]['budget_filing']) if f in chk else None
        res[f]={}
        for y in ('2023-2024','2024-2025','2025-2026'):
            cand=[]
            for pg,p in sorted(by[f]):
                d=json.load(open(p))
                if pg==1 or kind(d['words'])!=y: continue
                T,why=table(d,y)
                if T is None: cand.append((9,pg,None,[why],[])); continue
                bad,fixed=prove(T,y)
                if y=='2025-2026' and abs((T['TOTAL'].get('spend') or 0)-state)>2: bad.append('total is not the filed budget %s'%state)
                cand.append((len(bad),pg,T,bad,fixed))
            cand.sort(key=lambda c:c[:2])
            res[f][y]=[dict(page=c[1],table=c[2],bad=c[3],fixed=c[4]) for c in cand]
            tally[y]['none' if not cand else 'proved' if not cand[0][3] else 'problem']+=1
    json.dump(res,open(S+'sch_fund_tables.json','w'),indent=0)
    for y in tally: print(y,dict(tally[y]),'several pages:',sum(len(res[f][y])>1 for f in res))
    return res
if __name__=='__main__':
    r=main(); print('filings',len(r)); k=0
    c=Counter(b.split(' adds')[0] for f in r for y in r[f] if r[f][y] for b in r[f][y][0]['bad']); print(c.most_common(25))
    for f in r:
        for y in r[f]:
            if r[f][y] and r[f][y][0]['bad'] and k<14: k+=1; print(f[:34],y,r[f][y][0]['page'],r[f][y][0]['bad'][:3])
            elif not r[f][y] and k<14: k+=1; print(f[:34],y,'NO PAGE')
