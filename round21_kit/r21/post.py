"""Frames to finished picture: calm the render grain, sharpen up to 1080x1920, grade, bloom, captions, number, mp4.
Used through Film:  F.text(t0,t1,'Which *wall* stops it?',hook=True)   F.number(t0,t1,lambda t:f'{v(t):.0f}','km/h')   python short.py finish"""
import cv2, numpy as np, os, sys, subprocess, math, multiprocessing as mp
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from . import steady
cv2.setNumThreads(1)
W,H=1080,1920; CX=495; TOP,BOT=270,1430; FD='/usr/share/fonts/opentype/inter/'; YEL=(255,214,40); RED=(255,72,54); WHITE=(255,255,255)
def font(sz,w='Black',disp=True):
    for f in (f'{FD}InterDisplay-{w}.otf',f'{FD}Inter-{w}.otf','/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'):
        if os.path.exists(f): return ImageFont.truetype(f,sz)
    raise SystemExit('No Inter font: apt install fonts-inter')
def _line(d,x,y,runs,f,**k):
    for s,c in runs: d.text((x,y),s,font=f,fill=c,**k); x+=d.textlength(s,font=f)
def parse(s,key):
    o=[]; 
    for i,p in enumerate(s.split('*')):
        if p: o.append((p,key if i%2 else WHITE))
    return o
def card(txt,size=92,key=YEL,maxw=850,unit=None,usize=54):
    """a caption as an RGBA picture with premultiplied alpha. *word* takes the key colour, a new line is \\n"""
    d0=ImageDraw.Draw(Image.new('L',(8,8))); L=txt.split('\n')
    while True:
        f=font(size); w=max(d0.textlength(l.replace('*',''),font=f) for l in L)
        if w<=maxw or size<60: break
        size-=4
    lh=int(size*1.08); pad=60; uh=int(usize*1.15) if unit else 0; wu=d0.textlength(unit,font=font(usize,'ExtraBold')) if unit else 0; w=int(max(w,wu))+2*pad; h=lh*len(L)+uh+2*pad
    im=Image.new('RGBA',(w,h),(0,0,0,0)); m=Image.new('L',(w,h),0); dm=ImageDraw.Draw(m); dt=ImageDraw.Draw(im); sw=max(4,size//17)
    for i,l in enumerate(L):
        lw=d0.textlength(l.replace('*',''),font=f); _line(dm,(w-lw)/2,pad+i*lh,[(a,255) for a,_ in parse(l,key)],f,stroke_width=sw,stroke_fill=255); _line(dt,(w-lw)/2,pad+i*lh,parse(l,key),f)
    if unit: fu=font(usize,'ExtraBold'); x=(w-wu)/2; y=pad+len(L)*lh-int(size*.02); dm.text((x,y),unit,font=fu,fill=255,stroke_width=max(4,usize//13),stroke_fill=255); dt.text((x,y),unit,font=fu,fill=WHITE)
    sh=np.asarray(m.filter(ImageFilter.GaussianBlur(16)),np.float32)/255; sh=np.roll(sh,7,0); e=np.asarray(m,np.float32)/255; T=np.asarray(im,np.float32)/255; a=np.maximum(np.clip(sh*.85,0,.6),e*.88); ta=T[...,3:]; al=a[...,None]*(1-ta)+ta; dark=np.array([.045,.045,.05],np.float32); rgb=dark*a[...,None]*(1-ta)+T[...,:3]*ta; return np.concatenate([rgb,al],2)
def put(im,c,cx,cy,s=1.,al=1.,rot=0.):
    """im float RGB 0..1, card c centred at cx,cy"""
    h,w=c.shape[:2]; M=cv2.getRotationMatrix2D((w/2,h/2),rot,s); nw,nh=int(w*s)+2,int(h*s)+2; fx,fy=cx-nw/2,cy-nh/2; x0,y0=math.floor(fx),math.floor(fy); M[0,2]+=nw/2-w/2+fx-x0; M[1,2]+=nh/2-h/2+fy-y0; c=cv2.warpAffine(c,M,(nw+1,nh+1),flags=cv2.INTER_LINEAR if s>=.7 else cv2.INTER_AREA); a0,b0=max(0,x0),max(0,y0); a1,b1=min(W,x0+nw+1),min(H,y0+nh+1)
    if a1<=a0 or b1<=b0: return
    q=c[b0-y0:b1-y0,a0-x0:a1-x0]*al; im[b0:b1,a0:a1]=im[b0:b1,a0:a1]*(1-q[...,3:])+q[...,:3]
class Overlay:
    def __init__(s): s.T=[]; s.N=[]
    def text(s,t0,t1,txt,y=None,hook=False,size=None,key=YEL,x=CX,pop=True): s.T.append(dict(t0=t0,t1=t1,txt=txt,y=y or (560 if hook else 430),size=size or (122 if hook else 96),key=key,x=x,pop=pop))
    def number(s,t0,t1,fn,unit='',y=1210,x=CX,size=176,key=WHITE,bump=()): s.N.append(dict(t0=t0,t1=t1,fn=fn,unit=unit,y=y,x=x,size=size,key=key,bump=bump))
    def draw(s,im,t):
        for o in s.N:
            if o['t0']<=t<o['t1']:
                k=(o['fn'](t),o['unit'],o['size'],o['key']); c=_card(k); u=(t-o['t0']); z=1.; 
                for b in o['bump']:
                    if 0<=t-b<.35: z+=.22*math.exp(-(t-b)*11)
                put(im,c,o['x'],o['y'],z*(.8+.2*min(1,u/.1)),min(1,u/.07)*min(1,(o['t1']-t)/.07))
        for o in s.T:
            if o['t0']<=t<o['t1']:
                k=(o['txt'],None,o['size'],o['key']); c=_card(k); u=t-o['t0']; z=1.
                if o['pop']: z=1+.16*math.exp(-u*16)*math.cos(u*30)-(.30*max(0,1-u/.07))
                z*=1+.012*u; put(im,c,o['x'],o['y'],z,min(1,u/.05+.35)*min(1,(o['t1']-t)/.06))
_C={}
def _card(k):
    if k not in _C:
        if len(_C)>200: _C.clear()
        _C[k]=card(k[0],k[2],k[3],unit=k[1])
    return _C[k]
def load(p,depth=False):
    """scene light, and the distance of every pixel if asked"""
    import OpenEXR; f=OpenEXR.File(p); c=z=None
    for q in f.parts:
        for k,v in q.channels.items():
            if k.endswith('Combined'): c=v.pixels[...,:3].astype(np.float32)
            elif 'Depth' in k: z=v.pixels.astype(np.float32)
    return (np.maximum(c,0),z) if depth else np.maximum(c,0)
_L={}
def tone(x,lutf):
    """scene light to picture through Blender's AgX"""
    if lutf not in _L: q=cv2.imread(lutf,-1)[::-1,:,::-1].astype(np.float32)/65535; n=q.shape[0]; _L[lutf]=(q.reshape(-1,3),n)
    L,n=_L[lutf]; u=np.clip((np.log2(np.maximum(x,1e-7)/.18)+10)/17*(n-1),0,n-1.001); i=u.astype(np.int32); f=u-i; r,g,b=f[...,0:1],f[...,1:2],f[...,2:3]; R,G,B=i[...,0],i[...,1],i[...,2]; o=0
    for a in (0,1):
        for c in (0,1):
            k=(R+a)*0+0; w=(r if a else 1-r)*(g if c else 1-g); j=IDX(R+a,G+c,B,n); o=o+w*((1-b)*L[j]+b*L[IDX(R+a,G+c,B+1,n)])
    return o
IDX=lambda r,g,b,n:(r*n+g)*n+b
pk=lambda x:x/(x+.35)
unpk=lambda p:.35*p/np.maximum(1-p,1e-4)
_S=None
def sheet():
    """puffs: soft alpha plus the slope of each puff, so that light can come from the side"""
    global _S
    if _S is None:
        t=cv2.imread(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'tex','smoke_r.png'),0).astype(np.float32)/255; h,w=t.shape; h//=2; w//=4; _S=[]
        for k in range(8):
            a=t[k//4*h:(k//4+1)*h,k%4*w:(k%4+1)*w]; b=cv2.GaussianBlur(a,(0,0),w/40)*.6+cv2.GaussianBlur(a,(0,0),w/14)*.4; gx=-cv2.Sobel(b,cv2.CV_32F,1,0,ksize=5)/16*w/18; gy=cv2.Sobel(b,cv2.CV_32F,0,1,ksize=5)/16*w/18; _S.append(np.dstack([a,np.clip(gx,-1,1),np.clip(gy,-1,1)]))
    return _S
def puffs(im,z,S,k=1.):
    """paint the soft puffs written down by fx.Dust into the light of the picture, far ones first"""
    q=1/np.maximum(z,.02); q=cv2.morphologyEx(q.astype(np.float32),cv2.MORPH_OPEN,np.ones((3,3),np.uint8)); z=1/np.maximum(cv2.GaussianBlur(q,(0,0),.8),1e-9)      # blurred props leave a speckled depth
    S=S[np.argsort(-S[:,3])]; T=sheet(); h,w=z.shape; n=T[0].shape[0]
    for x,y,R,d,r,th,c,al,*q in S:
        R*=1.; C=np.array(q[:3],np.float32); A=np.array(q[3:6],np.float32); sd=q[6:9]; x0,x1,y0,y1=int(max(0,x-R*1.02)),int(min(w,x+R*1.02+1)),int(max(0,y-R*1.02)),int(min(h,y+R*1.02+1))
        if x1-x0<2 or y1-y0<2: continue
        s=n/2/R; cs,sn=math.cos(th)*s,math.sin(th)*s; M=np.array([[cs,sn,n/2-cs*(x-x0)-sn*(y-y0)],[-sn,cs,n/2+sn*(x-x0)-cs*(y-y0)]],np.float32); P=cv2.warpAffine(T[int(c)],M,(x1-x0,y1-y0),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP); a=P[...,0]
        a=(1-np.exp(-1.7*al*a))*np.clip((z[y0:y1,x0:x1]-d)/(r*.55)+.55,0,1); gx,gy=P[...,1]*math.cos(th)-P[...,2]*-math.sin(th),P[...,2]*math.cos(th)-P[...,1]*math.sin(th); l=np.clip(.50+.75*(gx*sd[0]+gy*sd[1])+.22*(P[...,0]-.5)+.12*sd[2],.06,1.5)[...,None]*1.25; a=a[...,None]; o=im[y0:y1,x0:x1]; o*=1-a; o+=(A+(C-A)*l)*a
    return im
_dis=None
def flow(a,b):
    global _dis
    if _dis is None: _dis=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST)
    return _dis.calc(a,b,None)
def calm(f,i,lo,hi,rad=2,tol=.05):
    """blend each frame with its neighbours along the motion, only where they agree. lo..hi = first and last frame of this shot. gives (light, depth)"""
    c,z=load(f(i),True); c=pk(c); g=cv2.cvtColor((c*255).astype(np.uint8),cv2.COLOR_RGB2GRAY); h,w=g.shape; X,Y=np.meshgrid(np.arange(w,dtype=np.float32),np.arange(h,dtype=np.float32)); md=cv2.medianBlur(c,3); sp=((c-md).max(2)>.05)&(c.max(2)<.95); c=np.where(cv2.dilate(sp.astype(np.uint8),np.ones((2,2)))[...,None]&True,md,c) if sp.mean()<.02 else c; S=c.copy(); Wt=np.ones((h,w,1),np.float32); cb=cv2.GaussianBlur(c,(0,0),1.6)
    for d in range(-rad,rad+1):
        j=i+d
        if d==0 or j<lo or j>hi or not os.path.exists(f(j)): continue
        n=pk(load(f(j))); gn=cv2.cvtColor((n*255).astype(np.uint8),cv2.COLOR_RGB2GRAY); q=cv2.resize(flow(cv2.resize(g,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA),cv2.resize(gn,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA)),(w,h))*2; wn=cv2.remap(n,X+q[...,0],Y+q[...,1],cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT); e=np.abs(cv2.GaussianBlur(wn,(0,0),1.6)-cb).max(2,keepdims=True); k=np.exp(-(e/(tol*(.35+cb.mean(2,keepdims=True))))**2)*(.9 if abs(d)==1 else .6); S+=wn*k; Wt+=k
    return unpk(np.clip(S/Wt,0,.9995)),z
def glow(im,amt=.05):
    """light that spills in the lens, done on real light so that only what is truly bright glows"""
    h,w=im.shape[:2]; s=cv2.resize(im,(w//4,h//4),interpolation=cv2.INTER_AREA); s=np.minimum(s,40); b=sum(k*cv2.GaussianBlur(s,(0,0),q*w/720) for k,q in ((.5,2.5),(.3,9),(.2,34))); return im*(1-amt)+cv2.resize(b,(w,h),interpolation=cv2.INTER_LINEAR)*amt
def develop(F,i,im,z,S,size=None):
    if len(S): im=puffs(im.astype(np.float32),z,S)
    g={**F.gr,**(F.at(i)[0].grade or {})}; im=glow(im*2**F.expo(i),g.pop('glow',.05)); im=tone(im,F.lutf); im=up(im) if F.steady else up_old(im); g.setdefault('grain',0. if F.steady else .011); return grade(im,i,**g)
def still(F,i,p,out,size=None):
    im,z=load(p,True); im=develop(F,i,im,z,np.load(p[:-4]+'.npy')); F.ov.draw(im,(i+.5)/F.fps); im=(np.clip(im,0,1)*255).astype(np.uint8)[...,::-1]; cv2.imwrite(out,im if size is None else cv2.resize(im,size,interpolation=cv2.INTER_AREA),[1,93])
GR=None
def grade(im,seed=0,contrast=.30,black=.03,white=.97,sat=1.10,warm=.0,teal=.012,vig=.26,grain=.011,fade=0.):
    """im: float RGB 0..1 at full size"""
    im=np.clip((im-black)/(white-black),0,1); im=im*(1-contrast)+(im*im*(3-2*im))*contrast*1.0; l=(im@np.array([.2126,.7152,.0722],np.float32))[...,None]; im=l+(im-l)*sat; sh=(1-l)**3; hi=l**2; im=im+sh*np.array([-teal,.0,teal],np.float32)+hi*np.array([warm,.0,-warm],np.float32)
    if vig:
        global GR
        if GR is None: y,x=np.mgrid[0:H,0:W].astype(np.float32); r=((x/W-.5)/.62)**2+((y/H-.5)/.60)**2; GR=np.clip(r-.25,0,1)[...,None]
        im=im*(1-vig*GR)
    if grain: r=np.random.default_rng(seed); n=r.standard_normal((H//2,W//2),np.float32); n=cv2.resize(n,(W,H),interpolation=cv2.INTER_CUBIC); im=im+(n*grain)[...,None]*(1-np.abs(2*np.clip(l,0,1)-1)*.6)
    return np.clip(im*(1-fade),0,1)
def up(im,sharp=.2):
    if im.shape[:2]!=(H,W): im=cv2.resize(im,(W,H),interpolation=cv2.INTER_LANCZOS4)
    d=im-cv2.GaussianBlur(im,(0,0),1.); return np.clip(im+np.clip(d*sharp,-.04,.04),0,1)
def up_old(im,sharp=.55):
    im=cv2.resize(im,(W,H),interpolation=cv2.INTER_LANCZOS4); b=cv2.GaussianBlur(im,(0,0),1.5); d=im-b; return np.clip(im+np.clip(d*sharp,-.07,.07),0,1)
def _one(i):
    F=_F; x,j=F.at(i); lo=i-j; hi=lo+x.n-1; f=lambda k:F.path(k); im,z=steady.mix(F,i,lo,hi) if F.steady else calm(f,i,lo,hi) if F.calm else load(f(i),True); t=(i+.5)/F.fps; im=develop(F,i,im,z,np.load(f(i)[:-4]+'.npy'))
    fl=0
    for (a,s) in F.flashes:
        if 0<=t-a<.2: fl=max(fl,s*math.exp(-(t-a)*22))
    if fl: im=im+(1-im)*fl
    F.ov.draw(im,t); return (np.clip(im,0,1)*255+.5).astype(np.uint8)
def frame(F,i): global _F; _F=F; return _one(i)
def count(f): return int(subprocess.run(['ffprobe','-v','error','-count_packets','-select_streams','v','-show_entries','stream=nb_read_packets','-of','csv=p=0',f],capture_output=True,text=True).stdout.strip().strip(',') or 0)
def concat(F,P,out,crf=16):
    """P: (file, how many frames it has to have) in order. One encode"""
    for p,n in P:
        if count(p)!=n: raise SystemExit(f'{p} has {count(p)} frames, not {n}')
    l=out+'.txt'; open(l,'w').write(''.join(f"file '{os.path.abspath(p)}'\n" for p,n in P)); subprocess.run(['ffmpeg','-y','-v','error','-f','concat','-safe','0','-i',l,'-an','-r',str(F.fps),'-c:v','libx264','-preset','slow','-crf',str(crf),'-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',out],check=True); os.remove(l)
    if count(out)!=F.n: raise SystemExit(f'{out} has {count(out)} frames, not {F.n}')
def video(F,out,workers=4,crf=16,a=0,b=None):
    global _F; _F=F; b=F.n-1 if b is None else b; miss=[i for i in range(a,b+1) if not os.path.exists(F.path(i))]
    if miss: raise SystemExit(f'{len(miss)} frames missing, first {miss[0]}')
    p=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(F.fps),'-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','fast','-crf',str(crf),'-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',out],stdin=subprocess.PIPE)
    with mp.get_context('fork').Pool(workers) as P:
        for q in P.imap(_one,range(a,b+1),chunksize=max(2,min(12,(b-a+1)//(3*workers)))): p.stdin.write(q.tobytes())
    p.stdin.close()
    if p.wait(): raise SystemExit('ffmpeg failed')
def join(v,a,out):
    subprocess.run(['ffmpeg','-y','-v','error','-i',v,'-i',a,'-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','256k','-aac_ms','0','-aac_is','0','-aac_pns','0','-aac_tns','0','-ar','48000','-shortest','-movflags','+faststart',out],check=True)
