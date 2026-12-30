"""Read the fund tables by position. Writes sch_fund_pages.json."""
import csv,glob,json,os,re,sys
from collections import defaultdict
S=__import__('os').path.dirname(__import__('os').path.abspath(__file__)) + '/'
NUM=re.compile(r'^[\(\$]*-?[\d,\. ]+\)?$')
FUNDS=[('General',r'^General'),('Depreciation',r'^Deprec'),('Employee Benefit',r'^Employee'),('Contingency',r'^Conting'),
 ('Activities',r'^Activit'),('School Nutrition',r'^School\s*(Nutr|Lunch)'),('Bond',r'^Bond'),('Special Building',r'^Special\s*Build'),
 ('Qualified Capital Purpose Undertaking',r'^Qualified|^Purpose'),('Cooperative',r'^Cooper'),('Student Fee',r'^Student'),('TOTAL',r'^TOTAL\s*ALL')]
def value(t):
    neg='(' in t and ')' in t or t.strip('$ ').startswith('-')
    d=re.sub(r'[^\d\.,]','',t)
    m=re.match(r'^(.*)[\.,](\d\d)$',d)
    if m: v=float((re.sub(r'\D','',m[1]) or '0')+'.'+m[2])
    else:
        d=re.sub(r'\D','',d)
        if not d: return None
        v=float(d)
    return -v if neg else v
def lines(ws,tol=16):
    """Words grouped into rows by the middle of their height."""
    ws=sorted([w for w in ws if w[4]-w[2]>6],key=lambda w:(w[2]+w[4])/2); out=[]
    for w in ws:
        c=(w[2]+w[4])/2
        if out and c-out[-1][0]<tol: out[-1][1].append(w); out[-1][0]=sum((x[2]+x[4])/2 for x in out[-1][1])/len(out[-1][1])
        else: out.append([c,[w]])
    return [(c,sorted(v,key=lambda w:w[1])) for c,v in out]
def cells(row,gap=26):
    """Join split tokens into cells: (text, left, right)."""
    out=[]
    for w in row:
        if out and w[1]-out[-1][2]<gap and re.search(r'\d',w[0]) and re.search(r'[\d,\.\(\$]$',out[-1][0]) and not re.search(r'[\.,]\d\d\)?$',out[-1][0]): out[-1]=(out[-1][0]+w[0],out[-1][1],max(w[3],out[-1][2]))
        else: out.append((w[0],w[1],w[3]))
    return out
def parse(words,W):
    L=lines(words); rows={}
    for c,r in L:
        label=' '.join(w[0] for w in r if w[1]<W*.2 and not re.search(r'\d{2}',w[0])).strip(' |[]_-.')
        label=re.sub(r'^[^A-Za-z]+','',label)
        name=next((n for n,p in FUNDS if re.search(p,label,re.I)),None)
        cs=[(value(t),a,b) for t,a,b in cells([w for w in r if w[1]>W*.12]) if NUM.match(t.strip('|[]_')) and re.search(r'\d',t)]
        rows.setdefault('_',[]).append((c,name,label,[x for x in cs if x[0] is not None]))
    return rows['_']
if __name__=='__main__':
    n=defaultdict(int)
    for f in sorted(glob.glob(S+'sch_words/*.300.6.c.json'))[:int(sys.argv[1])]:
        d=json.load(open(f)); R=parse(d['words'],d['size'][0])
        print(os.path.basename(f)[:40],d['size'])
        for c,nm,l,cs in R:
            if nm: print('  %5d %-12s'%(c,nm[:12]),[(v,b) for v,a,b in cs])
