"""python arrows.py [t]  opening A gets two arrows that grow with the push, drawn over the finished shot. With t: only a look at that moment"""
import sys,os,subprocess as sp,numpy as np
A=sys.argv[1:]; sys.argv=sys.argv[:1]
import grab as G; from r21 import post
F=G.F
def put(im,t):
    V=G.V; u=G.ease(t,0,1.9); e,a,f=V(G.CA[0]),V(G.CA[1]),G.CA[2]; G.VIEW[0]=(e.lerp(a,.10*u),a,f,t,.22); x,y=G.seen((0,0,G.HZ)); m=(G.push(G.HOOK+t)-1)/.8; g=.30+.70*G.cl(m); wob=(6+8*m)*np.sin(t*21); c=G.heat(m); al=1-G.ease(t,1.75,1.87)
    r=330+wob; L=22+48*g; w=int(30+34*g); G.bow(im,x,y,r,-104,-104+L,c,w,al); G.bow(im,x,y,r,76,76+L,c,w,al)
from PIL import Image
f=F.part('oA'); raw=f[:-4]+'_plain.mkv'; src=raw if os.path.exists(raw) else f
rd=sp.run(['ffmpeg','-v','error','-i',src,'-vf','scale=in_color_matrix=bt709:out_range=pc','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=sp.PIPE,check=True).stdout; I=np.frombuffer(rd,np.uint8).reshape(-1,1920,1080,3)
def one(i): im=I[i].astype(np.float32)/255; put(im,i/30); return (im.clip(0,1)*255+.5).astype(np.uint8)
if A: Image.fromarray(np.hstack([one(int(float(x)*30)) for x in A])).resize((540*len(A),960)).save('out/arrows.jpg',quality=88)
else:
    if src==f: os.replace(f,raw)
    p=sp.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','fast','-crf','10','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',f],stdin=sp.PIPE)
    for i in range(len(I)): p.stdin.write(one(i).tobytes())
    p.stdin.close(); assert p.wait()==0 and post.count(f)==56; print('done',f)
