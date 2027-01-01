"""evolve_A.mp4 to _E.mp4: opening o[a-e] + the nine body parts, each with the same song and its own hits.  python versions.py [ABCDE]   makes out/evo/vX/silent.mp4"""
import os,sys,subprocess as sp
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); W=sys.argv[1] if len(sys.argv)>1 else 'ABCDE'; sys.argv=sys.argv[:1]
import evo as G; from r21 import post
F=G.F; O=F.out; BODY=['chaos','keep','copy','fam','line','win','race','fin','why']; nfr={x.name:x.n for x in F.shots}
def one(v):
    P=['o'+v.lower()]+BODY; d=os.path.join(O,'v'+v); os.makedirs(d,exist_ok=True); L=os.path.join(d,'l.txt'); fs=[F.part(p) for p in P]
    for p,f in zip(P,fs):
        n=post.count(f)
        if n!=nfr[p]: raise SystemExit(f'{f} has {n}, not {nfr[p]}')
    open(L,'w').write(''.join(f"file '{f}'\n" for f in fs)); m=os.path.join(d,'silent.mp4')
    sp.run(['ffmpeg','-y','-v','error','-f','concat','-safe','0','-i',L,'-an','-r',str(F.fps),'-c:v','libx264','-preset','slow','-crf','16','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',m],check=True)
    N=sum(nfr[p] for p in P); assert post.count(m)==N,(post.count(m),N); print(v,N,'frames',N/F.fps,'s',flush=True)
for v in W: one(v)
