"""What the drone's camera sees. A rolling shutter reads the picture row by row, so a shake that is faster than the picture bends it.
Row y of a frame is read at t0 + READ*y. The motor's angle at that moment comes out of the flight log, the shake turns with it:
x moves with sin(angle), the height of the row with cos(angle)*UP.
AMP (degrees the camera tips) is our assumption: a third of a degree for the small chip, the bigger cut in step with the logged pull."""
import numpy as np, cv2, math, os
HERE=os.path.dirname(os.path.abspath(__file__)); FPS=50.; READ=.016; FOV=48.; AMP=.33; UP=.6; PX=1920/2/math.tan(math.radians(FOV/2))*math.pi/180       # pixels for one degree
class Log:
    def __init__(s,case):
        Z=np.load(os.path.join(HERE,'data',f'f_{case}.npz')); P=Z['P']; o=30; s.t=Z['t']; s.p=P[:,1:4]; s.q=P[:,4:8]; s.rps=P[:,o:o+4]; s.th=np.unwrap(Z['th']) if case!='none' else np.cumsum(P[:,o])*2*np.pi/400; s.pull=P[:,o+5]; s.a=P[:,o+6:o+9]
    def turn(s,t): return np.interp(t,s.t,s.th)
    def grams(s,t): return np.interp(t,s.t,s.pull)/9.80665*1000
SMALL=None
def offsets(L,t0,n,k=1.):
    """sideways and up/down shift of n rows, in degrees"""
    global SMALL
    if SMALL is None: SMALL=Log('small').grams(60.)
    t=t0+READ*np.arange(n)/n; a=L.turn(t); A=AMP*L.grams(t0)/SMALL*k; return A*np.sin(a),A*UP*np.cos(a)
def bend(im,L,t0,k=1.):
    """im: the steady picture, a bit larger than 1080x1920 all round"""
    H,W=im.shape[:2]; mx,my=(W-1080)//2,(H-1920)//2; x,y=offsets(L,t0,1920,k); X,Y=np.meshgrid(np.arange(1080,dtype=np.float32)+mx,np.arange(1920,dtype=np.float32)+my); return cv2.remap(im,X+(x*PX).astype(np.float32)[:,None],Y+(y*PX).astype(np.float32)[:,None],cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT)
if __name__=='__main__':
    for c in ('small','big'):
        L=Log(c); t=np.arange(55,70,1/FPS); d=np.diff(L.turn(t))/2/np.pi; f=d-np.round(d); print(c,'turns between two pictures, past whole ones',f.mean().round(3),'spread',f.std().round(3),'pull',L.grams(t).mean().round(1),'px',(AMP*L.grams(60)/112*PX).round(1))
