# Words, arrows, the round's number and the face in the corner, drawn over the finished pictures. Every word belongs to one shot.
a=F.start; RED_=(255,70,52,255); GRN=(96,235,90,255); WHT=(255,255,255,255); YL=(255,214,40,255); END=4*BT; CY=790
def w(shot,t0,t1,txt,**k): F.text(a(shot)+t0,a(shot)+t1,txt,**k); F.ov.T[-1]['shot']=shot
w('oA',-.3,END,'What if the arms\nget *SOFTER?*',y=400,size=116)
w('oB',-.3,END,'This drone has\n*NOODLE* arms',y=390,size=116)
w('oC',-.3,END,'Arms made of\n*POOL NOODLE*',y=390,size=112)
w('oD',-.3,END,'Stiff to *NOODLE*\nWho can fly?',y=390,size=112)
w('oE',-.3,END,'Would you\n*FLY* this?',y=390,size=124)
w('r0',.12,END-.03,'All four push *UP*',y=CY,size=96)
w('r33',.10,3*BT-.02,'The arms *BEND*',y=CY,size=100); w('r33',3*BT,6*BT-.03,'Shaky, but it *FLIES*',y=CY,size=86)
w('r67',.10,3*BT-.02,'They *FLAP*',y=CY,size=110); w('r67',3*BT,6*BT-.03,'All by *THEMSELVES*',y=CY,size=90)
w('fold',.10,2*BT-.02,'*FULL* power',y=CY,size=110); w('fold',2*BT,END-.03,'Going *NOWHERE*',y=CY,size=104)
w('why',.05,2*BT-.02,'They push *SIDEWAYS*',y=CY,size=86); w('why',2*BT,END-.03,'Not *UP*',y=CY,size=120)
def seen(p):
    """where a point of the world lands on the picture, with the camera kept in VIEW"""
    from r21.film import hand
    e,at,fov,t,held=VIEW[0]; d=at-e; L=d.length; d=d/L; r=d.cross(V((0,0,1))).normalized(); u=r.cross(d)
    if held: h=hand(t,held,0); e=e+r*h[0]+u*h[1]; at=at+r*(h[0]+L*math.radians(h[3]))+u*(h[1]+L*math.radians(h[4]))
    d=(at-e).normalized(); r=d.cross(V((0,0,1))).normalized(); u=r.cross(d); q=V(p)-e; f=960/math.tan(math.radians(fov/2)); return 540+f*q.dot(r)/q.dot(d),960-f*q.dot(u)/q.dot(d)
def col(c): return tuple(x/255 for x in c[:3])
def poly(im,P,c,al=1.,edge=16):
    if al<=0: return
    Q=(np.array(P)*16).astype(np.int32).reshape(-1,1,2); M=im.copy()
    if edge: cv2.polylines(M,[Q],True,(.03,.03,.035),edge,cv2.LINE_AA,4)
    cv2.fillPoly(M,[Q],col(c),cv2.LINE_AA,4); im[:]=im*(1-al)+M*al
def arrow(im,p,q,c,wd,al=1.):
    p=np.array(p); q=np.array(q); d=q-p; L=np.linalg.norm(d)
    if L<8 or al<=0: return
    d=d/L; n=np.array([-d[1],d[0]]); hd=min(wd*1.7,L*.6); b=q-d*hd; poly(im,[p+n*wd/2,b+n*wd/2,b+n*wd*1.25,q,b-n*wd*1.25,b-n*wd/2,p-n*wd/2],c,al,14)
def word(im,txt,x,y,size,c,al=1.,z=1.): post.put(im,post._card((txt,None,size,c)),x,y,z,al)
pop=lambda u:1+.20*math.exp(-u*11)-.3*max(0,1-u/.07) if u>=0 else 1.
def label(im,pc,u): 
    c={0:WHT,33:(255,206,40,255),67:(255,142,36,255),100:(255,92,160,255)}[pc]; word(im,f'*{pc}%*',305,345,210 if pc<100 else 184,c,1.,pop(u)); word(im,'SOFT',305,492,104,WHT)
# the face: a small film of its own (face.py)
FS=[]
def faces():
    if not FS:
        import glob
        for q in sorted(glob.glob(os.path.join(HERE,'out/face/parts/*.mkv'))):
            c=cv2.VideoCapture(q)
            while True:
                ok,f=c.read()
                if not ok: break
                FS.append(cv2.resize(f,(FW,FH),interpolation=cv2.INTER_AREA)[...,::-1].copy())  # small and in whole numbers: the full film is 12 GB
    return FS
FX,FY,FW,FH=672,262,330,367; yy,xx=np.mgrid[0:FH+24,0:FW+24].astype(np.float32); _r=lambda r,m:np.clip(.5-(np.hypot(np.maximum(np.abs(xx-(FW+23)/2)-(FW/2+m-r),0),np.maximum(np.abs(yy-(FH+23)/2)-(FH/2+m-r),0))-r),0,1)[...,None]
M_IN,M_OUT=_r(34,0),_r(43,9)
def face_in(im,i,z=1.):
    f=faces(); 
    if not f: return
    q=f[min(i,len(f)-1)].astype(np.float32)/255; B=np.pad(q,((12,12),(12,12),(0,0)),'edge'); R=im[FY-12:FY+FH+12,FX-12:FX+FW+12]; R[:]=R*(1-M_OUT)+np.float32([.97,.97,.95])*M_OUT; R[:]=R*(1-M_IN)+B*M_IN
PC={'r0':0,'r33':33,'r67':67,'fold':100,'why':100,'drop':100}; I0=sum(x.n for x in F.shots[:5])
def motors(k,T,t,off=0.,scale=.011,c=GRN,im=None,al=1.,wd=40,who=range(4),outside=False):
    p,q,J=FL[k](T); d=DD[k]
    for i in who:
        P,e,M=frames(k,J)[i]; u=M@V((0,0,1)); m=p+q@(e+u*(fr.TOP+.02)); n=q@u; f=float(FL[k].of(FL[k].T,T,.05)[i]); L=f*scale*al; z=p+q@(e+u*.01); arrow(im,*((seen(z-n*(.055+L)),seen(z-n*.055)) if outside else (seen(m),seen(m+n*L))),c,wd,min(1,al*3))
class _D: kind=1
DD=[None]*4
def frames(k,J): d=_D(); d.kind=k; return Drone.frames(d,J if k else None)
def extras(im,n,t,i):
    if n in PC: label(im,PC[n],t if n not in ('why','drop') else 9.); face_in(im,i-I0)
    if n=='loop': k=min(3,int(t/(BT*.66))); label(im,(100,67,33,0)[k],t-k*BT*.66 if k else 9.)
    if n=='oD':
        T=.95+t*.85; u=OD
        VIEW[0]=(V(ODE),V((.6,0,.72+.40*ease(t,.4,1.9))),25,t,.12)
        for k,x in ((0,0),(1,33),(2,67),(3,100)): p=FL[k](T)[0]+V(u[k]); X,Y=seen(p+V((0,0,-.16))); word(im,f'*{x}%*',X,Y+42,64,{0:WHT,33:(255,206,40,255),67:(255,142,36,255),100:(255,92,160,255)}[x])
    if n=='r0':
        T=2.15+t; p=FL[0](T)[0]; z=p.z+.17; VIEW[0]=(V((-6.3,-.55,.95))+V((0,0,.35*(z-.5))),V((0,0,z)),21,t,.10); motors(0,T,t,c=GRN,im=im,al=ease(t,.2,.55),scale=.055)
    if n=='why': u=t/1.87; VIEW[0]=(V((-2.75+.12*u,-.62,.62)),V((0,0,.34)),26,t,.10); motors(3,whyT(t),t,c=RED_,im=im,al=ease(t,.10,.45),scale=.0150,wd=58,who=(1,3),outside=True)
    if n in('r33','r67') and t>3*BT: word(im,'slowed 4x',540,CY+96,54,WHT,.95)
_d=F.ov.draw; ALL=F.ov.T
def draw(im,t):
    i=min(F.n-1,int(t*F.fps+1e-4)); x,u=F.at(i); n=x.name; extras(im,n,t-a(n),i); F.ov.T=[o for o in ALL if o['shot']==n]; _d(im,t)
F.ov.draw=draw
