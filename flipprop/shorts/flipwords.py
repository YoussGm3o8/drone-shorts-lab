# Words, arrows, rings and gauges, drawn over the finished pictures. Every word belongs to one shot, so an opening never shows its neighbour's words.
a=F.start; Y_=post.YEL; RED_=(255,84,62,255); WHT=(255,255,255,255); YL=(255,214,40,255)
def w(shot,t0,t1,txt,**k): F.text(a(shot)+t0,a(shot)+t1,txt,**k); F.ov.T[-1]['shot']=shot
END=4*BT
w('oA',-.3,1.10,'One propeller\n*UPSIDE DOWN*',y=375,size=112); w('oA',1.12,END,"It can't do\n*ONE* thing",y=1045,size=118)
w('oB',-.3,1.22,'One *WRONG*\npropeller\ndid *THIS*',y=800,size=116)
w('oC',-.3,END,'1 propeller\n*UPSIDE DOWN*',y=375,size=112)
w('oD',-.3,END,'Will it *FLY,*\nflip or fall?',y=345,size=112)
w('oE',-.3,END,'Spot the\n*MISTAKE*',y=400,size=128)
w('takeoff',.60,1.72,'It *FLIES*',y=400,size=140)
w('same',.05,2*BT-.02,'*UPSIDE DOWN,*\nsame spin',y=390,size=112); w('same',2*BT,END,'So it still\npushes *UP*',y=390,size=112)
w('half',.10,END,'But less than\n*HALF* as hard',y=390,size=112)
w('fast',.10,END,'Goes *FAST*',y=390,size=128)
w('right',.10,END,'Turns *RIGHT*',y=400,size=124)
w('above',.05,3*BT,'*LEFT* needs these\ntwo *FASTER*',y=340,size=104)
w('maxed',.10,3*BT,'This one is\nalmost *MAXED*',y=350,size=108,key=RED_)
w('stick',.05,2*BT,'So turn *LEFT...*',y=330,size=112)
w('drop',1.52,6*BT-.10,'It *DROPS*',y=400,size=150)
NUM={'oC':(0,176),'fast':(.0,190)}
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
def arc(im,x,y,r,a0,a1,c,wd,al=1.):
    if a1<=a0: return
    n=max(3,int((a1-a0)/2)); P=np.array([(x+r*math.sin(q*D),y-r*math.cos(q*D)) for q in np.linspace(a0,a1,n)]); M=im.copy(); cv2.polylines(M,[(P*16).astype(np.int32).reshape(-1,1,2)],False,col(c),wd,cv2.LINE_AA,4); mix(im,M,al)
def word(im,txt,x,y,size,c,al=1.,z=1.): post.put(im,post._card((txt,None,size,c)),x,y,z,al)
pop=lambda u:1+.22*math.exp(-u*11)-.3*max(0,1-u/.07)
def extras(im,n,t):
    if n=='oB' or (n=='drop' and False): word(im,'slow motion',765,1385,46,WHT,.9)
    if n=='oD': word(im,'upside down',690,1395,60,YL)
    if n in('oC','fast'): b,z=NUM[n]; post.put(im,post._card(('36','km/h',z,WHT)),540,1325,1.,1.)
    if n=='same':
        Y,c=samecam(t); VIEW[0]=c; x,y=seen(Y); k=ease(t,1.02,1.32); arrow(im,x,y-60,(200+14*math.sin(t*7))*k,YL,58,min(1,k*3))
    if n=='half':
        Y,R,c=halfcam(t); VIEW[0]=c; H=300
        for P,f,cc,tx,t0 in ((R,1.,WHT,'100%',.25),(Y,.44,YL,'44%',.55)):
            k=ease(t,t0,t0+.40); x,y=seen(P); x=cl(x,130,900); arrow(im,x,y-60,H*f*k,cc,52,min(1,k*3))
            if t>t0+.3: word(im,tx,min(x,824),y-60-H*f-62,84,cc,min(1,(t-t0-.3)/.08),pop(t-t0-.3))
    if n=='above':
        P,c=abovecam(t); VIEW[0]=c; o=.0605
        for i,t0 in ((2,.30),(3,.50)):
            k=ease(t,t0,t0+.25); x,y=seen(P[i]); x2,_=seen(P[i]+V((o,0,0))); R=abs(x2-x)*(1.10+.05*math.sin(t*16)); arc(im,x,y,R,0,-1 if k<=0 else 360*k,YL,16,min(1,k*2))
    if n=='maxed':
        Y,c=maxedcam(t); VIEW[0]=c; x,y=seen(Y); x2,_=seen(Y+V((.0605,0,0))); R=abs(x2-x)*1.10; k=ease(t,.35,1.05); al=ease(t,.25,.4); arc(im,x,y,R,0,360,(40,42,46),34,.75*al); h=k; c=tuple(int(lerp(p,q,h)) for p,q in zip(YL[:3],RED_[:3]))+(255,); arc(im,x,y,R,0,360*.90*k,c,30,al)
        if al>0: word(im,f'{90*k:.0f}%',x,y+R*.52,118,WHT,al)
_d=F.ov.draw; ALL=F.ov.T
def draw(im,t):
    x,u=F.at(min(F.n-1,int(t*F.fps+1e-4))); n=x.name; extras(im,n,t-a(n)); F.ov.T=[o for o in ALL if o['shot']==n]; _d(im,t)
F.ov.draw=draw
