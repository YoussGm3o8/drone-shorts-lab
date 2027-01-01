"""jetblast_A.mp4 to _E.mp4: an opening + the eight shared parts, with the song made for that opening.
python versions.py [ABCDE]            makes out/jb/vX/silent.mp4, song and vX/final.mp4
E has no drawing of its own: it is cut from the frames of A's and B's openings (python versions.py split)"""
import os,sys,subprocess as sp,multiprocessing as mp,numpy as np
H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H); W=sys.argv[1] if len(sys.argv)>1 else 'ABCDE'; sys.argv=sys.argv[:1]
import jb as G; from r21 import post
F=G.F; O=F.out; BODY=['r300','r200','r175','lean','slam','wall','r50','over']; nfr={x.name:x.n for x in F.shots}; OE=os.path.join(O,'parts','oe.mkv')
FF=['-c:v','libx264','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart']
def half(j):
    """top half 300 m, bottom half 50 m, the same moment"""
    hud=F.ov; keep=hud.draw; hud.draw=lambda im,t:hud.hot(im,int(t*F.fps)); ims=[]
    for s,cy in (('oa',CUT[0]),('ob',CUT[1])):
        a,b=F.reach(s); im=np.asarray(post._one(a+j)).astype(np.float32)/255; y=int(cy-480); ims.append(im[y:y+960])
    hud.draw=keep; im=np.concatenate(ims).copy(); im[956:964]=(1,1,1)
    from hud import word,col,WH
    for p,d,y in ((100,300,100),(1,50,1030)): post.put(im,word(f'{p}%',190,col(p)),540,y+110,1,1); post.put(im,word(f'{d} m away',62,WH),540,y+235,1,1)
    u=j/30; post.put(im,post._card(('Will it *survive*?',None,112,post.YEL)),540,948,1.,1.)
    return (im.clip(0,1)*255).astype('uint8')
CUT=(770,760)
def split(n=72):
    post._F=F
    p=sp.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-preset','fast','-crf','10',*FF,OE],stdin=sp.PIPE)
    with mp.get_context('fork').Pool(3) as P:
        for im in P.imap(half,range(n)): p.stdin.write(im.tobytes())
    p.stdin.close(); p.wait(); print('split',post.count(OE))
def one(v):
    d=os.path.join(O,'v'+v); os.makedirs(d,exist_ok=True); L=os.path.join(d,'l.txt'); P=['o'+v.lower()]+BODY; fs=[OE if p=='oe' else F.part(p) for p in P]
    for p,f in zip(P,fs):
        n=post.count(f)
        if n!=nfr.get(p,72): raise SystemExit(f'{f} has {n} frames')
    open(L,'w').write(''.join(f"file '{f}'\n" for f in fs)); m=os.path.join(d,'silent.mp4')
    sp.run(['ffmpeg','-y','-v','error','-f','concat','-safe','0','-i',L,'-an','-r','30','-preset','slow','-crf','20',*FF,m],check=True); assert post.count(m)==600,post.count(m)
    print(v,'600 frames, 20.0 s',flush=True)
if __name__=='__main__':
    if W=='split': split()
    elif W.startswith('half'): post._F=F; import PIL.Image as I; s=I.new('RGB',(2160,960)); [s.paste(I.fromarray(half(j)).resize((540,960)),(k*540,0)) for k,j in enumerate((0,22,44,66))]; s.save('/tmp/h.jpg')
    else: [one(v) for v in W]
