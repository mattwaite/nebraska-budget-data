import json,os,re,csv,subprocess,tempfile
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
import sch_vision as V,sch_grid as G,sch_funds as F,sch_solve as X,sch_ocr as O
S=O.S; Q=json.load(open('sch_solved2.json')); done={(j[0],j[2]) for j,T,b,h in Q if T and not b}
chk={os.path.basename(r['report_link']):r for r in csv.DictReader(open('../../validation/school_filings_2025_check.csv'))}
todo=[j for j,T,b,h in Q if (j[0],j[2]) not in done and b==['no grid']]
def go(j):
    f,p,y=j; n='NORM_'+f; v=V.vis(f,p)
    dep=[w for w in v['words'] if re.match('Deprec',w[0])]; tot=[w for i,w in enumerate(v['words'][:-1]) if w[0]=='TOTAL' and v['words'][i+1][0]=='ALL']
    if not dep or not tot: return j,None,['no labels'],''
    a,b=dep[0],tot[0]; k=(G.mid(b)-G.mid(a))/(876 if y=='2025-2026' else 916)
    if not .3<k<1.3: return j,None,['scale %.2f'%k],''
    r=300/k; r=min(r,900)
    if not os.path.exists(f'norm/{n}.{p}.png'):
        with tempfile.TemporaryDirectory(dir=S) as d:
            o=d+'/x'; subprocess.run(['pdftoppm','-r',str(int(r)),'-gray','-f',str(p),'-l',str(p),'-singlefile','-png',O.PDF+f,o]); im=Image.open(o+'.png')
            q=im.width/3300; L=int((a[1]-95*k)*q); T=int((G.mid(a)-664*k)*q); w=int(3300*k*q); h=int(2100*k*q)
            c=Image.new('L',(w,h),255); c.paste(im.crop((max(L,0),max(T,0),min(L+w,im.width),min(T+h,im.height))),(max(-L,0),max(-T,0)))
            c.resize((3300,2100),Image.LANCZOS).save(f'norm/{n}.{p}.png')
    reads=[]; g=None; d=O.page_words(n,p,300,6)
    for u in (V.vis(n,p),V.vis(n,p,300),V.vis(n,p,220,True),d):
        gg=G.grid(u,y)
        if gg: g=gg; reads.append(G.tidy(G.place(u['words'],gg,3300,y)))
    if not g: return j,None,['still no grid %.2f'%k],''
    for t in list(reads):
        T,b,fx=X.judge(t,y,float(chk[f]['budget_filing']))
        if not b: return j,T,b,'enlarged'
    for q in((300,6),(400,6)): reads.append(G.tidy(G.place_strips(G.strips(n,p,g,3300,*q),g,y)))
    T,b,fx=X.judge(X.merge(reads,y),y,float(chk[f]['budget_filing'])); return j,T,b,'enlarged+'
with ThreadPoolExecutor(6) as ex: R=list(ex.map(go,todo))
json.dump(R,open('sch_solved3.json','w'))
for j,T,b,h in R: print(j[2][2:4],j[0][:26],j[1],b[:2] or 'PROVED '+h)
