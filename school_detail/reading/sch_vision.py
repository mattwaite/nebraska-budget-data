"""Apple reader on fund pages. vis(f,p) -> same shape as sch_ocr.page_words, scaled to 3300 wide."""
import json,os,subprocess,sys,tempfile
import sch_ocr as O
S=O.S
def vis(f,p,dpi=220,wipe=False):
    path=f'{O.W}{f}.{p}.vision{dpi}{"w" if wipe else ""}.json'
    if os.path.exists(path): return json.load(open(path))
    with tempfile.TemporaryDirectory(dir=S) as d:
        png=O.render(f,p,dpi,d)
        if wipe:
            from PIL import Image
            O.clean(Image.open(png)).save(png)
        from PIL import Image
        w,h=Image.open(png).size
        t=subprocess.run([S+'vocr',png],capture_output=True,text=True,timeout=90).stdout
    k=3300/w; out=[]
    for l in t.splitlines():
        a=l.split('\t'); x0,y0,x1,y1=[float(v) for v in a[1:5]]; s=a[6]; n=max(1,len(s)); at=0
        for word in s.split():
            i=s.index(word,at); at=i+len(word)
            out.append([word,(x0+(x1-x0)*i/n)*3300,y0*h*k,(x0+(x1-x0)*at/n)*3300,y1*h*k])
    r={'size':[3300,int(h*k)],'words':out}; json.dump(r,open(path,'w')); return r
