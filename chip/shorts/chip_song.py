"""chip: the drone whose video turns to jelly.
STYLE: UK garage. A picture that wobbles wants a bass that wobbles: skippy swung drums, a warm organ, and a bass whose shake opens up as the bite gets bigger.
One song, one tempo (134.48), one drop, 13 bars. The drop is beat 32 (14.27 s): the pull of the bitten propeller passes what the whole drone weighs.
The end leads back into the first bar, so the loop never stops."""
import sys,os
KIT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'sound'); sys.path[:0]=[KIT]
from dronesound import *; from synth import *; from kit import track
DUR=23.2; DROP=14.267; BEATS=52; SW=.30
Fm,Db,Eb,Cm,Bb,C7=[(29,(56,60,63,67)),(37,(53,56,60,63)),(39,(55,58,62,65)),(36,(55,58,60,63)),(34,(53,56,61,65)),(36,(52,58,60,63))]
BARS=[Fm,Fm,Db,Eb,Fm,Cm,Db,C7, Fm,Db,Eb,Fm,C7]
def organ(n,d):
    """drawbar organ with a knock at the front, the garage stab"""
    d=min(d,.30); N=int((d+.12)*SR); t=np.arange(N)/SR; f=440*2**((n-69)/12); x=sum(a*np.sin(2*np.pi*f*k*t+k) for k,a in ((.5,.35),(1,1.),(2,.75),(3,.42),(4,.22),(6,.10))); x+=.5*np.sin(2*np.pi*f*3*t)*np.exp(-t/.025)
    x=np.tanh(1.2*x*.5); e=adsr(N,.002,.16,.35,.07,d); w=.004*SR; return np.stack([x*e,np.interp(np.arange(N)-w*(1+.12*np.sin(2*np.pi*5.5*t)),np.arange(N),x*e)],1)*.6
def wob(rate,lo=140,hi=2600,drive=2.6,shape=1.4):
    """bass whose filter shakes. rate is shakes per second"""
    def v(n,d):
        N=int((d+.04)*SR); t=np.arange(N)/SR; f=440*2**((n-69)/12); a=sum(saw(np.full(N,f*2**(q/1200)),R.random()) for q in (-11,0,10)); s=np.sign(np.sin(2*np.pi*f*t)); x=np.tanh(drive*(a*.35+.3*s)); u=(.5+.5*np.cos(2*np.pi*rate*t))**shape
        return sweep(x,lo*(hi/lo)**u)*adsr(N,.004,2.,.95,.02,d)*(.72+.28*u)*.6
    return v
def ooh(n,d,vowel=(480,1050,2500)):
    """a sung chop made of a buzz and three formants"""
    N=int((d+.10)*SR); t=np.arange(N)/SR; f=440*2**((n-69)/12)*2**((-1.2*np.exp(-t/.03)+.15*np.sin(2*np.pi*5.5*t))/12); x=saw(f)+.05*R.normal(size=N); o=sum(g*filt(x,q*.86,q*1.16) for q,g in zip(vowel,(1.,.8,.35))); return o*adsr(N,.012,.5,.7,.06,d)*1.4
def song():
    s=track(DUR,BEATS,DROP); a,D,z=s.first,s.drop,s.beats; b=s.b
    K,SN,CL=kick(185,52,.13,.6,1.9),snare(215,.09,.9,.6),clap(); rim=filt(load('drums/drum_snare_soft'),300)[:int(.12*SR)]*env(int(.12*SR),.0005,.05); sh=load('hits/card_slide_1')[:int(.07*SR)]*env(int(.07*SR),.006,.04)
    # two step: the kick skips the third beat, everything leans late
    s.seq('kick',K,'x.........x.....',a,D-4,.95,swing=SW,duck=True); s.seq('kick',K,'x...x...x...x...',D-4,D-1,.85,duck=True); s.seq('kick',K,'x.........x..o..x..o......x.....',D,z,1.05,swing=SW,duck=True)
    s.seq('snare',SN,'....x.......x...',a,z,.8); s.seq('snare',CL,'....x.......x...',D,z,.75); s.seq('ghost',rim,'...o...o.o.....o.......o.oo...o.',a,z,.9,.18,swing=SW)
    s.seq('hats',lambda:hat(.016,8200),'..x...x...x...x.',a,z,.8,.1,swing=SW); s.seq('hats',lambda:hat(.010,9500),'oo.ooo.ooo.ooo.o',a,z,.7,-.22,swing=SW); s.seq('open',lambda:hat(.10,6500),'..x...x...x...x.',D,z,.7,-.1); s.seq('shake',sh,'x.oxx.oxx.oxx.ox',a+16,z,.6,.3,swing=SW)
    G=SW/4
    # bass: a round sub that skips, and the wobble on top. slow shakes for the small chip, faster and wider once the bite is big
    for i,(r,_) in enumerate(BARS):
        B=4*i; hot=B>=D; L=[(0,1.6,r),(1.75+G,.6,r),(2.5,.72,r+12 if hot else r),(3.25+G,.55,r+(7 if i%2 else 10))]
        s.notes('sub',lambda n,d:sub808(n if n>=29 else n+12,d,1.5,3.,.25),[(q,d,n if n<41 else n-12) for q,d,n in L],B,1.)
        if not hot: s.notes('bass',wob(1/b*(1 if i<4 else 2),150,900 if i<4 else 1500),[(0,1.7,r+12),(1.75+G,.6,r+12),(2.5,1.45,r+12)],B,.8)
        else:
            W=[(0,1.,r+12,3),(1.,.7,r+12,6),(1.75+G,.65,r+24,4),(2.5,.72,r+12,6),(3.25+G,.6,r+19,8)] if i%2==0 else [(0,.72,r+12,4),(.75+G,.6,r+24,4),(1.5,.95,r+12,3),(2.5,.45,r+12,8),(3.,.9,r+12,6)]
            for q,d,n,k in W: s.notes('bass',wob(k/3/b*1.5,130,3800,3.2,1.2),[(q,d,n)],B,1.)
    # organ: the garage stab, off the beat
    for i,(r,c) in enumerate(BARS):
        P=[(.75+G,.4),(1.5,.5),(2.75+G,.3),(3.5,.45)] if i%2 else [(0,.5),(.75+G,.4),(2.25+G,.4),(3.,.5)]
        s.notes('organ',organ,[(q,d,list(c)) for q,d in P],4*i,1.)
        if 4*i>=D: s.notes('organ',organ,[(q,d,[n+12 for n in c[1:]]) for q,d in P],4*i,.45)
    s.bus['organ']=sweep(s.bus['organ'],np.exp(s.curve([(0,np.log(2400)),(16,np.log(3000)),(24,np.log(2200)),(31.9,np.log(7000)),(32,np.log(12000)),(50,np.log(8000)),(52,np.log(2400))])))
    # bell: a small tune that answers the organ, one note short like the blade
    T={0:[(1.,.5,'C6'),(2.,.5,'Ab5'),(3.25+G,.5,'G5')],2:[(1.,.5,'C6'),(2.,.5,'Ab5'),(3.25+G,.5,'F5')],4:[(1.,.5,'C6'),(2.,.5,'Eb6'),(3.25+G,.5,'C6')],6:[(1.,.5,'Ab5'),(2.,.5,'C6'),(3.25+G,.5,'Eb6')]}
    for i,L in T.items(): s.notes('bell',lambda n,d:bell(n,d,2.,1.4,.35),[(q,d,m.replace('Ab','Gs').replace('Eb','Ds')) for q,d,m in L],4*i,1.,.2)
    # the chops: sung hook of the drop, whispered twice before it
    V=[(0,.4,'Gs4'),(.75+G,.35,'Gs4'),(1.5,.55,'C5'),(2.75+G,.3,'As4'),(3.25+G,.55,'Gs4')]; V2=[(0,.4,'C5'),(.75+G,.35,'C5'),(1.5,.55,'Ds5'),(2.5,.4,'C5'),(3.25+G,.55,'As4')]
    for i in (5,7): s.notes('hint',ooh,V[2:],4*i,1.,-.1)
    for i in range(8,12): s.notes('vox',lambda n,d:np.stack([ooh(n,d),ooh(n,d,(430,900,2700))],1),V if i%2==0 else V2,4*i,1.); s.notes('vox',ooh,[(q,d,midi(m)-12) for q,d,m in (V if i%2==0 else V2)],4*i,.4)
    s.notes('vox',ooh,[(0,.4,'As4'),(.75+G,.35,'As4'),(1.5,.8,'C5')],48,.9)
    # far warm chord
    p=track(DUR,BEATS,DROP,5)
    for i,(r,c) in enumerate(BARS): p.notes('p',lambda n,d:supersaw(n,d,5,.14,9000,.04,.1,3.,.9,1.),[(0,3.95,list(c))],4*i,.3)
    s.B('pad')[:]=sweep(p.bus['p'],np.exp(s.curve([(0,np.log(700)),(24,np.log(900)),(31.8,np.log(3500)),(32,np.log(6000)),(50,np.log(4000)),(52,np.log(700))])))
    # one build, one drop
    s.add('fx',riser(8*b,300,8500),D-8,.5); s.seq('roll',SN,'o...o...o...o...',D-8,D-4,.45); s.seq('roll',SN,'o.o.o.o.o.o.o.o.',D-4,D-2,.5); s.seq('roll',SN,'oooooxxx',D-2,D-.3,.5); s.add('fx',crash(1.5),D,.6); s.add('fx',crash(.6),0,.12); s.seq('roll',SN,'o.oo',z-1,z,.5,swing=SW)
    return s
LEVEL=dict(kick=-14.5,snare=-16,ghost=-27,roll=-29,hats=-26,open=-29,shake=-31,sub=-16.5,bass=-18,organ=-20.5,bell=-27,hint=-28,vox=-22.5,pad=-25,fx=-27)
SPACE=dict(snare=(.10,0),ghost=(.12,0),roll=(.1,0),organ=(.14,.16),bell=(.3,.35),hint=(.35,.35),vox=(.2,.22),pad=(.2,0),fx=(.2,0),bass=(.03,0)); LOW=dict(bass=105,organ=190,pad=220,bell=400,hint=250,vox=250,fx=300,hats=400,open=400,ghost=220,roll=170,shake=900)
PUMP=(.5,.14); ROOM=(.9,.8)
