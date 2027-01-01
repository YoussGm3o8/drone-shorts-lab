# Words, arrows and the drop in cm, drawn over the finished pictures. Every word belongs to one shot, so an opening never shows its neighbour's words.
a=F.start; RED_=(255,84,62,255); WHT=(255,255,255,255); YL=(255,214,40,255); END=4*BT
def w(shot,t0,t1,txt,**k): F.text(a(shot)+t0,a(shot)+t1,txt,**k); F.ov.T[-1]['shot']=shot
w('oA',-.3,END,'Which one\nis in *TROUBLE?*',y=745,size=112)
w('oB',-.3,END,'*FULL POWER,*\nstill going *DOWN*',y=400,size=104,key=RED_)
w('oC',-.3,END,'*370x* HEAVIER,\nright *ABOVE* it',y=1300,size=108)
w('oD',-.3,.98,'One is about\nto *DROP*',y=745,size=112); w('oD',1.0,END,'*TOP* or\n*BOTTOM?*',y=745,size=124)
w('oE',-.3,.78,'Watch the\n*LEAVES*',y=420,size=120); w('oE',.80,END,'Something\n*INVISIBLE*\ndid this',y=450,size=116)
w('same',.05,END,'*SAME* size on top',y=610,size=100)
w('top',.05,3*BT,'The *TOP* one?\nPerfectly *FINE*',y=400,size=104)
w('why',.05,2.5*BT,'It flies by\nthrowing air *DOWN*',y=1130,size=96); w('why',2.5*BT+.02,5*BT,'Right onto\n*THIS* one',y=1130,size=112)
w('six',.05,END,'*6x* HEAVIER',y=610,size=124)
w('big',.05,END,'*25x* HEAVIER',y=610,size=124)
w('more',.05,END,'*MORE* air,\nnot *FASTER* air',y=370,size=104)
w('farm',.12,END,'And *370x?*',y=700,size=140)
w('sink',.10,1.75,'*FULL POWER*',y=600,size=124,key=RED_); w('sink',2.55,3.72,'Still *SINKING*',y=600,size=120,key=RED_)
def seen(p):
    """where a point of the world lands on the picture, with the camera kept in VIEW"""
    from r21.film import hand
    e,at,fov,t,held=VIEW[0]; e=V(e); at=V(at); d=at-e; L=d.length; d=d/L; r=d.cross(V((0,0,1))).normalized(); u=r.cross(d)
    if held: h=hand(t,held,0); e=e+r*h[0]+u*h[1]; at=at+r*(h[0]+L*math.radians(h[3]))+u*(h[1]+L*math.radians(h[4]))
    d=(at-e).normalized(); r=d.cross(V((0,0,1))).normalized(); u=r.cross(d); q=V(p)-e; f=960/math.tan(math.radians(fov/2)); return 540+f*q.dot(r)/q.dot(d),960-f*q.dot(u)/q.dot(d)
def mix(im,L,k): im[:]=im*(1-k)+L*k
def col(c): return tuple(x/255 for x in c[:3])
def arrow(im,x,y,L,c,wd=44,al=1.):
    """a fat arrow pointing up from (x,y), L high"""
    if L<12 or al<=0: return
    hd=min(wd*1.35,L*.75); P=np.array([(x-wd/2,y),(x+wd/2,y),(x+wd/2,y-L+hd),(x+wd*1.15,y-L+hd),(x,y-L),(x-wd*1.15,y-L+hd),(x-wd/2,y-L+hd)]); Q=(P*16).astype(np.int32).reshape(-1,1,2); M=im.copy(); cv2.polylines(M,[Q],True,(.03,.03,.035),18,cv2.LINE_AA,4); cv2.fillPoly(M,[Q],col(c),cv2.LINE_AA,4); mix(im,M,al)
def side(im,x,y,L,c,wd=44,al=1.):
    """a fat arrow whose tip is at (x,y). L>0 points right, L<0 left"""
    s=1 if L>0 else -1; L=abs(L)
    if L<12 or al<=0: return
    hd=min(wd*1.35,L*.75); P=np.array([(x-s*L,y-wd/2),(x-s*hd,y-wd/2),(x-s*hd,y-wd*1.15),(x,y),(x-s*hd,y+wd*1.15),(x-s*hd,y+wd/2),(x-s*L,y+wd/2)]); Q=(P*16).astype(np.int32).reshape(-1,1,2); M=im.copy(); cv2.polylines(M,[Q],True,(.03,.03,.035),18,cv2.LINE_AA,4); cv2.fillPoly(M,[Q],col(c),cv2.LINE_AA,4); mix(im,M,al)
def down(im,x,y,L,c,wd=44,al=1.):
    """a fat arrow pointing down from (x,y), L long"""
    if L<12 or al<=0: return
    hd=min(wd*1.35,L*.75); P=np.array([(x-wd/2,y),(x+wd/2,y),(x+wd/2,y+L-hd),(x+wd*1.15,y+L-hd),(x,y+L),(x-wd*1.15,y+L-hd),(x-wd/2,y+L-hd)]); Q=(P*16).astype(np.int32).reshape(-1,1,2); M=im.copy(); cv2.polylines(M,[Q],True,(.03,.03,.035),18,cv2.LINE_AA,4); cv2.fillPoly(M,[Q],col(c),cv2.LINE_AA,4); mix(im,M,al)
def word(im,txt,x,y,size,c,al=1.,z=1.): post.put(im,post._card((txt,None,size,c)),x,y,z,al)
pop=lambda u:1+.22*math.exp(-u*11)-.3*max(0,1-u/.07)
_top={}
def fell(fl,T0,T):
    """the most it has dropped since the shot began, in cm, out of the log"""
    k=(id(fl),T0)
    if k not in _top: g=np.arange(T0,T0+4.2,.01); _top[k]=(g,np.maximum.accumulate([max(0,fl.drop(x)) for x in g]))
    return float(np.interp(T,*_top[k]))
LOOK={'same':(F1,3.95),'six':(F2,3.55),'big':(F3,1.75),'sink':(B4,4.1)}
def _v(fl,e,fov,y,t): return V(e),aim(e,V((0,0,fl.h0)),fov,y),fov,t,.25
LOOKV={'same':lambda t:_v(F1,(.36,-1.0+.03*t,2.70),86,1090,t),'six':lambda t:_v(F2,(.36,-1.0+.03*t,2.68),86,1080,t),'big':lambda t:_v(F3,(.42,-1.08,2.60),88,1070,t)}
def extras(im,n,t):
    if n in LOOK:
        fl,T0=LOOK[n]; v=fell(fl,T0,T0+t); r=n=='sink'; c=tuple(int(lerp(p,q,ease(v,30,120))) for p,q in zip(WHT[:3],RED_[:3]))+(255,)
        if not r:          # where it hovered before
            VIEW[0]=LOOKV[n](t); x,y=seen((0,0,fl.h0)); M=im.copy(); k=ease(t,.15,.4)
            for i in range(-6,6): X=int(x+i*44+6); cv2.line(M,(X,int(y)),(X+30,int(y)),(.02,.02,.025),13,cv2.LINE_AA); cv2.line(M,(X+1,int(y)),(X+29,int(y)),(1,1,1),6,cv2.LINE_AA)
            mix(im,M,.85*k)
        if v>=.5 or r: word(im,f'*-{v:.0f} cm*',540,755,150 if r else 136,c,1.)
    if n=='oD':
        P=F1.at('up',6.45+.5*t)[0]; p=F1.at('lo',6.45+.5*t)[0]; e=(-.17,-1.05,2.76); VIEW[0]=(V(e),aim(e,V((0,0,F1.h0)),80,1210),80,t,.25); j=14*math.sin(t*9)
        for q,s in ((P,1),(p,1)): x,y=seen(q); k=ease(t,.08 if q is P else .30,.30 if q is P else .52); side(im,x-(110 if q is P else 190)+j,y,190*k,YL,50,min(1,k*3))
    if n=='why':
        e=(.62-.25*t/2.5,-1.62,3.62); VIEW[0]=(V(e),V((0,0,3.70)),72,t,.25)
        for i in range(3): 
            u=(t*.95+i/3)%1; x,y=seen((0,0,lerp(4.42,3.42,u))); al=min(1,u/.15,(1-u)/.2)*ease(t,.25,.5); down(im,x,y-60,100,YL,54,al)
_d=F.ov.draw; ALL=F.ov.T
def draw(im,t):
    x,u=F.at(min(F.n-1,int(t*F.fps+1e-4))); n=x.name; extras(im,n,t-a(n)); F.ov.T=[o for o in ALL if o['shot']==n]; _d(im,t)
F.ov.draw=draw
