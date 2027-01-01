# ---- the shared body, 555 frames. the beat is 15 frames
OPEN=os.environ.get('EVO_OPEN','')
def b(name): return F.start(name)
# crash and drop outs, low between them. 37, 3 and 81 are the ones that flip nearest to the lens
@shot('oa',75,'grid')
def _oa(S,t):
    water(S,'oa',t); [lift(S,i,t+.12) for i in range(100)]; c=cell(81); crabs(S,[],t); cam((c[0]-.35+.10*t,c[1]-1.75-.10*t,.30+.03*t),(c[0]+.10,c[1]+1.4,.42+.28*sm(.4,2.2,t)),58,focus=2.0,fstop=7,t=t,held=1.1)
@shot('ob',75,'solo')
def _ob(S,t):
    water(S,'ob',t); S.h.pose((0,6,.62+.02*math.sin(3*t)),Quaternion((1,0,0),.38+.04*math.sin(3*t))@yq(1.2+.55*t),ONS*t); hide(S); crabs(S,ring(3,.62,(0.,5.7),t,0,seed=4,a0=3.6,a1=5.6),t); cam((-.2,4.80-.05*t,1.16),(0,6,.72),52,focus=1.35,fstop=5.6,t=t,held=.9)
@shot('oc',75,'solo')
def _oc(S,t):
    water(S,'oc',t); hide(S); u=max(0,t-1.55); x=8.5*u**2; lean=.95*sm(1.45,1.75,t); z=.32+.02*math.sin(4*t)
    S.h.pose((-.36,6+x*.92,z+.20*x*.3),yq(1.5708)@Quaternion((0,1,0),lean),ONS*t); S.q.show(True); S.q.pose((.36,6+x,z-.01+.20*x*.3),yq(1.5708)@Quaternion((0,1,0),lean*1.02),ONS*t+1); crabs(S,[(-.05,5.55,1.57,0,.0)],t); cam((0,4.05,1.22),(0,6.15,.44),60,focus=2.1,fstop=6,t=t,held=.8)
@shot('od',75,'grid')
def _od(S,t):
    water(S,'od',t); [lift(S,i,t-.55) for i in range(100)]; crabs(S,[],t); u=sm(0,2.5,t); cam((C0[0]+.2,C0[1]-8.6+1.3*u,7.2-1.8*u),(C0[0],C0[1]+.5,.2),52,focus=10,fstop=11,t=t,held=.5)
@shot('oe',75,'solo')
def _oe(S,t):
    water(S,'oe',t); hide(S); par=gen(0)[54]['m']; S.h.show(True); S.h.set(par); S.h.pose((0,6,UP),yq(1.5708),0); family(S,(0,6),t-.35,.9,3); crabs(S,[],t); cam((0,3.95+.1*t,2.25),(0,6.12,.0),52,focus=3.0,fstop=8,t=t,held=.5)
def hide(S):
    [k.show(False) for k in S.k]; S.q.show(False); S.h.show(True); S.h.set(WIN+[None]*0); S.bar.hide_render=True; [setattr(o,'hide_render',True) for o in S.e]
KID=[p for p in gen(1) if p['par']==54 and p['id']!=54][:9]
KP=[(-.62,.78),(.62,.78),(-.62,-.02-.0),(.62,-.02),(-.62,-.82),(.62,-.82),(0,.98),(0,-1.02),(0,1.7)]
def family(S,c,t,dt=.13,n=8):
    """small copies slide out of the parent, their motors move to where the real child had them"""
    par=gen(0)[54]['m']
    for j,k in enumerate(S.k):
        t0=j*(dt if dt<.5 else .55); u=bk(t0,t0+.38,t); on=t>t0 and j<n; k.show(on)
        if not on: continue
        kp=KP[j] if dt<.5 else ((-.62,-.05),(.62,-.05),(0,-.85))[j]; to=match(par,KID[j]['m']); g=[1.-(0 if to[i] else sm(t0+.30,t0+.55,t)) for i in range(8)]; a=[to[i] or par[i] for i in range(8)]; k.set(mix(par,a,sm(t0+.25,t0+.55,t)),g); k.pose((c[0]+kp[0]*u,c[1]+kp[1]*u,UP+.30*math.sin(math.pi*min(1,max(0,(t-t0)/.38)))),yq(1.5708),0)
@shot('chaos',60,'grid')
def _b1(S,t):
    water(S,'chaos',t); [lift(S,i,t+.02) for i in range(100)]; c=cell(36); crabs(S,[(c[0]+.30,c[1]-1.05,1.0,t*8,0)],t); cam((c[0]+.12,c[1]-1.92,.92-.10*t),(c[0]+.02,c[1]+.35,.24),58,focus=2.0,fstop=7,t=t,held=1.2)
@shot('keep',45,'grid')
def _b2(S,t):
    water(S,'keep',t); r=np.random.default_rng(2).uniform(0,.42,100)
    for i in range(100):
        c=cell(i); d=S.D[i]; keep=i in BEST0; h=0 if keep else 9*max(0,t-.18-r[i])**2*2.2; d.pose((c[0]*(1+0*h),c[1],UP+h),yq(YAW[i]+h*.12*(1 if i%2 else -1)),0 if keep else ONS*t); d.show(h<11)
    crabs(S,[(C0[0]-3.0+.25*t,C0[1]-2.,1.57,t*9,0),(C0[0]+2.95-.2*t,C0[1]+2.4,1.57,t*9,0)],t); cam((C0[0],C0[1]-1.0,10.6-1.2*sm(.5,1.5,t)),(C0[0],C0[1]+.25,0),54,t=t,held=.3)
@shot('copy',60,'solo')
def _b3(S,t):
    water(S,'copy',t); hide(S); S.h.set(gen(0)[54]['m']); S.h.pose((0,6,UP),yq(1.5708),0); family(S,(0,6),t-.15,.15,8); crabs(S,[(-.62+.1*t,5.0-.5,1.57,t*9,0),(.75,7.25,-1.6,0,0),(.98,5.62,2.6,0,0)],t); cam((0,4.35,3.95-.15*t),(0,6.30,0),52,focus=4.0,fstop=9,t=t,held=.4)
FG=(0,1,2,4,9); FT=(0,.42,.84,1.16,1.5)
@shot('fam',60,'grid')
def _b4(S,t):
    water(S,'fam',t); j=max(i for i in range(5) if max(t,0)>=FT[i]); P=gen(FG[j]); r=(t-FT[j])
    for i in range(100):
        d=S.D[i]; c=cell(i); w=.12*(i//8)/12; k=j if (r>w or j==0) else j-1; p=gen(FG[k])[i]; d.paint(fcol(p['id'])); z=0 if j==0 else .35*math.sin(math.pi*min(1,max(0,(r-w)/.24)))
        d.show(True); d.set(p['m']); d.pose((c[0],c[1],UP+z),yq(1.5708),0)
    crabs(S,[(C0[0]-3.0+.25*t,C0[1]-3.-.2*k_,1.57,t*9,0) for k_ in range(2)]+[(C0[0]+2.95,C0[1]+2.4-.3*k_,1.57,t*9,0) for k_ in range(3)],t); cam((C0[0],C0[1]-2.6,10.2-.35*t),(C0[0],C0[1]+.25,0),54,t=t,held=.3)
RT=lambda t: 9+21*min(1,max(0,t/2.2))      # which round the family line is at
def hero(S,g):
    a=[q for q in LINE if q['gen']<=g]; i=len(a)-1; q=a[-1]; pr=LINE[max(0,i-1)]; u=sm(0,.9,g-q['gen']); S.h.set(mix(pr['m'],q['m'],u) if i else q['m'])
def arrive(n,t):
    """four crabs watch from the start, the others walk in one by one and stay on their own spot"""
    A=ring(n,.70,(0,6),0,1.,seed=5,out=.25); O=[2,6,10,14]+[i for i in (4,12,8,0,16,5,11,3,9,13,1,7,15) if i<n]; L=[]
    for j,i in enumerate(O):
        x,y,a,w,d=A[i]; t0=-9 if j<4 else .10+.15*(j-4); u=min(1,max(0,(t-t0)/.55)); q=1.1*(1-u)
        if t<t0: break
        L.append((x+q*(x)/math.hypot(x,y-6),y+q*(y-6)/math.hypot(x,y-6),a,w+q*22,u))
    return L
@shot('line',75,'solo')
def _b5(S,t):
    water(S,'line',t); hide(S); g=RT(t); hero(S,g); S.h.pose((0,6,.42+.03*math.sin(t*2*math.pi*2)),yq(1.5708+.5*(t-1.2)),ONS*t); crabs(S,arrive(17,t),t); cam((0,4.72,1.62),(0,6.04,.27),54,focus=1.75,fstop=8,t=t,held=.6)
@shot('win',45,'solo')
def _b6(S,t):
    water(S,'win',t); hide(S); S.h.pose((0,6,.36+.55*sm(.1,1.4,t)),Quaternion((1,0,0),1.0*sm(.0,.9,t))@yq(1.5708+.5-.5*t),ONS*t); crabs(S,ring(20,.62,(0,6),t,1.,seed=6,out=.7),t); cam((-.30,4.72,.26),(0,6,.40+.33*sm(.1,1.4,t)),54,focus=1.4,fstop=6,t=t,held=1.)
RI=7; RW=Trk(f'{DATA}/after/s1/win1_x.trk') if 0 else Trk(f'{DATA}/after/s1/win_{900001+RI}.trk'); RQ=Trk(f'{DATA}/after/s1/quad_{900001+RI}.trk'); ZR=-10.6
def race(S,T,ang):
    out=[]
    for d,K,lane in ((S.h,RW,-.36),(S.q,RQ,.36)): p=K.pos(T); q=V((lane+.05*p.x,p.y,p.z+ZR+UP)); d.pose(q,K.quat(T),ang); out.append(q)
    return out
@shot('race',75,'solo')
def _b7(S,t):
    water(S,'race',t); hide(S); S.q.show(True); T=6.10+.52*t; a,b=race(S,T,ONS*t); y=b.y; z=(a.z+b.z)/2; crabs(S,[],t); cam((.0,y+1.85-.10*t,z+.50),(-.0,y-1.,z+.0),60,focus=2.2,fstop=10,t=t,held=1.8)
def TF(t): return 10.62+.36*(1-(1-min(1,t/1.35))**2.2)      # time slows down to a stop at 5 s
@shot('fin',60,'solo')
def _b8(S,t):
    water(S,'fin',t); hide(S); S.q.show(True); T=TF(t); a,b=race(S,T,ONS*t*(1-.85*sm(.3,1.3,t))); m=(a+b)/2; crabs(S,[(a.x-1.3+.0*i,m.y-1.6+.75*i,-.1,0,1) for i in range(0)],t); u=bk(1.05,1.4,t)
    v=sm(0,1.2,t); cam((1.6,b.y+1.9-.2*v,m.z+.92),(-.1,b.y-1.2,m.z-.34),58,focus=b,fstop=11,t=t,held=.8)
    if t>1.05: z=min(a.z,b.z)-.10; S.bar.hide_render=False; S.bar.location=(0,a.y,z); S.bar.scale=(1,max(.01,(b.y-a.y)*u),1); [setattr(o,'hide_render',False) for o in S.e]; S.e[0].location=(0,a.y,z); S.e[1].location=(0,a.y+(b.y-a.y)*u,z)
MIN=[18,17,74,84,43,34,27,49]; ORD=[1,6,7,3]     # metres lost without motor i, small to big
def WHYI(t): return min(3,int(max(0,t-.1)/.4))
@shot('why',75,'solo')
def _b9(S,t):
    water(S,'why',t); hide(S); g=[1.]*8
    if t<1.7: k=ORD[WHYI(t)]; x=max(0,t-.1)%.4; g[k]=(1-sm(0,.08,x))+sm(.32,.40,x) if t>.1 else 1.
    S.h.set(WIN,g); S.h.pose((0,6,.50+.02*math.sin(5*t)),yq(1.5708+.12*math.sin(2*t))@Quaternion((0,1,0),-.0),ONS*t); crabs(S,ring(22,.74,(0,6),t,1.,seed=8,out=.8),t); cam((0,4.72,1.72),(0,6.04,.32),54,focus=1.75,fstop=8,t=t,held=.6)
# ---- the words
RED=(255,72,50,255); GRN=(120,255,120,255)
def op(n,t1,t2,s1=116,s2=116,cut=1.25,y=400): q=b(n); F.text(q,q+cut,t1,hook=True,y=y,size=s1); F.ov.T[-1]['cut']=q; F.text(q+cut+.04,q+2.45,t2,y=y,size=s2)
_draw=F.ov.draw
def draw(im,t):
    for o in F.ov.T:
        if 'cut' in o: o['t0']=o['cut']-(.3 if t>=o['cut'] else 0)
    _draw(im,t)
F.ov.draw=draw
op('oa','*100* random\ndrones','Only 10 get\nto have *BABIES*',134,112)
op('ob','*NOBODY*\ndesigned this','It *EVOLVED*\nfrom 100 others',134,112)
op('oc','Which one\nis *FASTER?*','One of them\n*EVOLVED*',130,124)
op('od','*3,100* test\nflights','to *EVOLVE*\none drone',134,130)
op('oe','What if drones\nhad *BABIES?*','Start with *100*\nrandom ones',116,112)
def tx(n,a,z,s,size=108,y=400,**k): q=b(n); F.text(q+a,q+z,s,y=y,size=size,**k)
tx('chaos',.02,1.0,'Some *CRASH*',122); tx('chaos',1.04,1.96,'Some never\n*TAKE OFF*',122)
tx('keep',.02,1.46,'Keep the *BEST 10*',104)
tx('copy',.02,1.96,'*COPY* them, with\nsmall *MISTAKES*',104)
tx('fam',.02,1.46,'Test, keep, copy,\n*REPEAT*',108); tx('fam',1.5,1.97,'Now all *ONE*\nfamily',118)
tx('line',.02,2.46,'30 rounds of\n*MISTAKES*',116)
tx('win',.02,1.46,'8 *CROOKED* arms',104)
tx('race',.02,2.4,'Faster than a\n*NORMAL* drone?',110)
tx('fin',1.0,1.97,'It *LOST*',150)
tx('why',.02,1.62,'Lose *ANY* arm\nand it gets slower',100); tx('why',1.66,2.46,'So it stays *STUCK*',100)
q0=b('fam'); F.number(q0+.0,q0+2.,lambda t:f'{FG[max(i for i in range(5) if t-q0>=FT[i]-1e-6)]}','round',y=1280)
q1=b('line'); F.number(q1,q1+2.5,lambda t:f'{int(RT(t-q1))}','round',y=1280)
q2=b('fin'); F.number(q2+1.1,q2+2.,lambda t:f'*{3.6*min(1,(t-q2-1.1)/.3+.001):.1f} m*','behind',y=1190,x=345,key=RED)
q3=b('why'); F.number(q3+.1,q3+1.7,lambda t:f'*-{MIN[ORD[WHYI(t-q3)]]} m*','',y=1250,key=RED)
