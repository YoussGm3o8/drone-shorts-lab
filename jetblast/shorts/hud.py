"""what is written on the picture, and the hot air behind the engines. put on after drawing"""
import os,json,math,numpy as np,cv2
from PIL import Image,ImageDraw,ImageFilter
from r21 import post
W,H=1080,1920; G,Y,R=(.16,.95,.30),(1.,.83,.05),(1.,.13,.08)
def col(p): a=np.interp(p,[3,45,60,92],[0,1,1,2]); m=lambda x,y,u:tuple(x[i]*(1-u)+y[i]*u for i in range(3)); c=m(R,Y,a) if a<1 else m(Y,G,a-1); return tuple(round(round(x*25)/25*255) for x in c)
_C={}
def word(txt,size,c,w='Black'):
    """white or coloured letters with a dark soft edge, as an RGBA card"""
    k=(txt,size,c,w)
    if k not in _C:
        if len(_C)>400: _C.clear()
        f=post.font(size,w); pad=40; st=max(5,size//15); d=ImageDraw.Draw(Image.new('L',(8,8))); b=d.textbbox((0,0),txt,font=f,stroke_width=st); n,h=b[2]-b[0]+2*pad,b[3]-b[1]+2*pad; o=(pad-b[0],pad-b[1]); sh=Image.new('L',(n,h)); ImageDraw.Draw(sh).text((o[0],o[1]+size*.05),txt,font=f,fill=255,stroke_width=st,stroke_fill=255); sh=np.asarray(sh.filter(ImageFilter.GaussianBlur(size*.07)),np.float32)/255*.55
        e=Image.new('L',(n,h)); ImageDraw.Draw(e).text(o,txt,font=f,fill=255,stroke_width=st,stroke_fill=255); e=np.asarray(e,np.float32)/255; i=Image.new('L',(n,h)); ImageDraw.Draw(i).text(o,txt,font=f,fill=255); i=np.asarray(i,np.float32)/255; a=np.maximum(sh,e); out=np.zeros((h,n,4),np.float32); out[...,:3]=(i[...,None]*np.array(c)/255+(1-i[...,None])*.03)*a[...,None]; out[...,3]=a; _C[k]=out
    return _C[k]
WH=(255,255,255)
class Hud(post.Overlay):
    def __init__(s,F,CAP,cams): super().__init__(); s.F=F; s.C=CAP; s.cams=cams
    def hot(s,im,i):
        """air shimmering behind the engines"""
        f=f'{s.cams}/{i:05d}.json'
        if not os.path.exists(f): return
        o=json.load(open(f)); m=np.zeros((H//4,W//4),np.float32)
        for h in o['hot']:
            if h and -300<h[0]<W+300 and -200<h[1]<H+200: x,y,z,r,a=h; r=max(6.,min(420.,r*z*1.35)); cv2.circle(q:=np.zeros_like(m),(int(x/4),int(y/4)),max(2,int(r/4)),float(a),-1); m=np.maximum(m,q)
        if m.max()<=0: return
        m=cv2.GaussianBlur(m,(0,0),7); t=o['t']
        if o['drone']: x,y,z=o['drone']; q=np.ones_like(m); cv2.circle(q,(int(x/4),int(y/4)),int(max(4,.30*z/4)),0.,-1); m*=cv2.GaussianBlur(q,(0,0),5)
        X,Yy=np.meshgrid(np.arange(W//4)*4.,np.arange(H//4)*4.); n=lambda a,b,c,d,p: np.sin(X/a+Yy/b+c*t+p)*np.sin(X/d-Yy/(a*.7)-c*.63*t+p*2)
        k=min(1.,max(.35,(o['hot'][0][2] if o['hot'][0] else 20)/14.)); dx=(n(9,23,19,31,0)+.7*n(5,-11,-27,17,1))*3.1*k*m; dy=(n(13,-9,23,21,2)+.7*n(7,6,-31,11,3))*3.4*k*m; r=lambda a:cv2.resize(a.astype(np.float32),(W,H),interpolation=cv2.INTER_CUBIC); mx,my=np.meshgrid(np.arange(W,dtype=np.float32),np.arange(H,dtype=np.float32)); im[:]=cv2.remap(im,mx+r(dx),my+r(dy),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    def top(s,im,p,d,u=9.,y=0,k=1.,pk=1.):
        post.put(im,word('SURVIVAL CHANCE',int(86*k),WH),540,300+y,1,1); post.put(im,word(f'{round(p)}%' if p is not None else '?%',int(216*k),col(p) if p is not None else col(50)),540,300+y+148*k,pk,1)
        if d is not None: post.put(im,word(f'{round(d)} m away',int(84*k),WH),540,300+y+296*k,1,1)
    def cap(s,im,c,t):
        for a,b,txt,size,y in c:
            if a<=t<b:
                L=txt.split('|'); u=t-a+1/60; z=1 if a==0 and t<.3 and s.first else 1+.14*math.exp(-u*16)*math.cos(u*30)-.28*max(0,1-u/.07)
                for j,l in enumerate(L): post.put(im,post._card((l,None,size,post.YEL)),540,y+(j-(len(L)-1)/2)*size*1.16,z,1)
    def draw(s,im,t):
        F=s.F; i=int(t*F.fps); x,j=F.at(i); u=(j+.5)/F.fps; s.shot(im,x.name,u,i)
    def shot(s,im,name,u,i):
        c=s.C[name]; s.first='t0' in c; s.hot(im,i)
        if c['p']: p=c['p'](u); q=c['p'](max(0,u-.05)); s.top(im,p,c['d'](u),pk=1+.10*min(1,abs(p-q)/3))
        s.cap(im,c['c'],u)
