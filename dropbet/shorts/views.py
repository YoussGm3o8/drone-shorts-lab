"""writes down where the camera was in every picture that gets circles or arrows, for words.py.   python views.py"""
import sys,os,json; sys.argv=['dropbet.py']
import dropbet as G
from r21.film import NOW
F=G.F; D={}
for n in ('wide','air','why'):
    a,b=F.span(n); x=F.at(a)[0]; F.open(x.scene,.25,0)
    for i in range(a,b+1):
        t=(i-a)/F.fps; NOW.shot=x; NOW.k=.25; NOW.T=i/F.fps; NOW.t=t; NOW.main=True; NOW.sprites=[]; NOW.late=[]; x.f(F.S,t); e,at,fov,u,h=G.VIEW[0]; D[i]=(list(e),list(at),fov,u,h)
json.dump(D,open(os.path.join(G.HERE,'data','views.json'),'w')); print(len(D),'views')
