def shot(name,n,sc='sea',**k):
    def w(f): f.__name__=name; return F.shot(n/30,sc,**k)(f)
    return w
@shot('oa',90)
def _oa(S,t): T=230.75+t*.95; put(S,'oa',t,T,0); P=S.P; cam((1.55,-1.10-.1*t,.60),P.lerp(V((0,0,.9)),.35)+V((0,0,.0)),58,focus=P,fstop=8,t=t,held=.8)
@shot('ob',90)
def _ob(S,t): T=119+t; r=L.boat(120.4); put(S,'ob',t,T,r); O=S.b.location; cam(V((O.x+17.-1.4*t,-6.8+.5*t,2.6)),V((O.x-1.,-1.5,3.5)),57,t=t,held=1.2)
@shot('oc',90)
def _oc(S,t):
    # a dolly zoom: the drone keeps its size and the lens opens from 1.4 to 60 degrees, so a boat that looks right behind it shrinks to what it is, a dot 850 m away
    T=230.3+t; u=float(sm(-.45,2.2,t)); fo=math.exp(math.log(1.4)*(1-u)+math.log(60)*u); tn=math.tan(math.radians(fo/2)); d=.68/tn; p=L.pos(T); az=math.atan2(-p[1],L.boat(T)-p[0]); z=p[2]-(.42-.30*u); ez=.62+.15*math.log1p(math.exp((z-.62)/.15)); D=ez/(tn*.45); x0=p[0]-d+D; R=max(15.,D*1.1)
    put(S,'oc',t,T,0,pre=lambda w:w.far(min(12.,R/15),(x0+.75*min(180.,R))*float(sm(15,30,R)))); air(3000*(1+2.5*(1-u)**2)); P=S.P
    e=V((P.x-d*math.cos(az),P.y-d*math.sin(az),ez)); look=V((P.x+.02*u*d,P.y-.03*u*d,e.z+d*tn*(.41-.29*u))); cam(e,look,fo,t=t,held=.9*fo/55)
@shot('od',90)
def _od(S,t):
    # filmed from the deck: zoomed in on it, then the view opens while it flies off
    T=157.2+t*1.3; r=L.boat(159); put(S,'od',t,T,r); M=S.mat; P=S.P; e=M+V((1.0,.6,.97)); D=(P-e).length; d=(P-e)/D; u=float(sm(-.3,1.7,t)); fo=math.exp(math.log(OD0)*(1-u)+math.log(44)*u); k=math.tan(math.radians(fo/2)); cam(e,e+V((d.x,d.y,d.z-k*(.30+.22*u))),fo,t=t,held=1.*fo/44)
OD0=11
@shot('oe',90)
def _oe(S,t): T=97.8+t*.92; put(S,'oe',t,T,0); M=S.mat; cam(M+V((-1.30+.12*t-.32*float(sm(1.4,2.9,t)),-.42,.66)),M+V((.05,-.02-.07*float(sm(.8,3,t))+.12*float(sm(1.4,2.9,t)),.05+.05*float(sm(1.4,3,t)))),52,focus=M+V((-.1,0,.05)),fstop=8,t=t,held=.5)
@shot('lift',60)
def _b1(S,t): T=98.9+t*1.05; put(S,'lift',t,T,0); M=S.mat; P=S.P; cam(M+V((-1.75,-1.25,2.55)),M+V((.10,.05,.1)).lerp(P,.30),56,focus=2.6,fstop=8,t=t,held=.7)
@shot('leave',75)
def _b2(S,t): T=121+t*1.; r=L.boat(122); put(S,'leave',t,T,r); P=S.P; cam(P+V((-1.75-.2*t,-.95,-.12)),P+V((5.,2.15,-1.0)),62,t=t,held=1.)
@shot('low',45)
def _b3(S,t): T=163.9+t*1.35; r=327.; put(S,'low',t,T,r); P=S.P; cam(P+V((-1.35,.55,.28)),P+V((.2,-.12,-.02)),44,focus=P,fstop=4,t=t,held=.6)
@shot('away',60)
def _b4(S,t): T=166.6+t; put(S,'away',t,T,float(L.pos(167.6)[0])); P=S.P; cam(P+V((-2.3-.1*t,-.55,.62)),P+V((10,1.35,-3.3)),50,t=t,held=.8)
@shot('empty',45)
def _b5(S,t): T=197.3+t*1.3; put(S,'empty',t,T,0); P=S.P; cam(P+V((2.3,-1.5,2.6)),P+V((-.25-.25*P.x*.15,.1,-1.35)),62,t=t,held=.8)
@shot('down',45)
def _b6(S,t): T=232.55+t; put(S,'down',t,T,0); P=S.P; cam((-2.2+.15*t,-1.95,1.15),(.10,.12,.36-.17*t),54,focus=3,fstop=8,t=t,held=.6)
@shot('splash',45)
def _b7(S,t): T=WET-.03+t*.8; put(S,'splash',t,T,0); cam((-1.85,-1.75,1.45),(.05,.05,-.04),56,focus=2.7,fstop=8,t=t,held=.7,hits=((.04,.38),))

@shot('sink',75,'under')
def _b8(S,t):
    ft=F.start('sink')+t; T=UT(t); p=V(L.pos(T)); S.q.pose(p,Quaternion(L._(L.q,T)).normalized(),[CW[k]*L._(L.a,T)[k] for k in range(4)]); S.top.at(ft); S.key.location=p+V((-2.4,-.9,.9)); S.key.rotation_euler=(p-S.key.location).to_track_quat('-Z','Y').to_euler(); S.bub.at(t); S.gn[0].inputs['W'].default_value=ft*.6; S.gn[1].inputs['W'].default_value=ft*.8
    cam(V((-1.55,-1.35,p.z-.55+.1*t)),p+V((.12,.10,-.02-.03*t)),62,t=t,held=.8)

# ---- words
a=F.start; RED=(255,66,48,255)
def op(n,t1,t2,s1=116,s2=116,cut=1.45,y=400): b=a(n); F.text(b,b+cut,t1,hook=True,y=y,size=s1); F.ov.T[-1]['cut']=b; F.text(b+cut+.04,b+2.96,t2,y=y,size=s2)
_draw=F.ov.draw
def draw(im,t):
    # the first line is already there on a version's first frame, no pop
    for o in F.ov.T:
        if 'cut' in o: o['t0']=o['cut']-(.3 if t>=o['cut'] else 0)
    _draw(im,t)
F.ov.draw=draw
op('oa','This drone is\nabout to *DROWN*',"It's doing what\nit was *TOLD*",114,114,y=1240)
op('ob','This drone lives\non a *MOVING* boat','So where does\nit *LAND?*',108,124)
op('oc','It misses the\nboat by *862 M*',"And it thinks\nit's *PERFECT*",122,122)
op('od','Why is it\n*LEAVING* me?',"It's supposed to\ncome *HOME*",128,112,y=1240)
op('oe','This mat\nsays *HOME*',"It's never\ncoming *BACK*",132,132)
def say(n,t0,t1,w,size=112,y=400): b=a(n); F.text(b+t0,b+t1,w,y=y,size=size)
say('lift',.03,1.97,'It saves *HOME*\nat take-off',116)
say('leave',.03,2.45,'Then the boat\n*LEFT*',126)
say('low',.03,1.47,'Battery *LOW*.\nGo home',126)
say('away',.03,1.97,"But that's the\n*WRONG* way",120)
say('empty',.03,1.47,"There's *NOTHING*\nhere",112)
say('splash',.30,1.49,'*2 CM* from where\nit took off',112)
say('sink',.05,2.47,'Home is a *SPOT*.\nNot the boat',112)
def met(n,s,e,fn,red=False): b=a(n); F.number(b+s,b+e,lambda t:(f'*{fn(t-b):.0f} m*' if red else f'{fn(t-b):.0f} m'),'from the boat',y=1210,key=RED if red else post.WHITE)
met('away',.02,2.,lambda t:L.apart(166.6+max(0,t))); met('empty',0,1.5,lambda t:L.apart(197.3+max(0,t)*1.3)); met('down',0,1.5,lambda t:L.apart(232.55+max(0,t))); met('sink',.05,2.47,lambda t:L.apart(WET),True)
