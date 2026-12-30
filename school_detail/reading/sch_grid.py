"""Fit the printed form's grid (scale, shift, tilt) to a page, then place every figure in a cell."""
import json,os,re,subprocess,sys,tempfile
import numpy as np
from PIL import Image
import sch_ocr as O, sch_funds as F, sch_parse as P
S=O.S
ROWS=['General','Depreciation','Employee Benefit','Contingency','Activities','School Nutrition','Bond','Special Building','Qualified Capital Purpose Undertaking','Cooperative','Student Fee','Other fund: not named','TOTAL']
LAB=[r'^General$',r'^Deprec',r'^Employ',r'^Conting',r'^Activit',r'^School$',r'^Bond$',r'^Special$',None,r'^Cooper',r'^Student',None,r'^TOTAL$']
YA=[593,664,737,811,882,953,1026,1099,1211,1313,1386,1459,1540]; YB=[619,698,779,865,935,1015,1092,1172,1275,1368,1446,1528,1614]
mid=lambda w:(w[2]+w[4])/2
def grid(d,year):
    W,H=d['size']; ws=[w for w in d['words'] if w[4]-w[2]>8]
    nums=[w for w in ws if re.search(r'\d[\.,]\d\d\)?$|\d,\d',w[0]) and w[1]>W*.1]
    best=None
    for T,Y,which in ((F.TA,YA,'A'),(F.TB,YB,'B')) if year is None else ((F.TA,YA,'A'),) if year=='2025-2026' else ((F.TB,YB,'B'),):
        labs=[]
        tot=[w for w in ws if re.match(r'^TOTAL$',w[0]) and w[1]<W*.12 and any(re.match(r'^ALL$',v[0]) and abs(mid(v)-mid(w))<14 and 0<v[1]-w[3]<60 for v in ws)]
        for i,l in enumerate(LAB):
            if not l: continue
            c=tot if i==12 else [w for w in ws if re.match(l,re.sub(r'^\W+|\W+$','',w[0]),re.I if i<12 else 0) and w[1]<W*.12]
            c=sorted(c,key=mid)
            labs+=[(i,w) for w in c]
        fit=None
        for i,a in labs:
            for j,b in labs:
                if j-i<4: continue
                m=(mid(b)-mid(a))/(Y[j]-Y[i])
                if not .75<m<1.25: continue
                n=sum(abs(mid(a)+m*(Y[k]-Y[i])-mid(w))<14 for k,w in labs)
                if fit is None or n>fit[0]: fit=(n,m,mid(a)-m*Y[i],a[1])
        if not fit or fit[0]<4: continue
        _,m,b,x0=fit; ys=[m*y+b for y in Y]
        near=[w for w in nums if ys[0]-60<mid(w)<ys[-1]+60]
        cols,hits=F.fit([w[3] for w in near],W,T)
        if cols is None or hits<8: continue
        sk=max((sum(min(abs(mid(w)-s*(w[1]-x0)-y) for y in ys)<11 for w in near),-abs(s),s) for s in [k/1000 for k in range(-22,23)])
        q=(hits+sk[0],)
        if best is None or q>best[0]: best=(q,dict(cols=cols,ys=ys,skew=sk[2],x0=x0,which=which))
    return best and best[1]
def place(words,g,W,year):
    names=F.A if year=='2025-2026' else F.B; ys=g['ys']; hgt=(ys[-1]-ys[0])/12; cells={}
    for w in words:
        c=mid(w)-g['skew']*(w[1]-g['x0'])
        i=min(range(13),key=lambda i:abs(ys[i]-c))
        lim=hgt*(.62 if i==8 else .42)
        if abs(ys[i]-c)>lim or not re.search(r'\d',w[0]) or w[3]<g['cols'][0]-W*.09: continue
        j=min((j for j in range(len(names)) if g['cols'][j]+W*.012>=w[3]),default=None)
        if j is None or (j and w[1]<g['cols'][j-1]-W*.006): continue
        cells.setdefault((i,j),[]).append(w)
    out={}
    for (i,j),v in cells.items():
        v.sort(key=lambda w:w[1]); t=''.join(w[0] for w in v)
        x=P.value(t)
        if x is not None: out.setdefault(ROWS[i],{})[names[j]]=x
    for n in ('General','TOTAL'): out.setdefault(n,{})
    return out
def strips(f,p,g,W0,dpi=300,psm=6,pad=0):
    """Read each money column by itself."""
    path=f'{O.W}{f}.{p}.strip{dpi}_{psm}.json'
    if os.path.exists(path): return json.load(open(path))
    k=dpi/300; out=[]
    with tempfile.TemporaryDirectory(dir=S) as d:
        im=O.clean(Image.open(O.render(f,p,dpi,d)))
        c=[x*k for x in g['cols']]; W=im.size[0]; w0=c[1]-c[0]
        im=im.rotate(np.degrees(np.arctan(g['skew'])),resample=Image.BICUBIC,center=(g['x0']*k,g['ys'][0]*k),fillcolor=255)
        top,bot=(g['ys'][0]-32)*k,(g['ys'][-1]+32)*k
        for j,x in enumerate(c):
            l=(c[j-1] if j else x-w0)+W*.0075; r=x+W*.004
            s=im.crop((int(l),int(top),int(r),int(bot)))
            q=Image.new('L',(s.width+120,s.height+80),255); q.paste(s,(60,40)); q.save(d+'/s.png')
            t=subprocess.run(['tesseract',d+'/s.png','-','--psm',str(psm),'-c','tessedit_char_whitelist=0123456789,.()-$','tsv'],capture_output=True,text=True,env=O.ENV,timeout=100).stdout
            for ln in t.splitlines()[1:]:
                a=ln.split('\t')
                if len(a)>11 and a[11].strip():
                    X,Y,w,h=map(int,a[6:10]); out.append([a[11],j,(Y-40+top+h/2)/k,X-60])
    json.dump(out,open(path,'w')); return out
def place_strips(st,g,year):
    names=F.A if year=='2025-2026' else F.B; ys=g['ys']; hgt=(ys[-1]-ys[0])/12; cells={}
    for t,j,c,x in st:
        i=min(range(13),key=lambda i:abs(ys[i]-c))
        if abs(ys[i]-c)<hgt*(.62 if i==8 else .42) and re.search(r'\d',t): cells.setdefault((i,j),[]).append((x,t))
    out={}
    for (i,j),v in cells.items():
        x=P.value(''.join(t for _,t in sorted(v)))
        if x is not None: out.setdefault(ROWS[i],{})[names[j]]=x
    for n in ('General','TOTAL'): out.setdefault(n,{})
    return out
SHADE={'tax':{'General','Bond','Special Building','Qualified Capital Purpose Undertaking','TOTAL'},'sped':{'General','TOTAL'},'non':{'General','TOTAL'}}
def tidy(T):
    for n,r in T.items():
        for c,ok in SHADE.items():
            if n not in ok: r.pop(c,None)   # noise from the shaded blocks
    return {n:r for n,r in T.items() if any(r.values()) or n in('General','TOTAL')}
