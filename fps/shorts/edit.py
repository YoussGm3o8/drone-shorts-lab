"""fps_A.mp4 to _E.mp4 from the drawn shots: an opening + the eight shots all five share, number, words, hits, song.  python edit.py [ABCDE]   python edit.py look A 1.2,3.4   python edit.py cover"""
import os,sys,math,cv2,numpy as np,subprocess as sp,multiprocessing as mp
from r21 import post
import fps as G; from fps_song import CR
cv2.setNumThreads(1); F=G.F; O=F.out; H=os.path.dirname(os.path.abspath(__file__)); KIT=os.path.join(os.environ.get('SOUND_KIT','/mnt/project-files/shorts/sound_kit'),'kit.py'); BT=.4; FPS=30
BODY=[('r5',48),('r10',60),('r12',60),('r13',60),('b13',60),('b30',84),('vs',72),('why',60)]; OP=72; N=OP+sum(n for _,n in BODY); assert N==576
WHT=(255,255,255,255); YEL=(255,214,40,255); RED=(255,84,62,255); GRN=(96,232,120,255); T0={}; q=OP
for k,n in BODY: T0[k]=q/FPS; q+=n
#  the number: (from, to, number, colour changes). it always stands in the same place
def numbers(v):
    a=T0; L=[(a['r5'],a['r10'],5,[(CR['n5'],RED)]),(a['r10'],a['r12'],10,[(CR['n10'],RED)]),(a['r12'],a['r13'],12,[]),(a['r13'],a['b13'],13,[(.45,GRN)]),(a['b13'],a['b30'],13,[(0,GRN),(.92,RED)]),(a['b30'],a['vs'],30,[(1.25,GRN)])]
    L+={'A':[(0,a['r5'],2,[(CR['oA'],RED)])],'B':[(0,a['r5'],30,[])],'E':[(0,a['r5'],2,[(CR['n2b'],RED)])]}.get(v,[]); return L
ROLL=(400,240,150,90,50,30,13,8,5,2)
def words(v):
    o=post.Overlay(); w=lambda s,t0,t1,txt,y=545,size=98,**k: o.text((T0[s] if s else 0)+t0,(T0[s] if s else 0)+t1,txt,y=y,size=size,**k); E=2.38
    if v=='A': w(0,-.3,E,'How many FPS\nto *FLY* a drone?',size=112,y=575)
    if v=='B': w(0,-.3,E,'Enough to *SAVE IT?*',size=112,y=556)
    if v=='C': w(0,-.3,E,'How many FPS to *FLY?*',size=84,y=925)
    if v=='D': w(0,-.3,E,'It was running\nat *5 FPS*',size=116,y=385)
    if v=='E': w(0,-.3,E,'What a drone sees\nat *2 FPS*',size=104,y=575)
    w('r5',.03,1.58,'FPS = how often\nit *CHECKS ITSELF*',size=94,y=556); w('r10',.06,1.30,'*10* checks a second',size=90); w('r10',CR['n10']-.25,1.98,'Still *CRASHES*')
    w('r12',.10,1.98,'*DRUNK,* but flying'); w('r13',.35,1.08,'*13* just works?'); w('r13',1.12,1.98,'Now add a *BALL*'); w('b13',.95,1.98,'Too slow to *SAVE IT*')
    w('b30',.05,.74,'Try *30*',size=120); w('b30',1.20,2.78,'*SAVED IT*',size=150,key=GRN,y=560); w('vs',.10,2.38,'It normally runs *400*',size=90); w('why',.05,1.20,'Every check is\na *CORRECTION*',size=98,y=556); return o
_R={}
def parts(name):
    """the drawn shot as pictures, kept open while it is read in order"""
    f=F.part(name); n=post.count(f); r=sp.Popen(['ffmpeg','-v','error','-i',f,'-vf','scale=in_color_matrix=bt709:in_range=tv:out_range=pc,format=rgb24','-f','rawvideo','-'],stdout=sp.PIPE); a=np.frombuffer(r.stdout.read(),np.uint8); return a.reshape(n,1920,1080,3)
def get(name):
    d=f'{O}/raw_{name}.npy' 
    if not os.path.exists(d) or os.path.getmtime(d)<os.path.getmtime(F.part(name)): np.save(d[:-4]+f'.{os.getpid()}.npy',parts(name)); os.replace(d[:-4]+f'.{os.getpid()}.npy',d)
    return np.load(d,mmap_mode='r')
def pane(name,j): x0,y0,w=130,300,700; h=int(w*1920/1080); return cv2.resize(np.array(get(name)[j][y0:y0+h,x0:x0+w]),(540,960),interpolation=cv2.INTER_AREA)
def raw(v,i):
    """picture, shot, seconds into the shot"""
    if i<OP:
        if v=='C':
            im=np.vstack([np.hstack([pane('oA',i),pane('r10',min(i,59))]),np.hstack([pane('h50',i),pane('why',i)])]); im[:,535:545]=12; im[955:965]=12; return im,'oC',(i+.5)/FPS
        return np.array(get('o'+v)[i]),'o'+v,(i+.5)/FPS
    k=i-OP
    for n,c in BODY:
        if k<c: return np.array(get(n)[k]),n,(k+.5)/FPS
        k-=c
#  a knock on the camera when something hits: (shot, when, how hard)
KN=[('oA',CR['oA'],.7),('oD',.5+CR['n5b'],.6),('r5',CR['n5'],1.),('r10',CR['n10'],1.),('b13',.79,.6),('b13',CR['b13']-2.2,1.),('b30',.80,1.1),('vs',.37,.6)]
def knock(im,s,t):
    z=1.;dx=dy=0.
    if s=='b30': e=min(1,max(0,(t-.75)/.25)); e*=1-min(1,max(0,(t-1.7)/.35)); z+=.10*e*e*(3-2*e)
    for n,a,g in KN:
        if n==s and t>=a: u=t-a; z+=.035*g*math.exp(-u*9); dx+=13*g*math.exp(-u*9)*math.sin(u*62); dy+=17*g*math.exp(-u*9)*math.cos(u*55)
    z+=(abs(dx)+abs(dy))/700
    if z<1.0005: return im
    cx,cy=(470,930); M=np.array([[z,0,cx-z*cx+dx],[0,z,cy-z*cy+dy]],np.float32); return cv2.warpAffine(im,M,(1080,1920),flags=cv2.INTER_LANCZOS4,borderMode=cv2.BORDER_REPLICATE)
def eye(im,x,y,k,c,al=1.):
    """an eye that opens at every look. k 1 is wide open"""
    W_,H_=64,8+30*k; P=[(x+W_*math.cos(a)*1.,y-H_*math.sin(a)*(1-.25*abs(math.cos(a)))) for a in np.linspace(0,2*math.pi,48)]; P=(np.array(P)*16).astype(np.int32).reshape(-1,1,2); M=im.copy(); col=tuple(q/255 for q in c[:3]); cv2.polylines(M,[P],True,(.03,.03,.035),30,cv2.LINE_AA,4); cv2.fillPoly(M,[P],col,cv2.LINE_AA,4)
    if k>.12: m=np.zeros(im.shape[:2],np.float32); cv2.fillPoly(m,[P],1.,cv2.LINE_AA,4); D_=np.zeros_like(m); cv2.circle(D_,(int(x*16),int(y*16)),int(23*16),1.,-1,cv2.LINE_AA,4); D_*=m; M=M*(1-D_[...,None])+np.array([.05,.05,.07])*D_[...,None]
    im[:]=im*(1-al)+M*al
EY={}
def num(im,t,n,c,born,hz,sz=172,y=345):
    K=post._card((f'*{n} FPS*',None,sz,c)); w=K.shape[1]-120; u=t-born; z=1+.16*math.exp(-u*11); x=495+84; post.put(im,K,x,y,z,1.); u+=(.5 if born==0 and n==2 and EY.get('v')=='A' else 0); ph=(u%(1/hz)) if hz<=15 else 0; k=max(.0,1-ph*hz*1.25) if hz<=15 else 1.; eye(im,x-w*z/2-96,y+6,k,c)
def frame(v,i):
    EY['v']=v; im,s,t=raw(v,i); T=(i+.5)/FPS; im=knock(im.astype(np.float32)/255,s,t); NM=NUM_[v]
    if s=='oE':
        u=t%.5
        if t>.3 and u<.034: im=im*.30                       # the drone blinks
    if s=='oB' or (s=='b30' and .8<=t<1.6): post.put(im,post._card(('slow motion',None,46,WHT)),495,1390,1.,.9)
    if s=='oC':
        for n,x,y,c0,c in ((2,270,330,CR['oA'],RED),(10,810,330,CR['n10'],RED),(50,270,1075,9,RED),(400,760,1075,9,RED)): post.put(im,post._card((f'*{n}*',None,120,c if t>=c0 else WHT)),x,y)
    for a,b,n,C in NM:
        if a<=T<b:
            c=WHT
            for d,e in C: c=e if T-a>=d else c
            num(im,T,n,c,a if not(s=='b13') else a-9,n)
    if s=='vs': [post.put(im,post._card((f'*{q}*',None,112,c)),x,345,1+.16*math.exp(-t*11)) for q,x,c in (('30 FPS',255,GRN),('400 FPS',745,WHT))]
    if s=='why':
        k=int((t-(2.0-.78))/.085)+1 if t>=2.0-.78 else 0; n=max(ROLL[min(k,9)],{'B':30,'D':5}.get(v,2));       # stops on the number the next loop opens with
        num(im,T,n,WHT,T0['why'] if k==0 else T-.06,400)
    if s=='b30' and .8<=t<1.0: im=im+(1-im)*.55*math.exp(-(t-.8)*22)
    WD_[v].draw(im,T); return (np.clip(im,0,1)*255+.5).astype(np.uint8)
NUM_={v:numbers(v) for v in 'ABCDE'}; WD_={v:words(v) for v in 'ABCDE'}
def _f(a): return frame(*a)
def one(v,P):
    d=os.path.join(O,'v'+v); os.makedirs(d,exist_ok=True); m=os.path.join(d,'silent.mp4'); p=sp.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','slow','-crf','16','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',m],stdin=sp.PIPE)
    for q in P.imap(_f,[(v,i) for i in range(N)],chunksize=4): p.stdin.write(q.tobytes())
    p.stdin.close(); assert p.wait()==0 and post.count(m)==N; sp.run([sys.executable,KIT,'make',os.path.join(H,'fps_song.py'),d],check=True,env=dict(os.environ,OPENING=v),stdout=open(os.path.join(d,'sound.txt'),'w'),stderr=sp.STDOUT)
    out=os.path.join(O,f'fps_{v}.mp4'); post.join(m,os.path.join(d,'fps_song.wav'),out); print(v,post.count(out),'frames',round(os.path.getsize(out)/1e6),'MB',flush=True)
if __name__=='__main__':
    a=sys.argv[1:]; 
    if a and a[0]=='look':
        os.makedirs('/tmp/l',exist_ok=True); [cv2.imwrite(f'/tmp/l/{a[1]}{float(q):05.2f}.jpg',frame(a[1],int(float(q)*30+1e-6))[...,::-1],[1,92]) for q in a[2].split(',')]; sys.exit()
    if a and a[0]=='cover':
        for v,t in dict(A=.57,B=1.3,C=1.15,D=1.25,E=.07).items(): cv2.imwrite(os.path.join(O,f'fps_{v}_cover.jpg'),frame(v,int(t*30))[...,::-1],[1,94])
        sys.exit()
    W=a[0] if a else 'ABCDE'
    for s in {'o'+v for v in W if v!='C'}|({'oA','h50'} if 'C' in W else set())|{b for b,_ in BODY}: get(s)
    with mp.get_context('fork').Pool(4) as P:
        for v in W: one(v,P)
