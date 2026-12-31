"""python fly_batt.py <tag> <inst> <packs> [key=value ...]    take off to 1.5 m, hold there until it cannot, land when 1 % is left"""
import sys; sys.path.insert(0,'lib'); from base18 import *; from batt import Batt
import numpy as np
tag,inst,N=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); kw=dict(x.split('=') for x in sys.argv[4:]); H=float(kw.pop('H',1.5)); sp=float(kw.pop('sp',12)); kw={k:float(v) for k,v in kw.items()}
cap=2453*N*kw.get('Wh',18.1)/18.1
s,v,ph=start(tag,Batt,inst,dict(MOT_THST_HOVER=min(.8,.35+.12*N),MOT_HOVER_LEARN=0,BATT_MONITOR=4,LOG_BITMASK=0),packs=N,**kw); k=ph.shm; v.setp('SIM_SPEEDUP',4)
import time; assert v.mode('GUIDED'); assert v.arm(60); mark(v,'go'); t0=k[6]; s0=k[7]; v.cmd(M.MAV_CMD_NAV_TAKEOFF,0,0,0,0,0,0,H); sleep(v,12); h12=-k[2]-.045; print('height after 12 s',round(h12,2),'soc',k[7],flush=True); v.setp('SIM_SPEEDUP',sp)
top=h12; w=time.time(); last=w; why='?'
while True:
    v.pump(.02); h=-k[2]-.045; top=max(top,h); t=k[6]-t0
    if time.time()-last>20: last=time.time(); print(f'{t/60:.1f} min h {h:.2f} soc {k[7]*100:.0f}% V {k[8]:.2f} P {k[10]:.0f} W  x{t/(last-w):.0f}',flush=True)
    if k[7]<.01: why='empty'; break
    if t>15 and h<.05: why='sank'; break
    if t>5000: why='time'; break
soc=k[7]; v.setp('SIM_SPEEDUP',2); 
if why=='empty': v.mode('LAND'); v.wait(lambda:-k[2]<.06,30,step=.01)
T=k[6]-t0; print(f'RESULT {tag} packs {N} {kw}: {T/60:.1f} min, {why}, soc left {soc*100:.0f}%, top {top:.2f} m',flush=True); open(f'{tag}.txt','w').write(f'packs {N} {kw}: {T/60:.2f} min in the air, end: {why}, charge left {soc*100:.1f} %, top height {top:.2f} m\n')
v.wait(lambda:False,3); s.finish(); ph.close(); P=np.load(f'runs/{tag}/phys.npy'); np.savez_compressed(f'{tag}.npz',P=P,t0=t0,T=T)
