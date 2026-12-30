"""python fly_chip.py <tag> <inst> <none|small|big>
Take off to 1 m, hold the spot for 20 s, then fly 4 m sideways and back, land. Stock ArduCopter 4.7.3 in LOITER and GUIDED, no change to the tune between the three."""
import sys; sys.path.insert(0,'lib'); from base18 import *; from chip import Chip; import numpy as np
tag,inst,case=sys.argv[1],int(sys.argv[2]),sys.argv[3]
s,v,ph=start(tag,Chip,inst,dict(MOT_THST_HOVER=.45,MOT_HOVER_LEARN=0,EK3_GND_EFF_DZ=0,WP_SPD=2,WP_ACC=2),case=case); k=ph.shm; ev=[]
def m(x): mark(v,x); ev.append((k[6],x))
m('go'); up(v,1.); sleep(v,4); m('hover'); sleep(v,20); m('side')
def goto(n,e,d,T): pva_=v.c.mav.set_position_target_local_ned_send(0,v.c.target_system,v.c.target_component,M.MAV_FRAME_LOCAL_NED,0b110111111000,n,e,d,0,0,0,0,0,0,0,0); sleep(v,T)
goto(0,4,-1,5); m('back'); goto(0,0,-1,6); m('end'); v.mode('LAND'); sleep(v,5); s.finish(); ph.close()
P=np.load(f'runs/{tag}/phys.npy'); T=P[:,0]; o=1+3+4+3+3+16; t={x:a for a,x in ev}
h=(T>t['hover'])&(T<t['side']); r=P[h,o:o+4].mean(0); a=P[h,o+6:o+9]; w=P[h,11:14]; ac=a-a.mean(0)
print(case,'turns/s',r.round(1),'rpm',(r*60).round(),'pull g',round(P[h,o+5].mean()/9.80665*1000,1))
print(' hold: n',np.ptp(P[h,1]).round(3),'e',np.ptp(P[h,2]).round(3),'h',np.ptp(P[h,3]).round(3),'m  tilt sd',(np.degrees(2*np.abs(P[h,5:7])).max(0)).round(2))
print(' shake accel m/s2 rms',ac.std(0).round(2),' as speed mm/s rms',(np.hypot(*ac[:,:2].std(0))/(2*np.pi*r[0])*1000).round(2),' gyro rad/s sd',w.std(0).round(3))
