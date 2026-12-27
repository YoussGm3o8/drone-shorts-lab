"""One drone, one wall at 60 km/h. python fly_walls.py <tag> <inst> <none|glass|boxes|bricks>
Stock ArduCopter in GUIDED. This script gives it a lean angle and thrust 200 times a second, holds 60 km/h and the height, and asks it to stop once it is past the wall."""
import sys; sys.path.insert(0,'lib'); from base18 import *; from smash import Smash
tag,inst,kind=sys.argv[1],int(sys.argv[2]),sys.argv[3]; G=9.80665; V0=60/3.6; X=70.; H=dict(none=1.15,glass=1.12,boxes=1.02,bricks=.88)[kind]; TW=5.
class S(Smash): out=f'runs/{tag}/bits.npz'
s,v,ph=start(tag,S,inst,dict(GUID_OPTIONS=8,ATC_INPUT_TC=.08,ATC_ANGLE_MAX=60,MOT_THST_HOVER=.2,WP_SPD_UP=4,MOT_HOVER_LEARN=0,FS_DR_ENABLE=0,ATC_ACC_R_MAX=1500,ATC_ACC_P_MAX=1500),m=3.0,tw=TW,I=(.034,.034,.055),arm=.25,D=.28,cd=(.10,.022)); lim=lambda x,a,b:max(a,min(b,x)); k=ph.shm; KT=1.
put=False
def fly(an,ae,az):
    f=max(az+G,4.); v.attitude(lim(math.atan2(ae,f),-.7,.7),-lim(math.atan2(an,f),-.95,.95),0,lim(math.sqrt(an*an+ae*ae+f*f)/G/TW*KT,.02,.98))
up(v,1.6); sleep(v,1); t0=k[6]; I_=0.; hit=None; go=None; best=0; vn0=0
while True:
    v.pump(.002); t=k[6]; n,e,h=k[0],k[1],-k[2]; vn,ve,vz=k[3],k[4],-k[5]
    if go is None and t-t0>5: go=t; mark(v,'go')
    ht=H; I_=lim(I_+.006*(ht-h),-2.,2.); drag=(.10*vn+.022*vn*abs(vn))/3.
    if hit is None and k[7]>0: hit=k[7]; mark(v,'hit'); vn0=vn
    if hit is None and kind=='none' and n>X: hit=t; mark(v,'hit')
    az=lim(6*(ht-h)-4.5*vz+2*I_,-5,9)
    if go is None: an=-1.5*n-2.2*vn
    elif hit is None: an=lim(2.2*(V0-vn),-3,6.5)+drag
    else:
        an=lim(1.8*((V0 if t-hit<.55 and kind!='bricks' else 0)-vn),-9,5)+drag; az=lim(6*(max(ht,1.6 if t-hit>.6 else 0)-h)-4.5*vz,-5,9)
    if kind!='none' and not put and n>X-18: put=True; ph.set('wall',(kind,X,H))
    fly(an,lim(-3*e-3*ve,-5,5),az)
    if hit and t-hit>4.2: break
    if t-t0>30: print('timeout',n,h,vn); break
print('end',round(n,2),round(e,2),round(h,2),'speed',round(vn*3.6,1)); s.finish(); ph.close()
P=np.load(f'runs/{tag}/phys.npy') if 'np' in globals() else __import__('numpy').load(f'runs/{tag}/phys.npy'); T=P[:,0]; j=(T>(hit or 0)-.3).argmax()
for i in range(j,min(len(T),j+int(400*4)),40): print(f"{T[i]-(hit or 0):+.2f}s n {P[i,1]:.2f} e {P[i,2]:.2f} h {-P[i,3]:.2f} v {P[i,8]*3.6:.1f} km/h")
