"""The sound of a new short, start to finish. The how and why is in GUIDE.md.

    python3 kit.py tempo 20 11 --hits 3.2,6.5 --bpm 85-130     tempos where the drop at 11 s starts a bar and the end runs into the start
    python3 kit.py make mysong.py out [video.mp4]              song + effects, and the clip with the new sound if you name one
    python3 kit.py check out/mysong_stems.npz                  the numbers next to the songs that were liked and rejected
    python3 kit.py songs                                       what has been used, so the next one is different

mysong.py is a copy of new_song.py. In a film made with round21_kit:  import kit, mysong; kit.attach(F, mysong)"""
import os,sys,json,subprocess,importlib.util,numpy as np
H=os.path.dirname(os.path.abspath(__file__)); H in sys.path or sys.path.insert(0,H)
from dronesound import Mix,SR,lufs
from synth import Track
BOOK=os.path.join(H,'songs.json')
def tempo(dur,drop,hits=(),lo=80,hi=180,bar=4,show=8):
    """every whole number of beats that fits the clip. the drop is always the first beat of a bar. sorted by how close the other hits fall to a half beat"""
    R=[]
    for n in range(int(np.ceil(dur*lo/60)),int(dur*hi/60)+1):
        b=dur/n; k=round(drop/b); off=drop-k*b; e=[abs((h-off)/b*2-round((h-off)/b*2))*b/2 for h in hits]
        R.append(dict(beats=n,bpm=round(60/b,2),drop_beat=k,offset=round(off,4),worst_hit_ms=round(1000*max(e,default=0)),hits=[round((h-off)/b,2) for h in hits],whole_bars=n%bar==0))
    R.sort(key=lambda r:(r['worst_hit_ms']>45,not r['whole_bars'],r['worst_hit_ms']))
    for r in R[:show]: print(f"{r['bpm']:7.2f} bpm  {r['beats']:3d} beats  drop on beat {r['drop_beat']:3d}  furthest hit {r['worst_hit_ms']:3d} ms  hits at beats {r['hits']}{'  whole bars, cleanest loop' if r['whole_bars'] else ''}")
    return R
def track(dur,beats,drop,seed=3):
    """a Track whose bars start at beat 0, 4, 8 ... counted from .first (0 or below). s.drop is the beat the drop falls on, always a bar line. s.beats is how many the clip lasts"""
    b=dur/beats; k=round(drop/b); s=Track(dur,60/b,drop-k*b,seed); s.drop=k; s.beats=beats; s.first=k%4-4 if k%4 else 0; return s
def mix(M,out,name=None,dur=None):
    """M is a song file: DUR, song(), LEVEL, and if needed SPACE, LOW, PUMP, effects(m), FX, MOTOR, MUSIC, ROOM"""
    name=name or M.__name__.split('.')[-1]; G=lambda k,d:getattr(M,k,d); D=dur or M.DUR
    if abs(D-M.DUR)>.02: raise SystemExit(f'the film is {D:.2f} s and the song was written for {M.DUR:.2f} s. set DUR and pick the tempo again')
    s=M.song(); x,_=s.mixdown(M.LEVEL,G('SPACE',{}),G('LOW',{}),pump=G('PUMP',(.5,.17))); m=Mix(D,seed=4,space=G('ROOM',(.8,.8)))
    if hasattr(M,'effects'): M.effects(m)
    lost=[q for q in m.mutes if set(q[2])-{'motor','amb'}]
    if lost: print('ignored',len(lost),'hush on the music or the hits: the song never stops. only a motor that is off may go quiet')
    m.mutes=[(a,b,tuple(k for k in w if k in('motor','amb')),max(f,.12),v) for a,b,w,f,v in m.mutes if q_only(w)]
    for k,g in (('fx',G('FX',.8)),('motor',G('MOTOR',.8)),('amb',G('MOTOR',.8))): m.b[k]*=g; m.v[k]*=g
    n=min(len(x),m.n); m.b['music'][:n]+=x[:n]*G('MUSIC',1.4); m0=m.mix; m.mix=lambda:m0((.22,.35,.22))       # a crash leans the song back about 2 dB, for a moment
    os.makedirs(out,exist_ok=True); f=os.path.join(out,name); m.save(f+'.wav'); np.savez_compressed(f+'_stems.npz',**{k:v.astype(np.float32) for k,v in m.stems.items()})
    print('loudness on its own:',{k:round(float(lufs(v)),1) for k,v in m.stems.items() if np.abs(v).max()>1e-6}); return f
def q_only(w): return not set(w)-{'motor','amb'}
def join(video,wav,out): subprocess.run(['ffmpeg','-v','error','-y','-i',video,'-i',wav,'-map','0:v','-map','1:a','-c:v','libx264','-preset','fast','-b:v','7M','-maxrate','10M','-bufsize','14M','-pix_fmt','yuv420p','-af','volume=-1.5dB','-c:a','aac','-b:a','256k','-movflags','+faststart',out],check=True)
def attach(F,M):
    """hand the sound of a round21_kit film to this kit. F.main() then makes it with 'sound' and 'finish' as usual"""
    def wav(f): o=mix(M,os.path.dirname(f) or '.',os.path.basename(f)[:-4],F.dur); assert o+'.wav'==f or os.path.samefile(o+'.wav',f); print(f)
    F.sound=getattr(M,'effects',None) or (lambda m:None); F.wav=wav
def bend(x):
    """loudness of the song in half beats-ish windows of .4 s: range and biggest step, dB"""
    h=int(.4*SR); L=np.array([10*np.log10((x[i:i+h]**2).mean()+1e-9) for i in range(0,len(x)-h+1,h//2)]); return float(np.ptp(L)),float(max(abs(L[i+2]-L[i]) for i in range(len(L)-2)))
def book(): return json.load(open(BOOK)) if os.path.exists(BOOK) else []
def measure(f):
    x=np.load(f)['music'] if f.endswith('.npz') else np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-f','f32le','-ac','2','-ar',str(SR),'-'],capture_output=True,check=True).stdout,np.float32).reshape(-1,2)
    r=dict(zip(('range_db','step_db'),(round(v,1) for v in bend(x))))
    try: import ears; q=ears.flow(ears.load(f)); r['beat_lost']=len(q['pulse lost']); r['silences']=len(q['silences'])
    except ImportError as e: print('  beat check skipped, needs:',e.name)
    try: import clap; e=clap.emb(clap.audio(f)).mean(0); r['print']=[round(float(v),4) for v in e/np.linalg.norm(e)]
    except ImportError as e: print('  look-alike check skipped, needs:',e.name,'(sh get_ears.sh)')
    except Exception as e: print('  look-alike check skipped, run: sh get_ears.sh')
    return r
def check(f):
    r=measure(f); B=book(); bad=[]; me=os.path.basename(f).replace('_stems.npz','')
    print('==',os.path.basename(f)); print('  beat lost',r.get('beat_lost','?'),' silences',r.get('silences','?'),' loudness range',r['range_db'],'dB  biggest step',r['step_db'],'dB')
    if r.get('beat_lost'): bad.append('the beat gets lost somewhere')
    if r.get('silences'): bad.append('the song goes silent somewhere')
    if r['step_db']>7: bad.append(f"a loudness jump of {r['step_db']} dB. walls and train have 4.0 and 5.5")
    if 'print' in r:
        S=sorted(((round(float(np.dot(r['print'],s['print'])),2),s['name'],s['verdict']) for s in B if 'print' in s and s['name']!=me),reverse=True); print('  sounds like:',', '.join(f'{n} {v} ({q})' for v,n,q in S))
        if S and S[0][0]>=.8: bad.append(f'too close to {S[0][1]} ({S[0][0]}), change the style or the main instruments')
    print('  FIX: '+'; '.join(bad) if bad else '  nothing to fix by the numbers. they say nothing about whether it is good, that is his ear'); return r,bad
def add(name,f,verdict,**k):
    """after he has heard it: verdict liked or rejected"""
    B=[s for s in book() if s['name']!=name]; B.append(dict(name=name,verdict=verdict,**k,**measure(f))); t=BOOK+'.part'; json.dump(B,open(t,'w'),separators=(',',':')); os.replace(t,BOOK)
def load(p):
    s=importlib.util.spec_from_file_location(os.path.basename(p)[:-3],p); M=importlib.util.module_from_spec(s); s.loader.exec_module(M); return M
if __name__=='__main__':
    a=sys.argv[1:]; opt=lambda k,d:a[a.index(k)+1] if k in a else d
    if not a: print(__doc__)
    elif a[0]=='tempo': lo,hi=map(float,opt('--bpm','80-180').split('-')); tempo(float(a[1]),float(a[2]),[float(q) for q in opt('--hits','').split(',') if q],lo,hi)
    elif a[0]=='make':
        f=mix(load(a[1]),a[2]); 
        if len(a)>3: join(a[3],f+'.wav',f+'.mp4'); print(f+'.mp4')
        check(f+'_stems.npz')
    elif a[0]=='check': [check(f) for f in a[1:]]
    elif a[0]=='songs': [print(f"{s['name']:12s} {s['verdict']:9s} {s.get('bpm','')} bpm  {s.get('style','')}: {s.get('instruments','')}") for s in book()]
