"""Sound made from numbers: motors that follow the logged speed, hits, air, music that builds, goes quiet and lands. All of it is computed here, no recordings, apart from the free MuseScore General sound font for the orchestra.
    def snd(m):
        m.motors(T, RPS, gain, pan)          # T film seconds, RPS revs per second (n,4)
        m.hit('glass', 3.2, 1.)              # paper glass box brick wood metal thud splash crash
        m.music(drop=6.0, hush=(12.1,13.), hits=[3.2,6.0], end=18.)
    F.sound = snd"""
import numpy as np, scipy.signal as sg, soundfile as sf, subprocess, struct, os, tempfile
SR=48000
def rng(s=0): return np.random.default_rng(s)
def noise(n,s=0): return rng(s).standard_normal(n)
def band(x,lo,hi,o=2):
    if lo and hi: return sg.sosfilt(sg.butter(o,[lo,min(hi,SR*.49)],'band',fs=SR,output='sos'),x)
    return sg.sosfilt(sg.butter(o,lo or hi,'high' if lo else 'low',fs=SR,output='sos'),x)
def env(n,a,d,c=1.): t=np.arange(n)/SR; return np.minimum(1,t/max(a,1e-4))*np.exp(-np.maximum(0,t-a)/d)**c
def T(d): return np.arange(int(d*SR))/SR
def modes(d,f,dec,amp=None,seed=0): t=T(d); r=rng(seed); amp=np.ones(len(f)) if amp is None else amp; return sum(a*np.sin(6.283*q*t+r.random()*6.28)*np.exp(-t/k) for q,k,a in zip(f,dec,amp))
def sat(x,g=1.): return np.tanh(x*g)/np.tanh(g)
def boom(d=1.3,f0=120,f1=42,seed=1):
    """a low hit a phone can still play: the falling tone plus the overtones it makes when pushed"""
    t=T(d); f=f1+(f0-f1)*np.exp(-t/.05); x=np.sin(6.283*np.cumsum(f)/SR)*np.exp(-t/(d*.28)); return sat(x,3.5)*.7+band(sat(x,9),140,900)*.35
def grains(d,n,make,rate=.25,seed=0,lo=.2):
    r=rng(seed); o=np.zeros(int((d+1.2)*SR))
    for t in np.minimum(r.exponential(rate,n),d): g=make(r)*(lo+(1-lo)*r.random()**2)*np.exp(-t/(rate*2.4)); i=int(t*SR); g=g[:len(o)-i]; o[i:i+len(g)]+=g
    return o
def glass(seed=2): 
    ping=lambda r:(lambda f:modes(.02+.22*r.random(),f*np.array([1,1.71,2.63]),[.05,.03,.02],[1,.6,.4],int(r.integers(1e6)))*.5)(r.uniform(2400,8200)); x=grains(1.5,190,ping,.23,seed); c=band(noise(int(.35*SR),seed),1800,14000)*env(int(.35*SR),.0005,.045)*2.6; x[:len(c)]+=c; b=boom(.5,240,90)*.55; x[:len(b)]+=b; return x
def paper(seed=3): n=int(.7*SR); r=rng(seed); a=np.repeat(r.random(int(.7*420)+2)**3,SR//420)[:n]; x=band(noise(n,seed),900,9000)*(env(n,.002,.09)*1.5+.8*a*env(n,.03,.22)); p=band(noise(n,seed+1),120,700)*env(n,.001,.03)*2.4; return x+p
def box(seed=4): 
    def one(r): f=r.uniform(95,230); n=int(.22*SR); return modes(.22,[f,f*1.6,f*2.3,f*3.6],[.05,.035,.022,.012],[1,.7,.5,.3],int(r.integers(1e6)))+band(noise(n,int(r.integers(1e6))),300,2600)*env(n,.0008,.02)*.8
    return grains(1.0,26,one,.20,seed,.35)*1.1
def brick(seed=5):
    def one(r): f=r.uniform(700,2300); n=int(.12*SR); return modes(.12,[f,f*1.43,f*2.2],[.016,.011,.007],[1,.7,.5],int(r.integers(1e6)))*.8+band(noise(n,int(r.integers(1e6))),500,5000)*env(n,.0005,.012)
    x=grains(1.8,46,one,.36,seed)*.75; c=band(noise(int(.6*SR),seed),90,4500)*env(int(.6*SR),.0008,.075)*2.2; x[:len(c)]+=sat(c,1.5); return x
def wood(seed=6):
    def one(r): f=r.uniform(240,900); return modes(.25,[f,f*2.1,f*3.4],[.05,.03,.02],[1,.6,.4],int(r.integers(1e6)))
    x=grains(1.0,16,one,.18,seed); n=int(.25*SR); x[:n]+=band(noise(n,seed),700,7000)*env(n,.0005,.03)*2; return x
def metal(seed=7): f=np.array([310,523,811,1190,1733,2411,3307,4520]); x=modes(1.6,f*1.03,.55/np.sqrt(f/300),1/np.arange(1,9)**.5,seed)*.35; n=int(.1*SR); x[:n]+=band(noise(n,seed),1500,12000)*env(n,.0004,.015)*1.6; return x
def thud(seed=8): x=boom(.8,170,55); n=len(x); return x+band(noise(n,seed),70,900)*env(n,.001,.05)*1.7
def crash(seed=9): 
    """plastic, carbon and metal breaking up"""
    def one(r): f=r.uniform(400,3200); n=int(.09*SR); return band(noise(n,int(r.integers(1e6))),f,f*2.6)*env(n,.0004,.014)*1.5+modes(.09,[f*1.3],[.02],[.5],int(r.integers(1e6)))
    x=grains(1.3,60,one,.25,seed)*.8; t=thud(seed)[:len(x)]; x[:len(t)]+=t; return x
def splash(seed=10): n=int(1.8*SR); t=T(1.8); x=band(noise(n,seed),350,7000)*(env(n,.012,.16)*1.6+env(n,.12,.5)*.5); bl=grains(1.2,60,lambda r:(lambda f,d:np.sin(6.283*np.cumsum(f*(1+2.2*T(d)/d))/SR)*env(int(d*SR),.002,d*.35)*.5)(r.uniform(350,1300),r.uniform(.02,.07)),.4,seed); x[:len(bl)]+=bl[:n]; b=boom(.6,150,60)*.5; x[:len(b)]+=b; return x
def whoosh(d=.7,seed=11,lo=250,hi=3200,peak=.55):
    n=int(d*SR); u=np.arange(n)/n; f=lo+(hi-lo)*np.exp(-((u-peak)/.22)**2); x=noise(n,seed); o=np.zeros(n); B=512; w=np.hanning(B*2); zi=None
    for i in range(0,n-B*2,B): s=x[i:i+B*2]*w; S=np.fft.rfft(s); q=np.fft.rfftfreq(B*2,1/SR); S*=np.exp(-(np.log((q+1)/f[i+B])/.55)**2); o[i:i+B*2]+=np.fft.irfft(S)
    return o*np.exp(-((u-peak)/.24)**2)*2.2
def riser(d=2.,seed=12): n=int(d*SR); u=np.arange(n)/n; t=T(d)[:n]; f=180*2**(u*2.2); x=sum(np.sin(6.283*np.cumsum(f*k)/SR)/k for k in (1,1.5,2,3.01))*.25; return (x+band(noise(n,seed),1200,9000)*.5*u)*u**2.2
def tick(): n=int(.05*SR); return modes(.05,[2100,3300],[.008,.005])*.6+band(noise(n,1),3000,9000)*env(n,.0003,.004)
def pop(): d=.09; t=T(d); return np.sin(6.283*np.cumsum(420+900*t/d)/SR)*env(len(t),.002,.025)
HIT=dict(paper=paper,glass=glass,box=box,brick=brick,wood=wood,metal=metal,thud=thud,crash=crash,splash=splash,boom=boom)
def ir(d,tone=5000,seed=5): n=int(d*SR); r=np.stack([noise(n,seed),noise(n,seed+1)],1)*np.exp(-np.arange(n)/SR/(d/5.5))[:,None]; r=sg.sosfilt(sg.butter(1,[180,tone],'band',fs=SR,output='sos'),r,axis=0); return r/np.sqrt((r**2).sum(0))
ROOM=dict(open=(.7,3500,.10),street=(1.4,4500,.22),hall=(2.6,4200,.34),cave=(3.5,3000,.4))
# ---------- orchestra
SF2=next((f for f in ('/usr/share/sounds/sf3/MuseScore_General_Full.sf3','/usr/share/sounds/sf3/MuseScore_General.sf3','/usr/share/sounds/sf2/FluidR3_GM.sf2') if os.path.exists(f)),None)
def midi(notes,progs):
    """notes: (channel, start s, length s, key, velocity). 1 tick = 1 ms"""
    def vl(n): 
        b=[n&127]; n>>=7
        while n: b.append(n&127|128); n>>=7
        return bytes(b[::-1])
    E=[(0,0,bytes([0xC0|c,p])) for c,p in progs.items()]+[(0,1,bytes([0xB0|c,91,30])) for c in progs]
    for c,t,d,k,v in notes: E+=[(round(t*1000),3,bytes([0x90|c,int(k),int(max(1,min(127,v)))])),(round((t+d)*1000),2,bytes([0x80|c,int(k),0]))]
    E.sort(key=lambda e:e[:2]); b=b'\0\xff\x51\x03'+(1000000).to_bytes(3,'big'); l=0
    for t,_,m in E: b+=vl(t-l)+m; l=t
    b+=b'\0\xff\x2f\0'; return b'MThd'+struct.pack('>IHHH',6,0,1,1000)+b'MTrk'+struct.pack('>I',len(b))+b
def play(notes,progs,dur,gain=.7):
    if not SF2: raise SystemExit('No sound font: apt install fluidsynth musescore-general-soundfont')
    d=tempfile.mkdtemp(); m=d+'/a.mid'; w=d+'/a.wav'; open(m,'wb').write(midi(notes,progs)); subprocess.run(['fluidsynth','-ni','-q','-r',str(SR),'-g',str(gain),'-O','float','-T','wav','-F',w,SF2,m],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); x,_=sf.read(w,always_2d=True); n=int(dur*SR); o=np.zeros((n,2)); x=x[:n]; o[:len(x)]=x; return o
MOOD=dict(tense=(38,[0,0,-4,-2],(0,3,7)),epic=(38,[0,-4,3,-2],(0,3,7)),bright=(43,[0,5,-3,-5],(0,4,7)),spooky=(36,[0,1,0,-1],(0,3,6)),sneaky=(40,[0,0,3,2],(0,3,7)))
class Mix:
    def __init__(s,dur): s.dur=dur; s.n=int(dur*SR); s.fx=np.zeros((s.n,2)); s.mo=np.zeros((s.n,2)); s.mu=np.zeros((s.n,2)); s.duck=np.zeros(s.n); s.room='open'; s.k=0
    def add(s,x,t,g=1.,pan=0.,bus='fx'):
        b=getattr(s,bus); x=np.asarray(x); x=x if x.ndim==2 else np.stack([x*np.cos((pan+1)*np.pi/4)*1.414,x*np.sin((pan+1)*np.pi/4)*1.414],1); i=int(round(t*SR))
        if i<0: x=x[-i:]; i=0
        x=x[:s.n-i]
        if len(x): b[i:i+len(x)]+=x*g
    def hit(s,kind,t,g=1.,pan=0.,boomy=.5,seed=None):
        s.k+=1; f=HIT[kind]; x=f(seed=seed or s.k*13); x=x/np.abs(x[:int(.4*SR)]).max(); s.add(x,t,g*.8,pan)
        if boomy: s.add(boom(),t,g*boomy*.8)
        if g*boomy>.2: i=int(t*SR); e=np.exp(-np.arange(int(1.2*SR))/SR/.28)*min(1,g)*.75; j=max(0,i); e=e[:s.n-j]; s.duck[j:j+len(e)]=np.maximum(s.duck[j:j+len(e)],e)
    def whoosh(s,t,g=.5,d=.7,pan=0.,**k): s.k+=1; s.add(whoosh(d,seed=s.k,**k),t-d*k.get('peak',.55),g,pan)
    def riser(s,t,d=2.,g=.35): s.add(riser(d),t-d,g)
    def pop(s,t,g=.25): s.add(pop(),t,g)
    def tick(s,t,g=.3): s.add(tick(),t,g)
    def curve(s,ts,v): return np.interp(np.arange(s.n)/SR,ts,v,left=0 if False else v[0],right=v[-1])
    def motors(s,ts,rps,gain=1.,pan=0.,blades=2,load=None,tone=1.):
        """ts film seconds (rising), rps (n,motors) revs per second as heard, gain and pan numbers or arrays. For slow motion pass the slowed rps"""
        rps=np.asarray(rps,float); rps=rps[:,None] if rps.ndim==1 else rps; ts=np.asarray(ts); g=s.curve(ts,np.broadcast_to(gain,ts.shape).astype(float)); p=s.curve(ts,np.broadcast_to(pan,ts.shape).astype(float)); L=np.zeros(s.n); R=np.zeros(s.n); nz=noise(s.n,31)
        for m in range(rps.shape[1]):
            f=s.curve(ts,rps[:,m]*(1+.004*(m-1.5))); jit=1+.006*band(noise(s.n,40+m),None,9)*30/np.sqrt(9); ph=6.283*np.cumsum(f*jit)/SR; amp=np.clip(f/120,0,2.2)**1.6; x=0
            for k,a in ((1,.20),(blades,1.),(blades*2,.62),(blades*3,.42),(blades*4,.28),(blades*5,.18),(blades*7,.13),(14,.16*tone),(28,.07*tone)): x=x+a*np.sin(ph*k+m*k*1.7)*np.clip((17000-f*k)/3000,0,1)
            air=nz*(.55+.45*np.sin(ph*blades)); x=(sat(x*.5,1.4)+band(air,500,6500)*.55*np.clip(f/140,0,1.5))*amp; q=np.clip(p+.18*(m%2*2-1),-1,1); L+=x*np.cos((q+1)*np.pi/4); R+=x*np.sin((q+1)*np.pi/4)
        s.mo+=np.stack([L,R],1)*g[:,None]*.30
    def engine(s,ts,hz,gain=1.,pan=0.,rough=.4):
        """a piston or jet like drone at hz"""
        ts=np.asarray(ts); f=s.curve(ts,np.asarray(hz,float)); ph=6.283*np.cumsum(f*(1+.01*band(noise(s.n,3),None,14)*20))/SR; x=sum(np.sin(ph*k+k*k)/k**.8 for k in range(1,14)); x=sat(x,1.6)+rough*band(noise(s.n,4),200,3000)*(.6+.4*np.sin(ph)); s.add(x*s.curve(ts,np.broadcast_to(gain,ts.shape).astype(float))*.3,0,1.,pan,'mo')
    def air(s,ts,speed,gain=.5):
        """wind past the camera, speed in m/s"""
        v=s.curve(np.asarray(ts),np.asarray(speed,float)); g=np.clip(v/20,0,2)**1.5; x=np.stack([band(noise(s.n,5+i),180,1400)+.5*band(noise(s.n,7+i),1400,5000)*np.clip(v/25,0,1) for i in (0,1)],1); w=1+.4*band(noise(s.n,9),None,2.)*40; s.fx+=x*(g*np.clip(w,.3,2)*gain)[:,None]
    def rain(s,g=.25): s.fx+=np.stack([band(noise(s.n,15+i),900,11000)*.4+band(noise(s.n,17+i),200,900)*.25 for i in (0,1)],1)*g
    def thunder(s,t,g=.7,seed=3): n=int(4*SR); u=np.arange(n)/SR; x=band(noise(n,seed),30,420)*(np.exp(-u/.9)+.6*np.exp(-((u-.9)/.4)**2)+.4*np.exp(-((u-1.9)/.5)**2)); s.add(sat(x*3,2)*np.minimum(1,u/.03),t,g)
    def music(s,drop,hush=None,hits=(),end=None,start=0.,mood='tense',bpm=None,gain=1.,seed=0,after=None):
        """starts thin at once, adds a layer each bar, lands on `drop`, goes silent in hush=(a,b) and comes back on b. The tempo is bent a little so that the drop and b fall on the beat. end: last chord"""
        end=end or s.dur; root,prog,tri=MOOD[mood]; want=bpm or 124; span=drop-start; beats=max(4,round(span*want/60/4)*4) if span>2.4 else max(2,round(span*want/60)); b=span/beats; N=[]; r=rng(seed); P={0:48,1:44,2:61,3:38,4:116,5:49,6:47,7:119,8:0}; out=lambda t:hush and hush[0]-.02<=t<hush[1]-.02
        def seg(t0,t1,b,lev,i0=0):
            """lev(u) 0..1 how full the band is"""
            i=0
            while t0+i*b<t1-.05:
                t=t0+i*b; bar=(i+i0)//4; u=(t-t0)/max(.1,t1-t0); L=lev(u); ch=root+prog[bar%len(prog)]
                if not out(t):
                    for q in range(4):
                        tt=t+q*b/4; k=ch+12+[0,0,tri[2],0,tri[1],0,tri[2],0][(i*4+q)%8]; v=48+46*L+(12 if q==0 else 0)
                        if L>.12 or q%2==0: N.append((1,tt,b/4*.7,k+12,v*.62)); N.append((3,tt,b/4*.8,k,v*.72 if L>.35 else 0+v*.4))
                    if (i+i0)%4==0: 
                        for z in tri: N.append((5,t,b*4*.97,ch+24+z,34+48*L))
                        if L>.5: [N.append((2,t,b*3.6,ch+12+z,50+56*L)) for z in (0,7,12)]
                    if L>.25: N.append((4,t,.4,45 if i%4 else 40,60+58*L)); 
                    if L>.55: [N.append((4,t+q*b/4,.3,52+(q%2)*3,40+50*L*r.random())) for q in (2,3)]
                    if L>.7: N.append((9,t+b/2,.1,42,60)); N.append((9,t,.1,36,112)); (i%2 and N.append((9,t,.1,38,88)))
                i+=1
        seg(start,drop,b,lambda u:.08+.62*u**1.4)
        a=after or end
        if hush:
            h0,h1=hush; n1=max(1,round((h0-drop)/b)); seg(drop,h0,(h0-drop)/n1,lambda u:.95); seg(h1,end-.6,b,lambda u:1.); P[8]=88; N.append((8,h0+.05,max(.2,h1-h0-.1),root+36,40))
        else: seg(drop,end-.6,b,lambda u:.95)
        for t in [drop]+list(hits)+([hush[1]] if hush else []): N+=[(4,t,1.,33,124),(4,t,1.,38,120),(9,t,1.5,49,96)]+[(2,t,.5,root+z,108) for z in (0,12)]
        for z in (0,12,12+tri[1],19,24): N+=[(2,end-.6,.5,root+z,108),(5,end-.6,.55,root+12+z,100)]
        x=play([(c,t,d,k,v) for c,t,d,k,v in N if t>=0],P,s.dur,.55); 
        if hush: e=np.ones(s.n); i,j=[int(q*SR) for q in hush]; m=int(.09*SR); e[i:j]=.16; e[max(0,i-m):i]=np.linspace(1,.16,min(m,i)); x*=e[:,None]
        s.mu+=x*gain
    def save(s,f,lufs=-13.5):
        d,tone,wet=ROOM[s.room]; I=ir(d,tone); rv=np.stack([sg.fftconvolve(s.fx[:,c]+s.mo[:,c]*.5,I[:,c])[:s.n] for c in (0,1)],1)*wet; k=np.ones(int(.01*SR))/int(.01*SR); dk=1-np.convolve(s.duck,k,'same')
        rms=lambda x:np.sqrt((x**2).mean()+1e-12); mu=s.mu*(.085/max(rms(s.mu),1e-5)) if rms(s.mu)>1e-4 else s.mu; x=s.fx+rv+s.mo*(.35+.65*dk)[:,None]+mu*(.25+.75*dk)[:,None]
        x=sg.sosfilt(sg.butter(2,38,'high',fs=SR,output='sos'),x,axis=0); pk=np.abs(x).max(); 
        x*=10**((lufs-loud(x))/20); x=lift(x)
        for _ in range(3): x*=10**((lufs-loud(x))/20); x=limit(x,.80)
        a=int(.004*SR); x[:a]*=np.linspace(0,1,a)[:,None]; x[-a*3:]*=np.linspace(1,0,a*3)[:,None]; sf.write(f,x,SR,subtype='PCM_24'); print('loudness',round(loud(x),1),'LUFS, peak',round(20*np.log10(np.abs(x).max()),1),'dB')
def lift(x,at=-19.,k=.5,most=11.):
    'bring the quiet parts up for phone speakers: half of what they are below `at` dB, slowly'
    w=int(.35*SR); e=np.convolve((x**2).mean(1),np.hanning(w)/np.hanning(w).sum(),'same'); g=np.clip((at-10*np.log10(e+1e-9))*k,0,most); v=int(.12*SR); g=np.convolve(np.pad(g,v,'edge'),np.hanning(v)/np.hanning(v).sum(),'same')[v:-v]; return x*(10**(g/20))[:,None]
def loud(x):
    b,a=[1.53512485958697,-2.69169618940638,1.19839281085285],[1,-1.69065929318241,.73248077421585]; y=sg.lfilter(b,a,x,axis=0); y=sg.lfilter([1,-2,1],[1,-1.99004745483398,.99007225036621],y,axis=0); n=int(.4*SR); h=n//4; p=np.array([(y[i:i+n]**2).mean(0).sum() for i in range(0,max(1,len(y)-n),h)])+1e-12; L=-.691+10*np.log10(p); g=p[L>-70]; q=g[-.691+10*np.log10(g)>-.691+10*np.log10(g.mean())-10]; return -.691+10*np.log10(q.mean())
def limit(x,c=.80,look=.004,rel=.09):
    from scipy.ndimage import minimum_filter1d; n=int(look*SR); p=np.abs(x).max(1); g=np.minimum(1,c/np.maximum(p,1e-9)); g=minimum_filter1d(g,2*n+1); a=np.exp(-1/(rel*SR)); B=32; gg=g[:len(g)//B*B].reshape(-1,B).min(1); o=np.empty_like(gg); v=1.; ab=a**B
    for i,q in enumerate(gg): v=q if q<v else q+(v-q)*ab; o[i]=v
    g2=np.minimum(np.interp(np.arange(len(g)),np.arange(len(o))*B+B/2,o),g); w=np.hanning(n)/np.hanning(n).sum(); g2=np.convolve(np.pad(g2,n,'edge'),w,'same')[n:-n]; return np.clip(x*g2[:,None],-c*1.06,c*1.06)
