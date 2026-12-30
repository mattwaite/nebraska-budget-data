import json,assemble as A,eye_check as E
from collections import Counter,defaultdict
by=defaultdict(dict)
for f,p,y,T,l in json.load(open('sch_named.json')):
    T={n:r for n,r in T.items() if n in('General','TOTAL') or any(abs(r.get(c) or 0)>0 for c in('pre','res','spend','end','reserve'))}
    if f.startswith('Morrill') and 'Other fund: not named' in T: T['Qualified Capital Purpose Undertaking']=T.pop('Other fund: not named')
    by[(f,y)][p]=(T,'software')
for (f,y),(p,T,_,_) in E.load().items(): by[(f,y)]={p:(T,'eye')}
if __name__=='__main__':
    q=Counter();kinds=Counter()
    for f in E.chk:
        for a,b in zip(A.Y,A.Y[1:]):
            if (f,a) not in by or (f,b) not in by: continue
            X=[by[(f,a)][k] for k in sorted(by[(f,a)])][0]; Y=[by[(f,b)][k] for k in sorted(by[(f,b)])][0]
            if Y[1]=='eye': q['eye']+=1; continue
            br=A.breaks(X[0],Y[0]); 
            br=[z for z in br]
            swap=len(br)>1 and any(abs(p[1]-r[2])<2 and p[1] for p in br for r in br if p is not r)
            q['match' if not br else 'possible swap' if swap else 'one-off']+=1
            if swap: print('SWAP?',f[:30],a,br)
    print(q)
