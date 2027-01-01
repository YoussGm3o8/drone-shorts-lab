# Words, arrows, rings and the push meter, drawn over the finished pictures. Every word belongs to one shot, so an opening never shows its neighbour's words.
FULL=223.; a=F.start; Y_=post.YEL; RED_=(255,84,62,255); WHT=(255,255,255,255); YL=(255,214,40,255)
def w(shot,t0,t1,txt,**k): F.text(a(shot)+t0,a(shot)+t1,txt,**k); F.ov.T[-1]['shot']=shot
END=4*BT; LONG=6*BT
w('oA',-.3,END,'Why does it\nfight back\n*HARDER?*',y=430,size=118)
w('oB',-.3,END,'It just *LET GO*\nof a drone',y=390,size=112)
w('oC',-.3,END,'Same tilt.\nWatch the *NUMBER*',y=375,size=110)
w('oD',-.3,END,'*BEAR* vs *DRONE*\nWho wins?',y=400,size=112)
w('oE',-.3,END,'It has *NO IDEA*\nit is being held',y=390,size=112)
w('level',.05,3*BT-.02,'Hold it *LEVEL*',y=370,size=116); w('level',3*BT,LONG,"It doesn't even\n*NOTICE*",y=385,size=112)
w('tilt',.05,2*BT-.02,'Now *TILT* it',y=360,size=124); w('tilt',2*BT,END,'It pushes *BACK*',y=360,size=116)
w('same',.05,2*BT-.02,'Same *ANGLE*',y=370,size=120); w('same',2*BT,LONG,'*HARDER* and\n*HARDER*',y=385,size=120)
w('why',.05,2*BT-.02,"It can't feel\n*PAWS*",y=375,size=116); w('why',2*BT,END,"It only knows\nit's *TILTED*",y=375,size=116)
w('motors',.05,END,'So it adds *POWER*',y=1368,size=100)
w('letgo',.05,END,'So what if you\n*LET GO?*',y=375,size=116)
w('drop',2*BT-.05,LONG-.08,'The *OTHER* way\nalmost *2 METRES*',y=400,size=108)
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
def poly(im,P,c,al=1.,edge=16):
    if al<=0: return
    Q=(np.array(P)*16).astype(np.int32).reshape(-1,1,2); M=im.copy()
    if edge: cv2.polylines(M,[Q],True,(.03,.03,.035),edge,cv2.LINE_AA,4)
    cv2.fillPoly(M,[Q],col(c),cv2.LINE_AA,4); mix(im,M,al)
def arc(im,x,y,rx,ry,a0,a1,c,wd,al=1.):
    if a1>a0: line(im,[(x+rx*math.sin(q*D),y-ry*math.cos(q*D)) for q in np.linspace(a0,a1,max(3,int((a1-a0)/2)))],c,wd,al)
def bow(im,x,y,r,a0,a1,c,wd,al=1.):
    """a fat bent arrow round x,y from angle a0 to a1 (0 is up, clockwise)"""
    if abs(a1-a0)<12 or al<=0: return
    s=1 if a1>a0 else -1; hd=min(26,abs(a1-a0)*.5); b=a1-s*hd; pt=lambda q,R:(x+R*math.sin(q*D),y-R*math.cos(q*D)); n=24
    P=[pt(q,r+wd/2) for q in np.linspace(a0,b,n)]+[pt(b,r+wd*1.15),pt(a1,r),pt(b,r-wd*1.15)]+[pt(q,r-wd/2) for q in np.linspace(b,a0,n)]; poly(im,P,c,al)
def word(im,txt,x,y,size,c,al=1.,z=1.): post.put(im,post._card((txt,None,size,c)),x,y,z,al)
pop=lambda u:1+.22*math.exp(-u*11)-.3*max(0,1-u/.07)
def heat(k): k=cl(k); return tuple(int(lerp(p,q,k)) for p,q in zip(YL[:3],RED_[:3]))+(255,)
M0=FLY.of(FLY.m,TIP+.60,.05)                          # what it pushed with .6 s after the tilt
def push(T): return max(1.,FLY.of(FLY.m,min(T,GO-.14),.08)/M0)
def meter(im,T,y,t,al=1.):
    """how hard it turns against the paws, next to what that was .6 s after the tilt"""
    x=push(T); k=(x-1)/.8; c=heat(k); W=620; x0,x1=540-W/2,540+W/2; h=34; jx=5*k*math.sin(t*70); R=lambda a_,b,hh:[(a_+jx,y-hh),(b+jx,y-hh),(b+jx,y+hh),(a_+jx,y+hh)]
    poly(im,R(x0-12,x1+12,h/2+12),(26,27,31),.85*al,0); poly(im,R(x0,x0+W*cl(x/2.),h/2),c,al,0); word(im,f'x{x:.1f}',540+jx,y-110,150+int(24*cl(k)),c,al); word(im,'push',x0+62+jx,y-58,50,WHT,.95*al)
def rps(T): return [FLY.of(FLY.rps[:,i:i+1],T,.08)[0] for i in range(4)]
def extras(im,n,t):
    if n=='oB': word(im,'slow motion',540,1330,56,WHT,.95)
    if n=='drop' and t>.45:
        p,_q=FLY(D0+t); VIEW[0]=dropcam(t); x,y=seen(p); s=abs(seen(p+V((0,0,.1)))[1]-y); word(im,f'{max(0,p[0]):.1f} m',cl(x,190,890),y-s*.75-60,92,YL,ease(t,.45,.6))
    if n=='oC': meter(im,61.55+t,1390,t)
    if n=='same': meter(im,61.57+t,1395,t,ease(t,.02,.14))
    if n=='tilt':
        c=tiltcam(t); VIEW[0]=(V(c[0]),V(c[1]),c[2],c[3],c[4]); x,y=seen((0,0,HZ)); k=ease(t,2*BT,2*BT+.25); r=395+8*math.sin(t*14)
        bow(im,x,y,r,-104,-104+48*k,RED_,54,min(1,k*3)); bow(im,x,y,r,76,76+48*k,RED_,54,min(1,k*3))
    if n=='why':
        T=63.2+t*.5; k=ease(t,.30,.50); al=k; W=470; CXL=480; y=1330; b=26*ease(t,.55,1.15); hh=46; c=heat(b/26)
        if al>0:                                       # a spirit level: the bubble is all it goes by
            q=lambda L,H,X=480.:[(X+(L-H)*s1+H*math.sin(z),y-H*math.cos(z)) for s1,zz in ((1,np.linspace(0,math.pi,20)),(-1,np.linspace(math.pi,2*math.pi,20))) for z in zz]
            poly(im,q(W/2+16,hh+16),(26,27,31),.9*al,0); poly(im,q(W/2,hh),(150,214,70),.92*al,0); [line(im,[(CXL+s*70,y-hh),(CXL+s*70,y+hh)],(20,40,12),7,al) for s in (-1,1)]
            bx=CXL+(W/2-hh-22)*b/28; poly(im,q(56,34,bx),(236,255,205),al,8)
            if b>2: word(im,f'{b:.0f}°',CXL+W/2+112,y,88,c,al)
    if n=='motors':
        T=63.2+t*.5; c=topcam(t); VIEW[0]=(V(c[0]),V(c[1]),c[2],c[3],c[4]); p,qr=FLY(T); R_=rps(T); u=[r/FULL for r in R_]
        for j,i in enumerate((1,3,0,2)):
            C=p+qr@(MOT[i]+V((0,0,PZ))); x,y=seen(C); rx=abs(seen(C+qr@V((.0595,0,0)))[0]-x)*1.10; ry=abs(seen(C+qr@V((0,.0595,0)))[1]-y)*1.10; k=ease(t,.15+.12*j,.55+.12*j); f=u[i]; cc=RED_ if f>.6 else YL
            arc(im,x,y,rx,ry,0,360,(40,42,46),26,.7*min(1,k*4)); arc(im,x,y,rx,ry,0,360*f*k,cc,26,min(1,k*4))
            if k>0: word(im,f'{100*f*k:.0f}%',x,y,86 if f>.6 else 70,WHT,min(1,k*3))
_d=F.ov.draw; ALL=F.ov.T
def draw(im,t):
    x,u=F.at(min(F.n-1,int(t*F.fps+1e-4))); n=x.name; extras(im,n,t-a(n)); F.ov.T=[o for o in ALL if o['shot']==n]; _d(im,t)
F.ov.draw=draw
