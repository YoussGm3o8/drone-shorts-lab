# ---- the five openings, 80 frames each
@shot('oa',80,'far',lin(1.47,.26))
def _oa(S,t): 
    T,l=go(S,'oa',t); p=l.pos(0,T); h=l.pos(0,1.47); u=sm(1.0,2.6,t); d=1.25+7.*u; cam(S,h+V((.55+.5*u,-d,-.10-1.1*u)),h.lerp(p,.75)+V((0,0,-.04-1.6*u)),40+10*u,focus=d,fstop=4,t=t,held=.6)
@shot('ob',80,'far',lin(1.25,.42))
def _ob(S,t): T,l=go(S,'ob',t,k=1.6); cam(S,(1.8-.5*t,-27+1.6*t,2.2+.5*t),(0,0,10.6),46,e=.15,focus=27,fstop=8,t=t,held=.5)
@shot('oc',80,'close',lin(3.70,.45))
def _oc(S,t): T,l=go(S,'oc',t,k=1.1); cam(S,(.9,-3.6,.5),(.2,.4,5.3-1.25*t),72,e=.25,focus=5,fstop=8,t=t,held=1.3)
@shot('od',80,'close',lin(5.05,.42))
def _od(S,t): T,l=go(S,'od',t); cam(S,(-1.6+.25*t,-5.2,.32),(0,0,.95),52,e=.25,focus=3.6,fstop=6,t=t,held=1.)
def morph(u,T=1.): a=L['mid']._(L['mid'].p,T); b=L['close']._(L['close'].p,T); return a*(1-u)+b*u
@shot('oe',80,'close',lin(.7,.3))
def _oe(S,t): P=morph(sm(.15,1.5,t),.7+.3*t); go(S,'oe',t,P=P); m=V((P[17]+P[18])/2); cam(S,m+V((.5,-3.5+.25*t,-.35)),m+V((0,0,-.05)),49,focus=m,fstop=4,t=t,held=.4)
# ---- the shared body
@shot('fall',72,'far',lin(1.78,.98))
def _b1(S,t): T,l=go(S,'fall',t); p=l.pos(0,T-.06); z=max(1.9,p.z); cam(S,(1.6,-6.0,z+.9),(p.x*.6,0,z-.25),56,focus=6,fstop=8,t=t,held=1.)
@shot('land',40,'far',lin(3.84,1.0))
def _b2(S,t): T,l=go(S,'land',t); cam(S,(.2,-6.3,.5),(.75,0,1.75),56,e=.35,focus=6.2,fstop=8,t=t,held=.8)
@shot('hole',56,'far',lin(1.52,.43))
def _b3(S,t): T,l=go(S,'hole',t); cam(S,(.5-.2*t,-3.7,14.75),(0,0,16.75-.25*t),62,e=.5,focus=3.9,fstop=8,t=t,held=.6)
@shot('mid',64,'mid',lin(2.0,1.74))
def _b4(S,t): T,l=go(S,'mid',t); u=sm(.2,1.7,t); cam(S,(2.6,-9.8,8.6-5.9*u),(0,0,9.8-6.0*u),58,e=.6,focus=9.6,fstop=8,t=t,held=1.)
@shot('tight',48,'close',lin(.6,.5))
def _b5(S,t): go(S,'tight',t,P=morph(sm(.25,1.15,t),.6+.5*t),k=1.2); cam(S,(0,-12.6+.5*t,8.4),(0,0,9.4),56,e=.45,focus=12.4,fstop=8,t=t,held=.4)
@shot('off',24,'close',lin(1.3,.5))
def _b6(S,t): T,l=go(S,'off',t); p=l.pos(0,1.3); cam(S,p+V((.45,-1.35,-.28)),p+V((0,0,-.05)),42,focus=1.4,fstop=4,t=t,held=.5)
@shot('chain',56,'close',lin(1.90,.86))
def _b7(S,t): T,l=go(S,'chain',t); z=12.9-1.6*sm(0,.9,t)-3.4*sm(.6,1.9,t); cam(S,(-1.9,-5.0,z+.3),(.1,0,z-.55),62,focus=5,fstop=8,t=t,held=1.4)
@shot('rain',72,'close',lin(3.45,1.12))
def _b8(S,t): T,l=go(S,'rain',t); cam(S,(2.2,-9.6,.75),(0,0,4.9-.9*t),58,e=.4,focus=9,fstop=8,t=t,held=1.5)
@shot('end',64,'close',lin(9.0,1.15))
def _b9(S,t): T,l=go(S,'end',t); p=l.pos(0,11.); u=sm(.45,1.95,t); d=6.5-5.1*u; an=math.radians(38+48*u); cam(S,V((p.x,p.y,0))+V((-math.sin(an)*d,-math.cos(an)*d,.9-.35*u)),V((p.x,p.y,1.9-2.05*u)),50,e=.6,focus=d,fstop=5,t=t,held=.9)
# ---- the words. openings: first line, second line. a body text ends before its cut
a=F.start; RED=(255,66,48,255)
def op(n,t1,t2,s1=116,s2=116,cut=1.3,y=400): b=a(n); F.text(b,b+cut,t1,hook=True,y=y,size=s1); F.ov.T[-1]['cut']=b; F.text(b+cut+.04,b+2.62,t2,y=y,size=s2)
_draw=F.ov.draw
def draw(im,t):
    # the first line is already there on a version's first frame, no pop
    for o in F.ov.T:
        if 'cut' in o: o['t0']=o['cut']-(.3 if t>=o['cut'] else 0)
    _draw(im,t)
F.ov.draw=draw
op('oa','This drone\njust *DIED*','How many\ngo *WITH* it?',128,128)
op('ob','One of 45\n*DIES*','Guess how\nmany *FALL*',132,128,y=1290)      # low, so the drone that dies on top stays in view
op('oc','A real show lost\n*427 DRONES*','Strong wind, then\nsome *COLLIDED*',114,108)
op('od','Only *ONE* of\nthese failed','What took down\nthe *OTHERS?*',124,114)
op('oe','*20 CM* killed\nthis light show','It started with\n*ONE* drone',120,114,y=480)
b=a('fall'); F.text(b+.02,b+2.36,'Big gaps? It\nfalls *THROUGH*',y=400,size=108)
b=a('land'); F.text(b+.05,b+1.3,'Only *5*',y=400,size=150)
b=a('hole'); F.text(b+.02,b+1.83,'It needs a *HOLE*\nto fall through',y=400,size=106)
b=a('mid'); F.text(b+.02,b+2.1,'*CLOSER*',y=400,size=140)
b=a('tight'); F.text(b+.02,b+1.57,'Only *20 CM*\ncloser',y=400,size=122)
b=a('end'); F.text(b+.35,b+2.4,'No hole *LEFT*',y=400,size=122)
def cnt(n,s,e,red=None,down=False):
    """how many got hit so far, or with down=True how many are on the ground"""
    fn=next(q for q in MAP if q[0]==n)[2]; ln=next(q for q in MAP if q[0]==n)[1]; l=L[ln]; b=a(n); c=lambda t:int(((l.td if down else l.lost)<=fn(max(0.,t-b))).sum())
    F.number(b+s,b+e,lambda t:(f'*{c(t)}*' if red else f'{c(t)}'),'of 45',y=1210,key=(RED if red else post.WHITE))
cnt('fall',.02,2.4); cnt('land',0,1.5,1); cnt('mid',.02,2.12); cnt('rain',0,2.4,down=True); cnt('end',0,2.13,1,down=True)
