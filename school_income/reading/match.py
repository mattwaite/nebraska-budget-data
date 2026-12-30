import sys,csv,re,json,collections; sys.path.insert(0,'.')
from xlsx import sheets
R='../../'
aid={r['A']:r for r in sheets('nde/2526SA_A1StateAidCalcBySystem.xlsx')['A1 Data'][1:] if re.match(r'\d\d-\d{4}',r.get('A',''))}
paid={}
import subprocess
for l in subprocess.run('pdftotext -layout nde/*.pdf -',shell=True,capture_output=True,text=True).stdout.splitlines():
    m=re.match(r'\s*(\d\d-\d{4}-\d{3})\s+(.*?)\s{2,}([\d,]+|-)\s+([\d,]+|-)\s+\(?[\d,-]+\)?\s*$',l)
    if m: paid[m[1]]=(m[2],*[float(x.replace(',','').replace('-','0')) for x in m.groups()[2:]])
    elif re.match(r'\s*\d\d-\d{4}',l): print('unparsed',l)
D=list(csv.DictReader(open(R+'school_detail/filings.csv')))
if __name__=='__main__':
    print(len(aid),len(paid),len(D),set(aid)^set(paid))
    o=json.load(open('afr.json')); 
    for y in o: print(y,'not in aid list',{r[0] for r in o[y]['rows']}-set(aid),'missing',set(aid)-{r[0] for r in o[y]['rows']})
    def k(s):
        s=s.upper().replace("'",'').replace('SAINT','ST').replace('&','AND')
        s=re.sub(r'\b(PUBLIC|SCHOOLS?|COMMUNITY|CONSOLIDATED|DISTRICTS?|DIST|SYSTEM|UNIFIED|OF|THE|AREA|CITY|NO|INC|\d+|CO|COUNTY|R|OR|J)\b',' ',s); return ' '.join(re.sub(r'[^A-Z ]',' ',s).split())
    N=collections.defaultdict(list)
    for i,r in aid.items(): N[k(r['B'])].append(i)
    m={};un=[]
    for d in D:
        c=N.get(k(d['subdivision_name']),[])
        if len(c)==1: m[d['subdivision_name']]=c[0]
        else: un.append((d['county_name'],d['subdivision_name'],c))
    left=set(aid)-set(m.values())
    print('matched',len(m),'dups',[x for x,n in collections.Counter(m.values()).items() if n>1]); print(*un,sep='\n'); print(*[(i,aid[i]['B']) for i in sorted(left)],sep='\n')
    json.dump(m,open('ids0.json','w'))
