"""Certified state aid and motor vehicle taxes on the 2025-26 fund page, read by two programs."""
import json,os,re,csv,subprocess,tempfile,sys
import sch_ocr as O
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
os.makedirs('boxw',exist_ok=True)
P={}
for r in csv.DictReader(open('../../school_detail/school_detail.csv')):
    if r['budget_year']=='2025-2026' and r['item']=='General': P[r['subdivision_name']]=int(r['pdf_page'])
def fn(n):
    return FN[n]
FN={}
for r in csv.DictReader(open('../../school_detail/filings.csv')):
    FN[r['subdivision_name']]=r['subdivision_name']
def go(a):
    f,p=a; o='boxw/%s.%d.json'%(f,p)
    if os.path.exists(o): return
    with tempfile.TemporaryDirectory(dir='.') as d:
        i=Image.open(O.render(f,p,400,d)); w,h=i.size; i=i.crop((0,int(h*.5),int(w*.55),int(h*.98))); q=d+'/c.png'; i.save(q)
        R={'size':i.size,'v':[]}
        t=subprocess.run(['./vocr',q],capture_output=True,text=True,timeout=90).stdout
        for l in t.splitlines():
            x=l.split('\t'); x0,y0,x1,y1=map(float,x[1:5]); R['v'].append([x[6],x0*i.width,y0*i.height,x1*i.width,y1*i.height])
        O.clean(i).save(q); R['t']=O.tsv(q,6); R['t11']=O.tsv(q,11)
    json.dump(R,open(o,'w'))
if __name__=='__main__':
    J=json.load(open('boxjobs.json')); n,k=int(sys.argv[1]),int(sys.argv[2])
    with ThreadPoolExecutor(4) as ex: list(ex.map(go,[tuple(x) for x in J[n::k]]))
    print('done',len(J[n::k]))
