import json,re,collections
from match import aid,paid
from ids import m
M=json.load(open('names.json')); J={f:p for f,p in json.load(open('boxjobs.json'))}
o=json.load(open('afr.json')); mvp={a:v for a,c,v in o['2024']['rows'] if c=='01-1-01125-000'}
def num(s):
    s=re.sub(r'[\s$()|_]','',s); s=re.sub(r'[.,]\d\d$','',s) if re.search(r'[.,]\d\d$',s) else s
    t=re.sub(r'[.,]','',s); return int(t) if t.isdigit() else 0 if t in('-','–','—') else None
def lines(W):
    # join pieces that sit close together on a row
    W=sorted(W,key=lambda w:(round((w[2]+w[4])/2/25),w[1])); out=[]
    for w in W:
        if out and abs((out[-1][2]+out[-1][4]-w[2]-w[4])/2)<18 and 0<=w[1]-out[-1][3]<14 and re.search(r'\d',w[0]): out[-1]=[out[-1][0]+w[0],out[-1][1],min(out[-1][2],w[2]),w[3],max(out[-1][4],w[4])]
        else: out.append(list(w))
    return out
def read():
    X={}
    for n,f in M.items():
        if f not in J: continue
        d=json.load(open('boxw/%s.%d.json'%(f,J[f]))); w,h=d['size']
        mv=[x for x in d['v'] if re.search(r'MOTOR|VEHICLE',x[0])]; ce=[x for x in d['v'] if re.search('CERTIF|STATE AID',x[0])]
        a=(mv+ce)[0] if mv or ce else None; r={}
        for e in ('v','t','t11'):
            c={'aid':[],'mv':[]}
            if a:
                y=a[4]
                for q in lines(d[e]):
                    cy=(q[2]+q[4])/2
                    if y<cy<y+h*.10 and q[3]<w*.80:
                        v=num(q[0])
                        if v is None or (v==0 and e!='v'): continue
                        c['aid' if q[3]<w*.44 else 'mv'].append(v)
            r[e]={k:(max(v) if v else None) for k,v in c.items()}
        X[n]=r
    return X
if __name__=='__main__':
    X=read(); q=collections.Counter(); B=[]
    for n,r in X.items():
        i=m[n]; ids=[i]+(['76-0068-000'] if n.startswith('Exeter') else [])
        pd=sum(paid[x][2] for x in ids); ca=sum(float(aid[x]['M']) for x in ids); mp=sum(mvp.get(x,0) for x in ids)
        A=[r[e]['aid'] for e in r]; V=[r[e]['mv'] for e in r]
        sa='paid' if any(z is not None and abs(z-pd)<=1 for z in A) else 'calc' if any(z is not None and abs(z-ca)<=1 for z in A) else 'other'
        va=[z for z in V if z is not None]; two=max([va.count(z) for z in va] or [0])>=2; best=max(va,key=va.count) if va else None
        okv=two and mp and .5<best/mp<1.7
        q['aid '+sa]+=1; q['mv two readers' if two else 'mv not agreed']+=1; q['mv near last year' if okv else 'mv look']+=1
        if sa=='other' or not okv: B.append((n[:36],sa,A,int(pd),int(ca),'MV' if not okv else 'mvok',V,int(mp)))
    print(q); [print(*b) for b in B]
