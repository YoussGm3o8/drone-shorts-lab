"""Five versions out of the same drawn shots. Everything is counted in beats of the song, so every cut sits on a beat and all five share one song.
python cut.py make A [B ..]    python cut.py look A 1.2,3.4    python cut.py info"""
import os,sys,math,subprocess; HERE=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[HERE,os.path.expanduser('~/k21')]
import numpy as np,cv2; cv2.setNumThreads(1)
import chip as C, jelly, office as O
from r21 import post; from r21.film import V,ease,cl
FPS=30; BEATS=52; N=696; DUR=N/FPS; DROP=32; B=lambda b:round(b*N/BEATS); T=lambda b:B(b)/FPS
OUT=os.path.join(C.F.out); Y=post.YEL; RED_=(255,66,48); WHT=(255,255,255); GRN=(96,235,120)
# (what, beats, seconds into the drawn shot, settings)
BACK=[('cut2',4,.10,{}),('spin2',6,T(32)-T(30),{}),('feed',3,None,dict(j='big',to=1)),('desk2',5,0.,{}),('new',2,.0,{}),('desk0',6,None,dict(zin=1))]
BACK[1]=('spin2',6,.158,{})
EDL={'A':[('feed',3,None,dict(j='small',to=1)),('desk1',7,0.,dict(zout=1)),('cut1',5,.15,{}),('rice',4,.2,{}),('spin1',7,.2,{})],
 'B':[('solid',4,0.,{}),('feed',2,None,dict(j='small',to=1)),('desk1',5,0.,dict(zout=1)),('cut1',5,.15,{}),('rice',3,.2,{}),('spin1',7,.2,{})],
 'C':[('rice',4,.2,{}),('feed',4,None,dict(j='small',to=1)),('desk1',7,0.,dict(zout=1)),('cut1',4,.35,{}),('spin1',7,.2,{})],
 'D':[('ask',4,.1,{}),('desk1',6,0.,dict(zin=1)),('feed',5,None,dict(j='small',to=-1)),('rice',4,.2,{}),('spin1',7,.2,{})],
 'E':[('cut1',5,.15,{}),('feed',4,None,dict(j='small',to=1)),('desk1',6,0.,dict(zout=1)),('rice',4,.2,{}),('spin1',7,.2,{})]}
CASE=dict(desk1='small',desk2='big',desk0='none')
def plan(v):
    """[(shot, first frame, end, first frame inside the shot, settings)]"""
    o=[]; b=0
    for n,k,u,s in EDL[v]+BACK: a,e=B(b),B(b+k); o.append([n,a,e,None if u is None else round(u*FPS),dict(s)]); b+=k
    assert b==BEATS,(v,b)
    for i,q in enumerate(o):
        if q[0]=='desk0': q[3]=84-(q[2]-q[1])
        if q[0]=='feed': q[3]=(o[i+1][3]-(q[2]-q[1])) if q[4]['to']>0 else o[i-1][3]+o[i-1][2]-o[i-1][1]
    return o
def at(v,name,n=0): return [q for q in plan(v) if q[0]==name][n][1]/FPS
# ---------------------------------------------------------------- pictures
_P={}; LIFT=np.clip(255*(np.arange(256)/255.)**.80+.5,0,255).astype(np.uint8)        # a bit brighter, phones are small and dim
def part(n,f):
    """frame f of a drawn shot, 0..1"""
    if n not in _P:
        c=cv2.VideoCapture(C.F.part(n)); L=[]
        while 1:
            ok,im=c.read()
            if not ok: break
            L.append(LIFT[im[...,::-1]])
        _P[n]=L
    return _P[n][min(f,len(_P[n])-1)]
LOGS={}
def log(j):
    if j not in LOGS: LOGS[j]=jelly.Log(j)
    return LOGS[j]
def camera(j,f,off=0):
    """what the drone's camera records: feed picture f, bent by the shake at that moment"""
    im=cv2.resize(part('feed',(f+off)%90),(1188,2112),interpolation=cv2.INTER_CUBIC); return np.clip(jelly.bend(im,log(j),60+f/50.),0,255).astype(np.uint8)
def seen(p):
    e,a,fov=C.DESK; d=(a-e).normalized(); r=d.cross(V((0,0,1))).normalized(); u=r.cross(d); q=V(p)-e; f=960/math.tan(math.radians(fov/2)); return 540+f*q.dot(r)/q.dot(d),960-f*q.dot(u)/q.dot(d)
QUAD=np.array([seen(p) for p in O.Phone.corners(k=1.32,**C.PH)],np.float32); FULL=np.array([(-6,-6),(1086,-6),(1086,1926),(-6,1926)],np.float32)
def desk(n,f,z):
    """the room with the camera picture on the phone. z=1: the phone fills the screen"""
    bg=part(n,f); q=QUAD*(1-z)+FULL*z; fd=camera(CASE[n],f,56 if n=='desk0' else 0)
    if z>0: bg=cv2.warpPerspective(bg,cv2.getPerspectiveTransform(QUAD,q),(1080,1920),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    w=max(np.linalg.norm(q[1]-q[0]),40); s=min(1.,w*1.15/1080); im=cv2.resize(fd,None,fx=s,fy=s,interpolation=cv2.INTER_AREA) if s<1 else fd; h,ww=im.shape[:2]; M=cv2.getPerspectiveTransform(np.array([(0,0),(ww,0),(ww,h),(0,h)],np.float32)-.5,q); a=im.astype(np.float32)/255; p=np.pad(a,((3,3),(3,3),(0,0)),mode='edge'); k=np.pad(np.ones((h,ww),np.float32),3); S=M@np.array([[1,0,-3],[0,1,-3],[0,0,1]],np.float64)
    W=cv2.warpPerspective(p,S,(1080,1920),flags=cv2.INTER_CUBIC); K=np.clip(cv2.warpPerspective(k,S,(1080,1920),flags=cv2.INTER_LINEAR),0,1)[...,None]; g=bg.astype(np.float32)/255; g=np.clip(g,0,1); return g*(1-K)+(1-(1-g*.35*(1-z))*(1-np.clip(W,0,1)))*K
def solid(f):
    """real jelly on top, the same jelly through the drone's camera below"""
    im=part('solid',0); z=1.02+.0006*f; big=cv2.resize(im,None,fx=1.12*z,fy=1.12*z,interpolation=cv2.INTER_CUBIC); H,W=big.shape[:2]; cy=int(H*.50)-125
    top=big[cy-480:cy+480,W//2-540:W//2+540]; a,b=jelly.offsets(log('small'),60+f/50.,1920); a,b=a[480:1440]*jelly.PX,b[480:1440]*jelly.PX; X,Yy=np.meshgrid(np.arange(1080,dtype=np.float32)+W//2-540,np.arange(960,dtype=np.float32)+cy-480); bot=cv2.remap(big,X+a.astype(np.float32)[:,None],Yy+b.astype(np.float32)[:,None],cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT); o=np.concatenate([top,bot]).astype(np.float32)/255; o[954:966]=.97; return o
# ---------------------------------------------------------------- words
def words(v):
    ov=post.Overlay(); X=ov.text; P=plan(v)
    for i,(n,a,e,u,s) in enumerate(P):
        t0,t1=a/FPS,e/FPS; first=i==0; t0-=.5*first; big=dict(hook=True,y=430)
        if v=='A' and first: X(t0,t1+.12,"My drone's camera\nturned to *JELLY*",size=118,y=430)
        elif n=='solid': X(t0,t1,'This jelly\nis *SOLID*',size=124,y=290); X(t0+.55+.5*first,t1,"This video\n*ISN'T*",size=124,y=1110)
        elif v=='C' and first: X(t0,t1,'This weighs\nas much as *RICE*',size=116,y=430)
        elif v=='D' and first: X(t0,t1,'Would you still\n*FLY* this?',size=126,y=420)
        elif v=='E' and first: X(t0,t1,'I cut the tip off\nmy *PROPELLER*',size=116,y=430)
        elif n=='feed' and s['j']=='small' and v=='C': X(t0,t1+.1,'It wrecked\nmy *VIDEO*',size=112,y=430)
        elif n=='feed' and s['j']=='small' and v=='D': X(t0,t1,'But look at\nthe *VIDEO*',size=112,y=430)
        elif n=='feed' and s['j']=='small' and v=='E': X(t0,t1+.1,'Now my video\nis *JELLY*',size=112,y=430)
        elif n=='desk1': X(t0+(.15 if v=='D' else .75),t1-(.45 if v=='D' else 0),'It flies\nperfectly *FINE*' if v=='D' else 'But the drone\nis *STEADY*',size=104,y=390)
        elif n=='cut1': X(t0+(C.BITE-u/FPS)+.05,t1,'Blame this *CHIP*',size=108,y=400)
        elif n=='rice': X(t0+.05,t1,'The chip? As light\nas *RICE*' if v in 'DE' else 'As light as *RICE*',size=100,y=400)
        elif n=='spin1': X(t0+.1,t1,'It spins 9,000 times\na *MINUTE*',size=96,y=380)
        elif n=='cut2': X(t0+.05,t1,'So I cut\noff *MORE*',size=112,y=390)
        elif n=='spin2': X(T(DROP),t1,'Harder than the\ndrone *WEIGHS*',size=108,y=380)
        elif n=='desk2': X(t0+.05,t1,'And it *STILL*\nflies',size=116,y=390)
        elif n=='new': X(t0,t1,'New *PROPELLER*',size=104,y=400)
        elif n=='desk0': X(t0+.1,t1-.42,'Wobbly video?\nCheck your *TIPS*',size=104,y=390)
    return ov
def chipcard(im,txt,size,col,x,y,al=1.): post.put(im,post._card((txt,None,size,col)),x,y,1.,al)
def pull(n,t): k=C.spinup(t)[1]; return (111.9 if n=='spin1' else 363.1)*k*k
def extras(im,n,u,f,s,i0=1):
    """numbers and small signs. u: seconds into the drawn shot, f: frames since the cut"""
    a=1. if n=='rice' and i0==0 else min(1,(f+1)/4)
    if n=='feed' or n[:4]=='desk':
        if n=='feed': x,y=250,282
        else: return
        if (f//15)%2==0 or 1: L=im.copy(); cv2.circle(L,(x-128,y),13,(1.,.16,.12),-1,cv2.LINE_AA); im[:]=L
        chipcard(im,'DRONE CAM',42,WHT,x+20,y,.95)
    if n=='rice': post.put(im,post._card(('0.02 g',None,120,WHT)),495,1290,1.,a)
    if n in('spin1','spin2'):
        g=pull(n,u); hot=n=='spin2' and g>249; z=1.+(.22*math.exp(-(u-HOT)*9) if hot else 0); post.put(im,post._card((f'{g:.0f} g','of pull',190,RED_ if hot else Y)),495,1190,z,a); chipcard(im,'slow motion' if n=='spin1' else 'the drone weighs 249 g',46,WHT,495,1400,.92*a)
HOT=next(t/1000 for t in range(3000) if pull('spin2',t/1000)>249)
def picture(v,i,ov):
    n,a,e,u,s=next(q for q in plan(v) if q[1]<=i<q[2]); f=i-a; g=u+f
    if n=='feed': im=camera(s['j'],g).astype(np.float32)/255
    elif n=='solid': im=solid(f)
    elif n[:4]=='desk':
        z=0.
        if s.get('zout'): z=1-ease(f/FPS,-.05,.62)
        if s.get('zin'): z=ease((g-(u+e-a))/FPS,-.55,-.03)
        im=desk(n,g,z)
    else: im=part(n,g).astype(np.float32)/255
    im=np.ascontiguousarray(im); extras(im,n,g/FPS,f,s,a); ov.draw(im,i/FPS); return (np.clip(im,0,1)*255+.5).astype(np.uint8)
def _one(q): v,i=q; global _OV; _OV=globals().get('_OV') or {}; ov=_OV.setdefault(v,words(v)); return picture(v,i,ov)
def make(v):
    import multiprocessing as mp; out=os.path.join(OUT,f'chip_{v}_silent.mp4'); [part(n,0) for n in {q[0] for q in plan(v)}|{'feed'}]
    p=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','slow','-crf','16','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',out],stdin=subprocess.PIPE)
    with mp.get_context('fork').Pool(4) as P:
        for q in P.imap(_one,[(v,i) for i in range(N)],chunksize=6): p.stdin.write(q.tobytes())
    p.stdin.close(); assert p.wait()==0; print(out,post.count(out))
if __name__=='__main__':
    a=sys.argv[1:]
    if a[0]=='info':
        for v in EDL: print(v,' '.join(f'{n}@{x/FPS:.2f}+{u/FPS:.2f}' for n,x,e,u,s in plan(v)))
        print('drop',T(DROP),'crossing 249 g',at('A','spin2')+HOT-.158,'bpm',BEATS/DUR*60)
    elif a[0]=='look':
        ov=words(a[1]); L=[cv2.resize(picture(a[1],int(float(t)*FPS),ov),(450,800),interpolation=cv2.INTER_AREA) for t in a[2].split(',')]; cv2.imwrite(f'/tmp/look_{a[1]}.jpg',np.hstack(L)[...,::-1],[1,90])
    elif a[0]=='make': [make(v) for v in a[1:]]
