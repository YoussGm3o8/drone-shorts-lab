# Words, heights and arrows, drawn over the finished pictures. Every word belongs to one shot, so an opening never shows its neighbour's words.
a=F.start; RED_=(255,84,62,255); WHT=(255,255,255,255); YL=(255,214,40,255); BLU=(96,178,255,255); ORN=(255,150,46,255); O=5*BT
N20,WINS=20,16          # of the counted flights
def w(shot,t0,t1,txt,**k): F.text(a(shot)+t0,a(shot)+t1,txt,**k); F.ov.T[-1]['shot']=shot
w('oA',-.3,1.02,'Motors *OFF*',y=330,size=140,key=RED_); w('oA',1.04,O,'Which lands\n*FIRST?*',y=345,size=126)
w('oB',-.3,1.02,'Hovering vs\n*77 km/h*',y=345,size=120); w('oB',1.04,O,'Motors *OFF.*\nWho lands first?',y=345,size=104,key=RED_)
w('oC',-.3,1.30,'I turn *BOTH*\ndrones off',y=330,size=116,key=RED_); w('oC',1.35,O,'Which lands\n*FIRST?*',y=330,size=126)
w('oD',-.3,1.22,'One of these\nlanded *FIRST*',y=330,size=118); w('oD',1.24,O,'The *hovering* one\nor the *77 km/h* one?',y=330,size=86)
w('oE',-.3,1.45,"Your teacher\nsays it's a *TIE*",y=300,size=104); w('oE',1.50,O,'Your teacher\nforgot *AIR*',y=300,size=112,key=RED_)
w('go',.04,1.02,'Same *height*',y=345,size=118); w('go',1.04,4*BT-.02,'Same *moment*',y=345,size=118)
w('wide',.04,4*BT-.02,'Place your *BETS*',y=300,size=118)
w('board',.04,1.50,"School says\nit's a *TIE*",y=300,size=116); w('board',1.56,6*BT-.02,"It is, with\n*NO AIR*",y=300,size=116,key=RED_)
w('air',.04,1.02,'But there *IS*',y=345,size=118); w('air',1.04,6*BT-.02,'And speed makes\nit push *HARDER*',y=345,size=100)
w('hit',1.52,2.62,'*HOVERING*\nlands first',y=330,size=122,key=BLU); w('hit',2.64,7*BT-.02,'In *16* out of\n*20* drops',y=330,size=112)
w('why',.04,5*BT-.02,'Part of that push\n*holds it up*',y=330,size=100)
w('loop',.04,3*BT+.3,'*Double*\nor nothing?',y=330,size=122)
VIEWS={int(k):v for k,v in json.load(open(os.path.join(HERE,'data','views.json'))).items()} if os.path.exists(os.path.join(HERE,'data','views.json')) else {}; NOWI=[0]          # the camera of every picture that gets circles or arrows, from views.py
def seen(p):
    """where a point of the world lands on the picture, with the camera that drew it"""
    from r21.film import hand
    e,at,fov,t,held=VIEWS[NOWI[0]] if NOWI[0] in VIEWS else VIEW[0]; e=V(e); at=V(at); d=at-e; L=d.length; d=d/L; r=d.cross(V((0,0,1))).normalized(); u=r.cross(d)
    if held: h=hand(t,held,0); e=e+r*h[0]+u*h[1]; at=at+r*(h[0]+L*math.radians(h[3]))+u*(h[1]+L*math.radians(h[4]))
    d=(at-e).normalized(); r=d.cross(V((0,0,1))).normalized(); u=r.cross(d); q=V(p)-e; f=960/math.tan(math.radians(fov/2)); return 540+f*q.dot(r)/q.dot(d),960-f*q.dot(u)/q.dot(d)
def word(im,txt,x,y,size,c,al=1.,z=1.,sub=None): post.put(im,post._card((txt,sub,size,c)),x,y,z,al)
def alpha(im,M,k): im[:]=im*(1-k)+M*k
def arrow(im,p,q,c,wd=26,al=1.):
    """a fat arrow from p to q with a dark edge"""
    p,q=np.array(p,float),np.array(q,float); d=q-p; L=np.linalg.norm(d)
    if L<8 or al<=0: return
    d/=L; n=np.array((-d[1],d[0])); h=min(L*.6,wd*2.0); m=q-d*h; P=np.array([p+n*wd/2,m+n*wd/2,m+n*wd*1.25,q,m-n*wd*1.25,m-n*wd/2,p-n*wd/2]); M=im.copy(); s=im.max()>2 and 255 or 1
    cv2.polylines(M,[(P*16).astype(np.int32)],True,(.03*s,.03*s,.035*s),14,cv2.LINE_AA,4); cv2.fillPoly(M,[(P*16).astype(np.int32)],tuple(x/255*s for x in c[:3]),cv2.LINE_AA,4); alpha(im,M,al)
def push(f,T,dt=.12):
    """what the air does to it, in g, out of the log: its acceleration without gravity"""
    i,j=np.searchsorted(f.t,(T-dt,T+dt)); A=(f.v[j]-f.v[i])/(f.t[j]-f.t[i]); return V(A+np.array((0,0,9.81)))/9.81
def tags(im,T,y=1330,X=(300,740)):
    for f,x,c in ((H_,X[0],BLU),(F_,X[1],ORN)):
        v=f.height(T)
        if f is F_ and T>=f.tg: word(im,f'+{GAP:.1f}',x,y,150,YL,sub='s later')
        else: word(im,f'{max(0,v)*(T<f.tg):.0f}',x,y,150,c,sub='m up')          # a bounce isn't a fall, so it stays at 0
def extras(im,n,t):
    if n=='go': tags(im,.03+t*.30)
    if n=='wide':
        T=WIDE(t)
        for f,c in ((H_,BLU),(F_,ORN)): x,y=seen(f.pos(T)); M=im.copy(); cv2.circle(M,(int(x*16),int(y*16)),34*16,(.03,.03,.035),13,cv2.LINE_AA,4); cv2.circle(M,(int(x*16),int(y*16)),34*16,tuple(q/255 for q in c[:3]),7,cv2.LINE_AA,4); alpha(im,M,1.)
    if n=='hit':
        T=landT(t); tags(im,T,1345,(235,835))
    if n=='air' and t>.1:
        T=.55+t*.45; b=F_.pos(T); v=V(F_.k(T,F_.v)); d=v.normalized(); k=ease(t,.15,.5)*(1-ease(t,2.9,3.0)); 
        for i,(o,s) in enumerate((((0,.17),1.),((0,.0),1.),((0,-.17),1.))):
            u=V((-d.z,0,d.x))*o[1]; ph=(t*1.1+i*.31)%1; p=b+d*(.42-.10*ph)+u; q=b+d*(.26-.10*ph)+u; arrow(im,seen(p),seen(q),WHT,20,.85*k*(min(1,ph*6)*min(1,(1-ph)*6)))
    if n=='why':
        T=WT+t*.03; of=whyof(T); g=ease(t,.15,.55); g2=ease(t,.75,1.10); S_=.40
        for f,o,c in ((H_,V((0,0,0)),BLU),(F_,of,ORN)):
            p=f.pos(T)+o+V((0,-.05,.05)); A=push(f,WT); 
            arrow(im,seen(p),seen(p+A*S_*g),c,24,1.-.55*g2)
            if g2>0: arrow(im,seen(p),seen(p+V((0,0,A.z))*S_*g2),YL,30,1.)
_d=F.ov.draw; ALL=F.ov.T
def draw(im,t):
    i=min(F.n-1,int(t*F.fps+1e-4)); x,u=F.at(i); n=x.name; NOWI[0]=i; extras(im,n,u/F.fps); F.ov.T=[o for o in ALL if o['shot']==n]; _d(im,t)
F.ov.draw=draw
