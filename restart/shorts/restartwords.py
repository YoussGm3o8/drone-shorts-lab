# Words, the height counter and the ring, drawn over the finished pictures. Every word belongs to one shot, so an opening never shows its neighbour's words.
a=F.start; RED_=(255,84,62,255); WHT=(255,255,255,255); YL=(255,214,40,255); GRN=(120,235,90,255)
def w(shot,t0,t1,txt,**k): F.text(a(shot)+t0,a(shot)+t1,txt,**k); F.ov.T[-1]['shot']=shot
O=4*BT
w('oA',-.3,O,'I switched it\n*OFF* mid-air',y=345,size=116)
w('oB',-.3,O,'*0.1 SECONDS*\ntoo late',y=330,size=118,key=RED_)
w('oC',-.3,O,'High up,\nmotors *OFF*',y=345,size=120)
w('oD',-.3,.60,'What if I\nswitch it...',y=330,size=112); w('oD',.60,O,'*OFF?*',y=350,size=170,key=RED_)
w('oE',-.3,1.0,'Worst place\nfor a *CAKE*',y=330,size=116); w('oE',1.02,O,'My drone is\n*FALLING* on it',y=330,size=108,key=RED_)
w('fifty',.38,1.9,'Back *ON*\nat *50 m*',y=345,size=120); w('fifty',2.15,6*BT-.02,'*Easy*',y=370,size=140)
w('forty',.02,1.35,'Again, but\nat *40 m*',y=345,size=116); w('forty',1.40,O-.02,'Still *fine*',y=370,size=128)
w('up',.03,3*BT,'At *35 m?*',y=345,size=140); w('close',1.78,5*BT-.02,'Saved by\n*13 cm*',y=330,size=124)
w('splat',.02,HIT-.02,'At *33 m?*',y=370,size=140,key=RED_); w('splat',HIT+.75,5*BT-.02,'And that was\n*FULL power*',y=330,size=110)
w('wake',.05,1.02,'Motors need\n*1 second*',y=345,size=116); w('wake',1.04,O-.02,"That's *22 m*\nof falling",y=345,size=116)
w('brake',.04,3*BT-.02,'Then *12 m*\nto stop',y=345,size=120)
w('loop',.05,2*BT+.3,'Off and on\n*AGAIN?*',y=345,size=120)
def seen(p):
    """where a point of the world lands on the picture, with the camera kept in VIEW"""
    from r21.film import hand
    e,at,fov,t,held=VIEW[0]; e=V(e); at=V(at); d=at-e; L=d.length; d=d/L; r=d.cross(V((0,0,1))).normalized(); u=r.cross(d)
    if held: h=hand(t,held,0); e=e+r*h[0]+u*h[1]; at=at+r*(h[0]+L*math.radians(h[3]))+u*(h[1]+L*math.radians(h[4]))
    d=(at-e).normalized(); r=d.cross(V((0,0,1))).normalized(); u=r.cross(d); q=V(p)-e; f=960/math.tan(math.radians(fov/2)); return 540+f*q.dot(r)/q.dot(d),960-f*q.dot(u)/q.dot(d)
def mix(im,L,k): im[:]=im*(1-k)+L*k
def word(im,txt,x,y,size,c,al=1.,z=1.): post.put(im,post._card((txt,None,size,c)),x,y,z,al)
def num(im,v,c=WHT,y=1335,al=1.,x=540):
    if v<1: post.put(im,post._card((f'{max(0,v)*100:.0f}','cm above',150,c)),x,y,1.,al)
    else: post.put(im,post._card((f'{v:.0f}','m up',150,c)),x,y,1.,al)
def ring(im,p,r,al=1.):
    x,y=seen(p); M=im.copy()
    for c,wd in (((.03,.03,.035),15),((1.,.84,.16),8)): cv2.circle(M,(int(x*16),int(y*16)),int(r*16),c,wd,cv2.LINE_AA,4)
    mix(im,M,al); return x,y
def extras(im,n,t):
    H=dict(oA=lambda:DA.height(-2.25+t*.9),oC=lambda:DC.height(-2.3+t*.9),fifty=lambda:D50.height(min(D50.tl,-.42+t)),forty=lambda:D40.height(min(D40.tl,.72+t)),up=lambda:DOK.height(-.10+t),close=lambda:DOK.height(min(DOK.tl,closeT(t))),splat=lambda:DNO.height(DNO.tl-HIT+t) if t<HIT else None,wake=lambda:None,brake=lambda:D40.height(min(D40.tl,1.12+t)))
    v=H[n]() if n in H else None
    if v is not None and v>=1: num(im,v,x=225 if n=='oA' else 540)          # there the patch with the cake sits in the middle
    if n=='close' and t>.8 and v<1: word(im,'slow motion',540,1385,48,WHT,.9)   # once the number is gone, they'd sit on each other
_d=F.ov.draw; ALL=F.ov.T
def draw(im,t):
    x,u=F.at(min(F.n-1,int(t*F.fps+1e-4))); n=x.name; extras(im,n,t-a(n)); F.ov.T=[o for o in ALL if o['shot']==n]; _d(im,t)
F.ov.draw=draw
