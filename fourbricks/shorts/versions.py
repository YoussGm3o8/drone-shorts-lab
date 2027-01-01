"""fourbricks_A.mp4 to _E.mp4: an opening (oA..oE) + the eleven shots all five share, the same song, each opening with its own sounds.  python versions.py [ABCDE]"""
import os,sys,subprocess as sp
from r21 import post
W=sys.argv[1] if len(sys.argv)>1 else 'ABCDE'; sys.argv=sys.argv[:1]
import fb as G; F=G.F; O=F.out; H=os.path.dirname(os.path.abspath(__file__)); KIT=os.path.join(os.environ.get('SOUND_KIT',os.path.join(os.path.dirname(os.path.abspath(__file__)),'sound')),'kit.py')
BODY=['oneU','oneD','twoU','twoD','switch','threeU','threeD','fourU','fourT','drop','loop']; nfr={x.name:x.n for x in F.shots}
def one(v):
    P=['o'+v]+BODY; d=os.path.join(O,'v'+v); os.makedirs(d,exist_ok=True); fs=[F.part(p) for p in P]
    for p,f in zip(P,fs):
        n=post.count(f)
        if n!=nfr[p]: raise SystemExit(f'{f} has {n}, not {nfr[p]}')
    L=os.path.join(d,'l.txt'); open(L,'w').write(''.join(f"file '{f}'\n" for f in fs)); m=os.path.join(d,'silent.mp4'); N=sum(nfr[p] for p in P); assert N==680,N
    sp.run(['ffmpeg','-y','-v','error','-f','concat','-safe','0','-i',L,'-an','-r',str(F.fps),'-c:v','libx264','-preset','slow','-crf','16','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',m],check=True)
    assert post.count(m)==N; e=dict(os.environ,OPENING=v); sp.run([sys.executable,KIT,'make',os.path.join(H,'fb_song.py'),d],check=True,env=e,stdout=open(os.path.join(d,'sound.txt'),'w'),stderr=sp.STDOUT)
    out=os.path.join(O,f'fourbricks_{v}.mp4'); post.join(m,os.path.join(d,'fb_song.wav'),out); print(v,post.count(out),'frames',out,flush=True)
for v in W: one(v)
