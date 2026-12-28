"""I Forgot One Strap"""
from r22lib import *
from r21 import world
F=Film('strap',exposure=-.42); F.gr.update(contrast=1.0,sat=1.12); L=Log('strap'); OFF,OUT=L.ev['off'],L.ev['out']
# ---- the battery: where it is and how it's turned, worked out once for the whole flight
N=L.n; dt=L.dt; TT=np.arange(N)*dt; C=L.ch; BP=ned(np.stack([C['bn'],C['be'],C['bd']],1)); ANCH=V((.085,0,-.022)); HZ=.0535
def rotv(q,v): return Quaternion(q)@V(v)
def prep():
    P=np.zeros((N,3)); Q=np.zeros((N,4)); io=int(OFF/dt); ix=int(OUT/dt)+2; w=V((0,0,0)); q=None; dq=None
    for i in range(N):
        b=Quaternion(L.q[i]); c=V(L.p[i])
        if C['st'][i]<2: P[i]=c+b@V((C['rf'][i],-C['rr'][i],HZ)); Q[i]=b; q=b.copy(); lift=V(P[i])-V(BP[i]); continue
        a=c+b@ANCH; p=V(BP[i])+lift*math.exp(-(i-io)*dt/.05); u=(a-p)
        if C['st'][i]==2:
            u=u.normalized(); x=-(q@V((1,0,0))); e=x.cross(u); k=cl((i-io)*dt/.12); acc=e*(900 if k>=1 else 260*k)-w*(26 if k>=1 else 3); 
            if k<.6: acc+=(b@V((0,1,0)))*30
            w=w+acc*dt
        else:
            if p.z<.16 and i>ix+60: f=q@V((0,0,1)); f=f if f.z>0 else -f; e=f.cross(V((0,0,1))); w=w+(e*160-w*14)*dt
            else: w=w*(1-.15*dt)
        if w.length>1e-6: q=Quaternion(w.normalized(),w.length*dt)@q
        q.normalize(); P[i]=p; Q[i]=q
        if C['st'][i]==3 and p.z<.05: P[i,2]=max(p.z,.019)
    return P,cont(Q)
BAT_P,BAT_Q=prep()
BO=[None]      # a set place for the battery in the one shot on the ground
def bat(t): i,f=L.ix(t); q=BAT_Q[i]*(1-f)+BAT_Q[i+1]*f; return (V(BAT_P[i]*(1-f)+BAT_P[i+1]*f),Quaternion(q/np.linalg.norm(q))) if BO[0] is None else BO[0]
# ---- things
@mat
def cabr(): return mats.paint('cabr',(.55,.012,.008),.35,wear=.1,dust=.1,scuff=.3,edge=0,size=.1)
@mat
def cabb(): return mats.paint('cabb',(.012,.012,.013),.4,wear=.1,dust=.1,scuff=.3,edge=0,size=.1)
@mat
def gold(): return mats.flat('gold',(.85,.55,.16),.25,1)
@mat
def white2(): return mats.paint('white2',(.55,.545,.52),.5,wear=.2,dust=.15,scuff=.5,size=.2,edge=0)
def battery():
    B=Builder(); B.box('batyel',(.128,.046,.036),bevel=.005); B.box('white2',(.082,.0466,.022),(.004,0,0),bevel=.0003); B.box('white2',(.082,.032,.0366),(.004,0,0),bevel=.0003)
    for z,r in ((.01845,(0,0,0)),(-.01845,(180,0,0))): B.text('cabb','5000',.019,(.004,.004,z),r); B.text('cabr','22.2 V',.0085,(.004,-.0095,z),r)
    for s in (1,-1): B.text('cabb','5000',.016,(.004,-s*.0234,0),(90,0,0) if s>0 else (90,0,180))
    B.box('cabb',(.006,.040,.030),(-.0635,0,0),bevel=.002); return B.build('bat')
def plugs():
    a=Builder(); a.box('xt60',(.0165,.0158,.0082),(-.0082,0,0),bevel=.0016); a.box('xt60',(.004,.0168,.0092),(-.0145,0,0),bevel=.001)          # half on the drone, pins out of +x
    for y in (.0042,-.0042): a.cyl('gold',.0018,.013,(.0062,y,0),'x',14,.0006)
    b=Builder(); b.box('xt60',(.0165,.0158,.0082),(.0084,0,0),bevel=.0016); b.box('xt60',(.004,.0168,.0092),(.0147,0,0),bevel=.001)
    for y in (.0042,-.0042): b.cyl('cabb',.0022,.0006,(-.0001,y,0),'x',14)
    o=[a.build('plA'),b.build('plB')]
    for q in o: q.rotation_mode='QUATERNION'
    return o
def lead(t):
    """the two cables: drone -> plug half A | plug half B -> battery. returns ends and directions in the world"""
    c=L.pos(t); b=L.quat(t); p,q=bat(t); a=c+b@ANCH; e=p+q@V((-.066,0,0)); st=L.get('st',t); gap=L.get('plug',t)/1000*1.0 if t<OUT else 0
    if t<OFF: s=cl((C['rf'][min(N-1,int(t/dt))])/.088); m=c+b@V((.02+.075*s,.052-.02*s,.012-.012*s)); d=(b@V((-.5,.6,.9-.4*s))).normalized(); return a,b,m,d,e,q,gap
    if t<OUT:
        k=cl((t-OFF)/.12); u=(e-a); m0=c+b@V((.095,.032,.0)); m=m0.lerp(a+u*.48,k); d=(b@V((-.5,.6,.5))).normalized().lerp(u.normalized(),k).normalized(); return a,b,m,d,e,q,gap
    return a,b,None,None,e,q,0
def half(t,A=True):
    a,b,m,d,e,q,g=lead(min(t,OUT-.001) if t<OUT else OUT-.001)
    if t>=OUT:
        s=t-OUT; a,b,_,_,e,q,_=lead(t)
        if A: d=(b@V((.35,0,-.9))).normalized(); d=(d+V((0,0,.6*min(1,s*2)))).normalized(); return a+d*.052,d
        d=(q@V((1,0,0))); d=(d+V((0,0,-.5))*min(1,s*3)).normalized(); return e-d*.055+V((0,0,.01)),d
    return (m-d*g/2,d) if A else (m+d*g/2,d)
def cab(side,A):
    def f(t):
        a,b,_,_,e,q,_=lead(t); m,d=half(t,A); s=d.cross(V((.2,.1,1))).normalized(); 
        if s.dot(b@V((0,1,0)))<0: s=-s
        o=s*side*.0042
        if A: x0=a+b@V((-.03,side*.006,.006)); return bez(x0,x0+b@V((.03,side*.004,-.004)),m+o-d*.045,m+o-d*.015,22)
        x1=e+q@V((.004,side*.007,.004)); return bez(m+o+d*.015,m+o+d*.04,x1+q@V((-.032,0,0)),x1,22)
    return f
def rig(S):
    S.q=craft.quad(armc='armo',accent='alu',battery=False,straps=False,prop_r=.13,gps=True); S.b=battery(); S.b.rotation_mode='QUATERNION'; S.A,S.B=plugs(); S.cab=[(Cable(f'c{i}',m,.0021),i*0+s,h) for i,(m,s,h) in enumerate((('cabr',1,True),('cabb',-1,True),('cabr',1,False),('cabb',-1,False)))]
def put(S,t,o):
    """everything at flight time t, moved by o"""
    S.q.pose(L.pos(t)+o,L.quat(t),L.spins(t,S.q.cw)); p,q=bat(t); S.b.location=p+o; S.b.rotation_quaternion=q
    for ob,A in ((S.A,True),(S.B,False)):
        m,d=half(t,A); y=d.cross(V((0,0,1))).normalized(); 
        if y.dot(L.quat(t)@V((0,1,0)))<0: y=-y
        z=d.cross(y); ob.location=m+o; ob.rotation_quaternion=Matrix((d,y,z)).transposed().to_quaternion()
    for c,s,A in S.cab: f=cab(s,A); c.at(lambda u:np.array([V(x)+o for x in f(tm(S,u))]),NOW.t)
def tm(S,u): return S.tm(u)
def go(S,t,a,rate,y0=12.,x0=0.,bo=None):
    """film time -> flight time a + rate*t, with the start of the shot moved to y0. gives (flight time, offset, drone, smoothed drone)"""
    S.tm=(lambda u:a+rate*u) if not callable(rate) else (lambda u:a+rate(u)); T=S.tm(t); BO[0]=bo; o=V((x0,y0-L.pos(a).y,0)); put(S,T,o); return T,o,L.pos(T)+o
@F.scene('road')
def road(S): rig(S); avenue(sun=(38,38)); world.haze(1100)
def frame3(f,r,u): return V((r,f,u))          # forward, right, up from the drone -> world (it flies north)
# ---- shots
@F.shot(1.6,'road')
def hook(S,t):
    T,o,p=go(S,t,12.02,.215); b=p+frame3(.10,0,.06); cam(b+frame3(.52-.05*t,.40,.17),b+frame3(-.045,-.02,.035),42,focus=bat(T)[0]+o,fstop=5,t=t,held=.25)
@F.shot(2.1,'road')
def slow(S,t):
    T,o,p=go(S,t,4.0,1.); cam(p+frame3(.35+.12*t,.95,.16),p+frame3(.0,0,-.02),40,focus=p,fstop=5,t=t,held=.5)
@F.shot(1.9,'road',exposure=.25)
def fast(S,t):
    T,o,p=go(S,t,10.05,1.,-10); cam(p+frame3(.98-.22*t,-.34,.40-.06*t),p+frame3(-.02,0,-.09),52,focus=bat(T)[0]+o,fstop=6,t=t,held=1.2)
@F.shot(1.1,'road')
def slip(S,t):
    T,o,p=go(S,t,11.95,.68); cam(p+frame3(.85,.34,-.20),p+frame3(.03,0,-.04),46,focus=p+V((0,.1,0)),fstop=6,t=t,held=.8,hits=[((12.44-11.95)/.68,1.)])
@F.shot(1.3,'road')
def yank(S,t):
    T,o,p=go(S,t,12.27,.55); cam(p+frame3(.10,.98,-.02),p+frame3(.05,0,-.07),42,focus=p,fstop=6,t=t,held=.6,hits=[((12.44-12.27)/.55,1.4)])
@F.shot(2.4,'road')
def flies(S,t):
    T,o,p=go(S,t,14.0,1.); cam(p+frame3(.85-.12*t,.62,-.30),p+frame3(.02,0,-.07),46,focus=p,fstop=6,t=t,held=1.)
@F.shot(2.0,'road')
def plug(S,t):
    T,o,p=go(S,t,19.4,.62); m=half(T)[0]+o; c=p+frame3(.09,0,-.10); f=lerp(c,m,.75); cam(f+frame3(.17,.20,-.07),f,34,focus=m,fstop=5,t=t,held=.3)
@F.shot(1.4,'road')
def stop(S,t):
    T,o,p=go(S,t,20.75,1.); cam(p+frame3(.45,1.05,-.22),p+frame3(.03,0,-.05),44,focus=p,fstop=6,t=t,held=.9)
@F.shot(1.1,'road')
def pops(S,t):
    T,o,p=go(S,t,22.93,.26); c=p+frame3(.06,0,-.12); u=min(T,OUT-.002); m=half(u)[0]-L.pos(u)+p; f=lerp(c,m,.7); cam(f+frame3(.20,.22,-.10),f,40,focus=m,fstop=5,t=t,held=.3)
X=-5.2
@F.shot(1.2,'road')
def drop(S,t):
    T,o,p=go(S,t,23.2,.75,8.,X); c=lerp(p,bat(T)[0]+o,.4); q=L.pos(23.2)+o; cam(V((X+1.35,q.y+.75,lerp(q.z,c.z,.86)+.62)),c,48,focus=c,fstop=6,t=t,held=.8)
@F.shot(1.0,'road')
def below(S,t):
    T,o,p=go(S,t,24.02,.86,8.,X); q=L.pos(24.8)+o; c=lerp(p,bat(T)[0]+o,.25); cam(V((q.x+1.15,q.y+1.25,max(.5,c.z-.35))),V((c.x,c.y,max(c.z,.35))),52,focus=c,fstop=7,t=t,held=.8,hits=[((24.86-24.02)/.86,2.)])
@F.shot(1.7,'road')
def ground(S,t):
    T,o,p=go(S,t,24.84,.9,8.,X,(L.pos(27)+V((.42,.42,-.085)),Euler((math.pi/2+.12,.05,.55)).to_quaternion())); q=L.pos(27)+o; a=sum((L.pos(T+k) for k in np.linspace(-.02,.6,12)),V((0,0,0)))/12+o; c=lerp(a,q,.15)+V((.10,.06,0)); cam(V((q.x+1.0,q.y+1.30-.10*t,1.0)),V((c.x,c.y,c.z*.8)),46,focus=p,fstop=7,t=t,held=.5,hits=[(.02,2.2)])
@F.shot(.5,'road')
def again(S,t):
    T,o,p=go(S,t,12.24,.30); b=p+frame3(.10,0,.0); cam(b+frame3(.62,.30,-.12),b+frame3(.0,0,-.03),42,focus=bat(T)[0]+o,fstop=5,t=t,held=.3)
# ---- words and sound
def ft(shot,T,a,rate): return F.start(shot)+(T-a)/rate
F.text(-.2,1.15,'I forgot\none *STRAP*',hook=True,y=400)
F.text(1.2,2.4,'Can it\nstill *FLY?*',y=430)
F.text(2.45,3.65,'Slow:\nit *STAYS*',y=430)
F.text(3.75,5.45,'*FASTER...*',y=400); F.number(3.8,5.6,lambda t:f"{L.vel(10.05+min(1.9,t-3.7)).length*3.6:.0f}",'km/h',y=1310)
F.text(8.25,10.2,'It still\n*FLIES?*',y=430)
F.text(10.55,12.2,'Look at\nthe *PLUG*',y=1290)
F.text(17.55,18.75,'One *strap.*',y=430)
CATCH=ft('slip',12.44,11.95,.68); CATCH2=ft('yank',12.44,12.27,.55); POP=ft('pops',OUT,22.93,.26); LAND=ft('ground',24.86,24.84,.9); STOP=F.start('stop')
MAP=[('hook',12.02,.215),('slow',4.0,1),('fast',10.05,1),('slip',11.95,.68),('yank',12.27,.55),('flies',14.0,1),('plug',19.4,.62),('stop',20.75,1),('pops',22.93,.26),('drop',23.2,.75),('below',24.02,.86),('ground',24.84,.9),('again',12.24,.3)]
def snd(m):
    ts=[];r=[];g=[];w=[]
    for k,(n,a,q) in enumerate(MAP):
        t0=F.start(n); d=F.start(MAP[k+1][0])-t0 if k+1<len(MAP) else F.dur-t0
        for u in np.arange(0,d,.01): T=a+q*u; ts.append(t0+u); r.append(L.r4(T)*(q**.45)); g.append({'hook':1.7,'plug':.35,'pops':.7,'slow':.8}.get(n,1.)*(1 if T<OUT or n=='again' else 0)); w.append(L.vel(T).length*q**.3*(1.2 if n in('drop','below') else 1.) if n not in('ground',) else 1.5)
    ts=np.array(ts); m.motors(ts,np.array(r),np.array(g)*.75); m.air(ts,np.array(w),.45)
    # the battery scraping along the plate, then dropping off
    from r21 import sound as so; n=int(1.2*so.SR); x=so.band(so.noise(n,5),500,3800)*(.3+.7*np.abs(so.band(so.noise(n,6),None,24))*30)*np.linspace(.4,1,n)**1.5; m.add(x*.5,.05,.55); y=x[:int(.5*so.SR)]; m.add(y,F.start('slip')+.02,.5)
    for t,k in ((CATCH,1.),(CATCH2,1.15)): m.hit('box',t,k,boomy=.8); m.hit('metal',t,.22,boomy=0); m.whoosh(t-.05,.45,.5)
    pg=L.ch['plug']; last=0
    for sh,a,q in (('flies',14.0,1),('plug',19.4,.62),('stop',20.75,1)):
        t0=F.start(sh); d={'flies':2.4,'plug':2.0,'stop':1.4}[sh]
        for u in np.arange(0,d,1/60):
            i=int((a+q*u)/L.dt); j=int((a+q*(u+1/60))/L.dt)
            if pg[j]-pg[i]>.03 and t0+u-last>.09: last=t0+u; m.tick(t0+u,.35+.5*min(1,(pg[j]-pg[i])/.2)); 
    m.riser(STOP,1.6,.3); m.whoosh(STOP+.25,.6,.6); m.pop(POP,.9); m.hit('box',POP,.55,boomy=0); m.tick(POP,1.)
    m.whoosh(LAND-.05,.8,1.3,lo=160,hi=1500,peak=.85); m.hit('thud',ft('ground',24.67+.1,24.84,.9) if 0 else LAND-.17,.35,.3,boomy=.2); m.hit('crash',LAND,1.1,boomy=1.); m.hit('thud',LAND+.45,.35,boomy=.2); m.hit('wood',LAND+.8,.15,boomy=0)
    m.whoosh(F.start('again')+.1,.4,.4); m.whoosh(.12,.55,.5); m.hit('metal',.02,.18,boomy=0); m.music(CATCH,hush=(10.4,STOP),hits=[CATCH2],end=POP+.6,mood='tense')
F.sound=snd
if __name__=='__main__': F.main()
