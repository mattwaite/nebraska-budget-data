import json,csv,glob,os
N=dict(G='General',D='Depreciation',E='Employee Benefit',A='Activities',N='School Nutrition',B='Bond',S='Special Building',Q='Qualified Capital Purpose Undertaking',C='Cooperative',F='Student Fee')
chk={os.path.basename(r['report_link']):r for r in csv.DictReader(open('../../validation/school_filings_2025_check.csv'))}
def load():
    out={}
    for l in open('eye_funds.txt'):
        if l[0]=='#': continue
        f,p,y,res,sp,sped,fs=l.strip().split('|'); g=[x for x in chk if x.startswith(f)]; assert len(g)==1,(f,g); T={}
        for x in fs.split(';'):
            k,v=x.split(' '); v=[float(a) for a in v.split(',')]; r=dict(pre=v[0],tax=v[1],res=v[0]+v[1],spend=v[2])
            if y=='2025': r['reserve']=v[3] if len(v)>3 else 0; r['req']=r['spend']+r['reserve']
            else: r['end']=r['res']-r['spend']
            T[N[k]]=r
        if sped: T['General']['sped']=float(sped); T['General']['non']=T['General']['spend']-float(sped)
        T['TOTAL']={c:round(sum(r[c] for r in T.values()),2) for c in ('pre','tax','res','spend')+(('reserve','req') if y=='2025' else ('end',))}
        out[(g[0],{'2025':'2025-2026','2024':'2024-2025','2023':'2023-2024'}[y])]=(int(p),T,float(res),float(sp))
    return out
if __name__=='__main__':
    for (f,y),(p,T,res,sp) in load().items():
        bad=[]
        if abs(T['TOTAL']['res']-res)>1.5: bad.append('in %.2f'%(T['TOTAL']['res']-res))
        if abs(T['TOTAL']['spend']-sp)>1.5: bad.append('out %.2f'%(T['TOTAL']['spend']-sp))
        if y[:4]=='2025':
            for n,r in T.items():
                if abs(r['res']-r['req'])>1.5: bad.append(n+' unbalanced %.2f'%(r['res']-r['req']))
            if abs(sp-float(chk[f]['budget_filing']))>1.5: bad.append('not filed budget')
            if abs(res-float(chk[f]['resources_filing']))>1.5: bad.append('not filed resources %s'%chk[f]['resources_filing'])
        print(f[:20],y,bad or 'ok')
