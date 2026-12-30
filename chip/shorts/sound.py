"""the same song under all five versions, with the sounds of each version laid on its own cuts.
python sound.py A [B ..]  writes song/chip_A.wav and, if the silent film is there, joins them"""
import sys,os; HERE=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[HERE]
import numpy as np, chip_song as M; from kit import mix,join
import cut
def effects_for(v):
    P=cut.plan(v); F=cut.FPS
    def fx(m):
        ts=[0.];rps=[150.];rate=[1.];g=[0.]
        def on(a,b,r,q,G):                      # motors heard from a to b
            ts.extend([a,a+.06,b-.06,b]); rps.extend([r]*4); rate.extend([q]*4); g.extend([0,G,G,0])
        for n,a,e,u,s in P:
            a/=F;e/=F;u=(u or 0)/F
            if n=='feed': on(a,e,157,.75,.42 if s['j']=='small' else .5)
            elif n[:4]=='desk': on(a,e,150 if n=='desk0' else 156,1.,.42)
            elif n in('spin1','spin2'): on(a,e,155,.10,.36)
            if s.get('zout'): m.whoosh(a+.20,.45)
            if s.get('zin'): m.whoosh(e-.28,.45)
            if n in('cut1','cut2'):
                t=a+cut.C.BITE-u; big=n=='cut2'
                m.play('hits/metallatch',t-.03,.55,0,3 if not big else 0); m.play('hits/perc_snap',t,.85 if not big else 1.,.05,2 if not big else -2,send=.2); m.play('hits/metalclick',t+.02,.5,.1,-2)
                for k,q in enumerate((.13,.24,.31)): m.play('hits/die_throw_2' if big else 'hits/glass_light_00%d'%k,t+q,(.30,.17,.09)[k],.25,10 if not big else 5,length=.12,lo=900)
            if n=='rice': m.play('hits/card_place_1' if False else 'hits/bookplace3',a+.02,.35,0,8,length=.15)
            if n=='new': m.play('hits/metalclick',a+.30,.7,0,0); m.play('hits/metallatch',a+.36,.5,0,4)
            if n=='solid': m.play('hits/cloth3',a+.02,.35,0,-4); m.play('hits/cloth1',a+.56,.4,0,-6)
            if n=='spin2': m.hit('brick',a+cut.HOT-u,.32,duck=False)
        i=np.argsort(ts,kind='stable'); T,R,Q,G=[np.array(x,float)[i] for x in (ts,rps,rate,g)]; T=T+np.arange(len(T))*1e-6; m.motors(T,R,Q,G)
    return fx
def one(v):
    M.effects=effects_for(v); o=mix(M,os.path.join(HERE,'song'),f'chip_{v}'); f=os.path.join(cut.OUT,f'chip_{v}_silent.mp4')
    if os.path.exists(f): join(f,o+'.wav',os.path.join(cut.OUT,f'chip_{v}.mp4')); print('joined',v)
if __name__=='__main__': [one(v) for v in sys.argv[1:]]
