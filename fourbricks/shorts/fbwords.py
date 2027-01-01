# Words, score chips and motor rings, drawn over the finished pictures. Every word belongs to one shot, so an opening never shows its neighbour's words.
a=F.start; RED_=(255,84,62,255); WHT=(255,255,255,255); YL=(255,214,40,255); GRN=(64,214,104,255); CH=[(38,140,255,255),(255,186,28,255),(48,206,92,255),(255,64,140,255)]
def w(shot,t0,t1,txt,**k): F.text(a(shot)+t0,a(shot)+t1,txt,**k); F.ov.T[-1]['shot']=shot
OPN=2*BAR
w('oA',-.3,OPN,'SAME DRONE\nSAME BRICK\nWhich one *CRASHES?*',y=425,size=110)
w('oB',-.3,OPN,'One *BRICK*\nFour spots\nWhere is it *WORST?*',y=455,size=110)
w('oC',-.3,OPN,'*PICK* one\n1, 2, 3 or 4?',y=420,size=120)
w('oD',-.3,OPN,'*WHICH* brick\ndid this?',y=420,size=120)
w('oE',-.3,OPN,'A brick on a *ROPE*\nDoes it crash?',y=400,size=112)
w('oneU',.03,U_,'*Under* it',y=470,size=124); w('oneD',-.02,2.4*BT,'Fast, then *STOP*',y=470,size=112); w('oneD',2.5*BT,D_,'*FINE*',y=470,size=150,color=None) if 0 else w('oneD',2.5*BT,D_,'*FINE*',y=470,size=150)
w('twoU',.03,U_,'On *top*',y=470,size=124); w('twoD',-.02,2.4*BT,'Fast, then *STOP*',y=470,size=112); w('twoD',2.5*BT,D_,'Also *FINE*',y=470,size=140)
w('switch',.05,4*BT-.03,'*2 LEFT*',y=470,size=150); w('switch',4*BT,2*BAR,'Want to *SWITCH?*',y=470,size=120)
w('threeU',.03,BAR,'On a *rope*',y=470,size=124); w('threeD',-.02,4.4*BT,'Here comes\nthe *STOP*',y=505,size=116); w('threeD',4.5*BT,2*BAR,'Still *FINE!*',y=470,size=146)
w('fourU',.03,U_,'On *one arm*',y=470,size=124); w('fourT',-.02,D_,'Full *POWER*\nand not enough',y=400,size=108)
w('drop',5*BT,11*BT-.06,'Too far to\n*ONE SIDE*',y=505,size=130)
w('loop',.05,5*BT,'So which one\ndid you *PICK?*',y=410,size=116)
def seen(p):
    """where a point of the world lands on the picture, with the camera kept in VIEW"""
    from r21.film import hand
    e,at,fov,t,held=VIEW[0]; e=V(e); at=V(at); d=at-e; L=d.length; d=d/L; r=d.cross(V((0,0,1))).normalized(); u=r.cross(d)
    if held: h=hand(t,held,0); e=e+r*h[0]+u*h[1]; at=at+r*(h[0]+L*math.radians(h[3]))+u*(h[1]+L*math.radians(h[4]))
    d=(at-e).normalized(); r=d.cross(V((0,0,1))).normalized(); u=r.cross(d); q=V(p)-e; f=960/math.tan(math.radians(fov/2)); return 540+f*q.dot(r)/q.dot(d),960-f*q.dot(u)/q.dot(d)
def mix(im,L,k): im[:]=im*(1-k)+L*k
def col(c): return tuple(x/255 for x in c[:3])
def line(im,P,c,wd,al=1.):
    if len(P)<2 or al<=0: return
    M=im.copy(); cv2.polylines(M,[(np.array(P)*16).astype(np.int32).reshape(-1,1,2)],False,col(c),wd,cv2.LINE_AA,4); mix(im,M,al)
def disc(im,x,y,r,c,al=1.): M=im.copy(); cv2.circle(M,(round(x*16),round(y*16)),round(r*16),col(c),-1,cv2.LINE_AA,4); mix(im,M,al)
def arc(im,x,y,rx,ry,a0,a1,c,wd,al=1.):
    if a1>a0: line(im,[(x+rx*math.sin(q*D),y-ry*math.cos(q*D)) for q in np.linspace(a0,a1,max(3,int((a1-a0)/2)))],c,wd,al)
def word(im,txt,x,y,size,c,al=1.,z=1.): post.put(im,post._card((txt,None,size,c)),x,y,z,al)
pop=lambda u:1+.35*math.exp(-u*10)
# ---- the score: four chips, the one being tested is bigger, then a tick or a cross
NOWAT=dict(oneU=0,oneD=0,twoU=1,twoD=1,switch=None,threeU=2,threeD=2,fourU=3,fourT=3,drop=3)
TICK=dict(oneD=2.5*BT,twoD=2.5*BT,threeD=4.5*BT,drop=1.43)
def score(im,n,t):
    at=NOWAT[n]; done={'oneU':0,'oneD':0,'twoU':1,'twoD':1,'switch':2,'threeU':2,'threeD':2,'fourU':3,'fourT':3,'drop':3}[n]; y=322; X=[540+(i-1.5)*150 for i in range(4)]
    for i,x in enumerate(X):
        k=1.; res=i<done; u=9.
        if i==at:
            k=1.28
            if n in TICK and t>=TICK[n]: res=True; u=t-TICK[n]; k*=pop(u)
        if n=='switch' and i>1: k=1.12+.14*max(0,math.cos(2*math.pi*t/(4*BT)+(math.pi if i==2 else 0)))
        r=46*k; lit=1. if (i==at or (n=='switch' and i>1) or res) else .55
        disc(im,x,y,r+9,(12,12,18),.85); disc(im,x,y,r,tuple(int(c*lit) for c in CH[i][:3]))
        if not res: word(im,str(i+1),x,y,int(67*k),WHT,lit)
        elif i==3: [line(im,[(x-r*.42*s,y-r*.42),(x+r*.42*s,y+r*.42)],(12,12,18),int(21*k)) or line(im,[(x-r*.42*s,y-r*.42),(x+r*.42*s,y+r*.42)],WHT,int(12*k)) for s in (1,-1)]
        else: P=[(x-r*.46,y+r*.02),(x-r*.12,y+r*.38),(x+r*.48,y-r*.36)]; line(im,P,(12,12,18),int(22*k)); line(im,P,WHT,int(13*k))
def mosaic(im,x,y,rx,ry,b=46):
    """covers the part that gives it away"""
    x0,x1=max(0,int((x-rx)//b)*b),min(1080,int((x+rx)//b+1)*b); y0,y1=max(0,int((y-ry)//b)*b),min(1920,int((y+ry)//b+1)*b)
    for Y in range(y0,y1,b):
        for X in range(x0,x1,b):
            c=im[Y:Y+b,X:X+b].reshape(-1,3).mean(0); g=c.mean(); im[Y:Y+b,X:X+b]=(c*.25+g*.75)*(.55 if ((X+Y)//b)%2 else .75)
LOAD=dict(oneU=(0,lambda t:46.35+t),oneD=(0,lambda t:59.75+t),twoU=(1,lambda t:46.42+t),twoD=(1,lambda t:59.80+t),threeU=(2,lambda t:46.05+t),threeD=(2,lambda t:59.20+t*.92),fourU=(3,lambda t:45.02+t*.58),drop=(3,dropT))
def meter(im,n,t):
    """how hard the busiest motor works, out of its top speed, straight from the flight"""
    i,f=LOAD[n]
    al={'drop':cl((1.45-t)/.1),'oneD':cl((1.5-t)/.15),'twoD':cl((1.5-t)/.15),'threeD':cl((1.75-t)/.15)}.get(n,1.)          # out of the way before the drone fills the picture
    if al<=0: return
    fl=FLY[i]; T=f(t); g=float(np.mean([np.max(fl.m(fl.rps,T+d)) for d in (-.03,0,.03)]))/100; g=max(0,min(1,g)); c=RED_ if g>=.97 else YL if g>=.88 else WHT
    x0,x1,y,h=215,785,1385,34; u=x0+(x1-x0)*g; M=im.copy()
    for a,b,wd,cc in ((x0,x1,h+16,(12,12,18)),(x0,x1,h,(58,60,74)),(x0,u,h,c)): cv2.line(M,(round(a*16),y*16),(round(b*16),y*16),col(cc),wd,cv2.LINE_AA,4)
    mix(im,M,.95*al); word(im,'Busiest motor',375,y-70,54,WHT,al); word(im,f'{100*g:.0f}%',(705 if g<.995 else 690),y-76,92,c,al)
def extras(im,n,t):
    if n in LOAD: meter(im,n,t)
    if n in NOWAT and n!='fourT': score(im,n,t)
    if n=='oD':
        NOW.main=False; T=46.18+.16*ease(t,0,2.67); p,q=FLY[3](T); u=t/2.67; an=lerp(-30,-2,u)*D; r=1.8; VIEW[0]=(p+V((r*math.cos(an),r*math.sin(an),.34)),p+V((0,0,.34)),43,t,.10); x,y=seen(p+q@st.AP); mosaic(im,x,y+10,190,190); word(im,'?',x,y+10,190,WHT,1.,1+.05*math.sin(2*math.pi*t/BT))
    if n=='fourT':
        T=45.60+t*.24; c=topcam(t,T); VIEW[0]=(V(c[0]),V(c[1]),c[2],c[3],c[4]); f=FLY[3]; p,qr=f(T); R4=f.m(f.rps,T)
        for j,i in enumerate((0,1,2,3)):
            C=p+qr@(MOT[i]+V((0,0,PZ))); x,y=seen(C); x2=seen(C+V((0,.1,0)))[0]; rr=abs(x2-x)*1.52; g=float(R4[i]/100); cc=RED_ if i==0 else YL if i==1 else (190,196,210,255); big=i<2; k=ease(t,.0,.2)
            arc(im,x,y,rr,rr,0,360,(34,36,42),34,.75*k); arc(im,x,y,rr,rr,0,360*min(1,g),cc,34,k)
            if big: word(im,f'{100*min(1,g):.0f}%',cl(x,175,890),y,118 if i==0 else 104,WHT if i else RED_,k)
_d=F.ov.draw; ALL=F.ov.T
def draw(im,t):
    x,u=F.at(min(F.n-1,int(t*F.fps+1e-4))); n=x.name; extras(im,n,t-a(n)); F.ov.T=[o for o in ALL if o['shot']==n]; _d(im,t)
F.ov.draw=draw
