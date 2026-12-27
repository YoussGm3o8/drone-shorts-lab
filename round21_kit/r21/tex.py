"""Makes every ground and surface texture from numbers (no downloads). python -m r21.tex [name ...] writes tex/<name>_{c,r,h}.png
c = colour (sRGB), r = roughness, h = height. All tile. Size in metres is in SIZE."""
import numpy as np, sys, os
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter as gf, map_coordinates
from PIL import Image
OUT=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'tex')
SIZE=dict(asphalt=3.0,concrete=4.0,dirt=3.0,macro=40.0,cardboard=1.0,plaster=2.0,steel=1.0,snow=4.0,sand=4.0,scratch=1.0,rock=4.0,wood=1.5,smoke=1.0,grime=1.0,brick=.25)
def noise(n,beta=2.0,lo=1,hi=None,seed=0,aniso=(1,1)):
    """tiling 1/f noise, mean 0, std 1"""
    r=np.random.default_rng(seed); f=np.fft.rfft2(r.standard_normal((n,n),dtype=np.float32)); ky=np.fft.fftfreq(n)[:,None]*n*aniso[0]; kx=np.fft.rfftfreq(n)[None]*n*aniso[1]
    k=np.hypot(kx,ky); a=np.where(k>=lo,1/np.maximum(k,1e-6)**(beta/2),0); 
    if hi: a=a*np.exp(-(k/hi)**2)
    x=np.fft.irfft2(f*a,s=(n,n)).astype(np.float32); return (x-x.mean())/x.std()
def cells(n,count,seed=0,k=2,jit=None):
    """distances to the nearest stones and which one is nearest, tiling"""
    r=np.random.default_rng(seed); p=r.random((count,2)); t=cKDTree(p,boxsize=1.0); g=(np.arange(n)+.5)/n; q=np.stack(np.meshgrid(g,g,indexing='ij'),-1).reshape(-1,2)
    if jit is not None: q=(q+jit.reshape(-1,2))%1.0
    d,i=t.query(q,k=k,workers=-1); return d.reshape(n,n,k).astype(np.float32),i.reshape(n,n,k)
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def mix(a,b,t): return a+(b-a)*t[...,None]
def col(*c): return np.array(c,np.float32)
def cracks(n,count,seed,w,warp=.02):
    j=np.stack([noise(n,2.6,seed=seed+1),noise(n,2.6,seed=seed+2)],-1)*warp; d,_=cells(n,count,seed,2,j); e=(d[...,1]-d[...,0])*n; g=noise(n,2.4,lo=1,hi=20,seed=seed+3); return ss(w,0,e)*ss(-.1,.7,g)
def save(name,c=None,r=None,h=None):
    os.makedirs(OUT,exist_ok=True)
    if c is not None: Image.fromarray((np.clip(c,0,1)**(1/2.2)*255+.5).astype(np.uint8)).save(f'{OUT}/{name}_c.png',compress_level=1)
    if r is not None: Image.fromarray((np.clip(r,0,1)*255+.5).astype(np.uint8)).save(f'{OUT}/{name}_r.png',compress_level=1)
    if h is not None:
        h=(h-h.min())/(h.max()-h.min()); Image.fromarray((h*65535).astype(np.uint16)).save(f'{OUT}/{name}_h.png',compress_level=1)
    print(name,flush=True)
def asphalt(n=4096):
    d,i=cells(n,110000,1); r=np.random.default_rng(1); m=110000
    size=(d[...,1]-d[...,0])*n; stone=ss(.2,2.6,size)                       # 1 on a stone, 0 in the tar between
    tone=r.normal(.0,1,m)[i[...,0]].astype(np.float32); up=r.random(m)[i[...,0]].astype(np.float32); warm=r.normal(0,1,m)[i[...,0]].astype(np.float32)
    big=noise(n,2.2,seed=3); fine=noise(n,.6,lo=200,seed=4); expo=ss(-.3,.9,up*1.6-.8+big*.35)*stone       # which stones have lost their tar film
    tar=col(.032,.031,.031); st=col(.17,.163,.153)*(1+.34*tone[...,None])+warm[...,None]*col(.018,.006,-.010); c=mix(np.broadcast_to(tar,(n,n,3)),np.clip(st,.03,.5),expo*.9); c=c*(1+.10*fine[...,None])*(1+.10*big[...,None])
    ck=cracks(n,14,20,5); c=mix(c,np.broadcast_to(col(.012,.011,.010),c.shape),ck*.9); dust=ss(.3,2.0,noise(n,1.6,seed=9))*(1-stone*.6); c=mix(c,np.broadcast_to(col(.21,.18,.14),c.shape),dust*.55)
    h=stone*(.35+.65*up)*.7+.05*fine+.25*big*.3-ck*1.6; save('asphalt',c,.93-.25*expo+.04*fine,gf(h,.7,mode='wrap'))
def concrete(n=4096):
    a=noise(n,2.0,seed=30); b=noise(n,1.2,lo=30,seed=31); f=noise(n,.3,lo=400,seed=32); d,i=cells(n,9000,33); R=(.0004+.0026*np.random.default_rng(3).random(9000)**6)[i[...,0]].astype(np.float32); pit=ss(1.1,.5,d[...,0]/R)
    d2,i2=cells(n,60000,34); sand=np.random.default_rng(5).normal(0,1,60000)[i2[...,0]].astype(np.float32)
    broom=noise(n,1.0,lo=60,seed=35,aniso=(1,14)); c=np.broadcast_to(col(.40,.385,.355),(n,n,3))*(1+.10*a+.05*b+.03*f+.035*sand+.03*broom)[...,None]
    st=ss(.6,2.2,noise(n,2.4,seed=36)); c=mix(c,c*col(.62,.57,.50),st*.7); ck=cracks(n,7,40,3.5,.03); c=mix(c,np.broadcast_to(col(.06,.052,.045),c.shape),np.maximum(ck,pit*.75)); 
    save('concrete',c,.78+.05*a-.12*st+.05*f,gf(.35*b+.22*broom+.15*f+.25*sand*.3-pit*3-ck*4,.6,mode='wrap'))
def dirt(n=4096):
    a=noise(n,2.1,seed=50); b=noise(n,1.5,lo=12,seed=51); f=noise(n,.5,lo=300,seed=52); d,i=cells(n,5200,53); r=np.random.default_rng(6); R=(.0015+.0075*r.random(5200)**4)[i[...,0]]; peb=ss(1,.55,d[...,0]/R); t=r.normal(0,1,5200)[i[...,0]].astype(np.float32); bump=np.sqrt(np.clip(1-(d[...,0]/R)**2,0,1))*R*250
    c=np.broadcast_to(col(.205,.142,.090),(n,n,3))*(1+.20*a+.14*b+.09*f)[...,None]; c=mix(c,np.clip(col(.27,.235,.195)*(1+.3*t[...,None]),.03,.7),peb); save('dirt',c,.95-.1*peb,gf(.6*b+.18*f+bump*1.6,.6,mode='wrap'))
def rock(n=2048):
    r1=1-np.abs(noise(n,2.3,seed=60)); r2=1-np.abs(noise(n,1.9,lo=8,seed=61)); f=noise(n,.8,lo=120,seed=62); st=noise(n,2,seed=63,aniso=(6,1)); c=np.broadcast_to(col(.30,.26,.215),(n,n,3))*(1+.13*st+.10*r2+.07*f)[...,None]; save('rock',c,.9+.03*f,r1*1.2+.6*r2+.14*f)
def sand(n=2048):
    b=noise(n,2,seed=70); f=noise(n,.2,lo=300,seed=71); g=(np.arange(n)/n)[:,None]; w=np.sin(2*np.pi*(26*g+.35*noise(n,3.0,hi=14,seed=72))); c=np.broadcast_to(col(.56,.40,.245),(n,n,3))*(1+.05*b+.07*f+.05*w)[...,None]; save('sand',c,.95+.02*f,w*.8+.12*f+.3*b)
def snow(n=2048):
    b=noise(n,2.6,seed=75); m=noise(n,1.8,lo=10,seed=76); f=noise(n,.3,lo=350,seed=77); c=np.broadcast_to(col(.86,.885,.92),(n,n,3))*(1+.012*f+.012*m)[...,None]; save('snow',c,.62+.1*f,1.2*b+.5*m+.08*f)
def cardboard(n=2048):
    f=noise(n,.7,lo=60,seed=80,aniso=(1,3)); a=noise(n,2,seed=81); g=(np.arange(n)/n)[None]; fl=np.sin(2*np.pi*140*g); sp=(noise(n,.1,lo=300,seed=82)>2.9); c=np.broadcast_to(col(.43,.275,.150),(n,n,3))*(1+.045*f+.05*a+.012*fl)[...,None]*(1-.35*sp[...,None]); save('cardboard',c,.8+.04*f,.3*fl+.16*f+.4*a)
def plaster(n=2048):
    a=noise(n,1.9,seed=85); f=noise(n,.6,lo=120,seed=86); st=ss(.4,2,noise(n,2.2,seed=87,aniso=(1,5))); ck=cracks(n,6,90,2.5,.04); c=mix(np.broadcast_to(col(.62,.60,.55),(n,n,3))*(1+.05*a+.03*f)[...,None],np.broadcast_to(col(.32,.29,.24),(n,n,3)),st*.45+ck*.5); save('plaster',c,.9+.02*f,.5*a+.12*f-ck*2)
def wood(n=2048):
    g=noise(n,1.5,lo=1,seed=100,aniso=(1,22)); f=noise(n,.7,lo=80,seed=101,aniso=(1,30)); c=np.broadcast_to(col(.40,.27,.155),(n,n,3))*(1+.17*g+.12*f)[...,None]; save('wood',c,.7+.06*f,.5*g+.3*f)
def scratch(n=2048):
    """r = scuffs and hairline scratches mask, c = grime mask (dirt in soft patches)"""
    from PIL import ImageDraw
    r=np.random.default_rng(110); im=Image.new('L',(n,n)); d=ImageDraw.Draw(im)
    for _ in range(1500):
        x,y=r.random(2)*n; a=r.normal(.5,.9); L=n*r.random()**3*.22+6; b=int(40+200*r.random()**2)
        for ox in (-n,0,n):
            for oy in (-n,0,n): d.line([x+ox,y+oy,x+ox+L*np.cos(a),y+oy+L*np.sin(a)+r.normal(0,4)],fill=b,width=1 if r.random()<.88 else 3)
    s=np.asarray(im,np.float32)/255*ss(-.6,1.1,noise(n,2.0,seed=111)); sc=ss(1.3,2.6,noise(n,1.1,lo=8,seed=112)+.8*noise(n,2.2,seed=113)); g=ss(-.4,2.2,noise(n,1.7,seed=114)+.35*noise(n,.7,lo=60,seed=115)); save('scratch',np.stack([g]*3,-1)**2.2,np.maximum(s,sc*.8),None)
def macro(n=2048):
    """slow variation over 40 m. c.r stains, c.g wear, c.b tyre polish streaks"""
    a=ss(-.2,1.7,noise(n,1.9,seed=120)); b=ss(-1.2,1.6,noise(n,1.6,lo=3,seed=121)); s=ss(.2,2.0,noise(n,1.5,lo=2,seed=122,aniso=(.6,12))); save('macro',np.stack([a,b,s],-1)**2.2)
def smoke(n=1024):
    """8 soft puffs in a 4x2 sheet, alpha in r"""
    S=[]
    for k in range(8):
        m=n//2; y,x=np.mgrid[-1:1:m*1j,-1:1:m*1j]; w=noise(m,2.6,seed=130+k)*.20; w2=noise(m,2.7,lo=2,seed=140+k); R=np.hypot(x,y)+w; S.append(np.clip(ss(.88,.12,R)*(.66+.24*w2),0,1)*ss(1,.82,np.hypot(x,y)))
    save('smoke',None,np.vstack([np.hstack(S[:4]),np.hstack(S[4:])]))
def brick(n=1024):
    a=noise(n,1.7,seed=150); f=noise(n,.6,lo=60,seed=151); d,i=cells(n,900,152); R=(.001+.014*np.random.default_rng(8).random(900)**5)[i[...,0]].astype(np.float32); pit=ss(1.1,.5,d[...,0]/R); c=np.broadcast_to(col(.36,.120,.070),(n,n,3))*(1+.16*a+.10*f)[...,None]; ef=ss(.6,2.2,noise(n,1.8,seed=153)); c=mix(c,np.broadcast_to(col(.50,.40,.33),c.shape),ef*.45); c=c*(1-.5*pit[...,None]); save('brick',c,.9+.03*f,.5*a+.3*f-2*pit)
ALL=[asphalt,concrete,dirt,rock,sand,snow,cardboard,plaster,wood,scratch,macro,smoke,brick]
if __name__=='__main__':
    want=sys.argv[1:]
    for f in ALL:
        if not want or f.__name__ in want: f()
