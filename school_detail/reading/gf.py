"""General fund worksheet, page one, from the PDF's own text."""
import json,re,subprocess
from collections import defaultdict
import cont
T=[r for r in json.load(open('gf_text.json')) if r[3]]
def words(f,p):
    t=subprocess.run(['pdftotext','-bbox-layout','-f',str(p),'-l',str(p),'school_pdfs/'+f,'-'],capture_output=True).stdout.decode()
    W=float(re.search(r'<page width="([\d.]+)"',t)[1])
    return [(m[5],float(m[1]),float(m[2]),float(m[3]),float(m[4])) for m in re.finditer(r'<word xMin="([\d.-]+)" yMin="([\d.-]+)" xMax="([\d.-]+)" yMax="([\d.-]+)">(.*?)</word>',t)],W
def page(f,p):
    ws,W=words(f,p); mid=lambda w:(w[2]+w[4])/2
    nums=[w for w in ws if re.match(r'^\(?[\d,]+\.\d\d\)?$',w[0])]
    cl=[]
    for x in sorted(w[3] for w in nums):
        if cl and x-cl[-1][-1]<W*.02: cl[-1].append(x)
        else: cl.append([x])
    cl=sorted(sorted(cl,key=len)[-3:]); cols=[sum(c)/len(c) for c in cl]
    left=min(w[1] for w in ws if re.match(r'^(All|Special|Support)$',w[0]))
    ln={int(w[0]):mid(w) for w in ws if re.match(r'^\d{1,2}$',w[0]) and w[3]<left+3 and 1<=int(w[0])<=36}
    # a line label sits on the row; figures belong to the nearest numbered line
    rows=defaultdict(lambda:{'label':[],'v':[0,0,0]})
    for w in sorted(ws,key=lambda w:(round(mid(w)),w[1])):
        k=min(ln,key=lambda k:abs(ln[k]-mid(w)))
        if abs(ln[k]-mid(w))>9: continue
        if w in nums:
            j=min(range(3),key=lambda j:abs(cols[j]-w[3])); v=float(re.sub(r'[^\d.]','',w[0])); rows[k]['v'][j]+=-v if '(' in w[0] else v
        elif w[1]>=left-2 and w[3]<cols[0]-W*.13: rows[k]['label'].append(w[0])
    return rows,cols
if __name__=='__main__':
    out={}
    for f,n,c,h in T:
        for p in h[:1]:
            R,cols=page(f,p); s=[sum(R[k]['v'][j] for k in range(2,30)) for j in range(3)]
            tot=[R[30]['v'][0],R[30]['v'][1],R[33]['v'][2]]; g=[cont.by[(f,y)][min(cont.by[(f,y)])][0]['General']['spend'] for y in cont.A.Y]
            print(f[:24],p,'sum-total',[round(a-b) for a,b in zip(s,tot)],'total-fund table',[round(a-b) for a,b in zip(tot,g)])
            out[f]={'page':p,'rows':{k:(' '.join(R[k]['label']),R[k]['v']) for k in sorted(R)}}
    json.dump(out,open('gf_rows.json','w'))
    x=out['Sidney_Public_Schools_B2526.pdf']['rows']; [print(k,v) for k,v in x.items()]
