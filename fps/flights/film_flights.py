"""the flights drawn in the film: saves ~/fps/trk/NAME.trk, then data/flights.npz (float32, 120 rows a second)"""
import sys,os,json; from sweep import *
import numpy as np
T=H+'/trk/'; B={'TKO':'1.95','AFTER':'9','BM':'.057','BR':'.0335','BK':'18000','BC':'6'}
S={'n2':(2,30,5,0,0,0,9),'n2b':(2,11,5,0,0,0,9),'n5':(5,14,5,0,0,0,9),'n5b':(5,16,5,0,0,0,9),'n10':(10,28,5,0,0,0,9.5),'n10b':(10,17,5,0,0,0,9.5),'n50':(50,14,5,0,0,0,9.5),'n400':(0,14,5,0,0,0,9.5),'b13':(13,14,5,8,3,315,14),'b30':(30,14,5,8,3,315,14),'b400':(0,14,5,8,3,315,14),**{f'n12_{s}':(12,s,5,0,0,0,14) for s in (11,13,14,15,16,18)}}
if __name__=="__main__":
  with ThreadPoolExecutor(5) as ex: R=list(ex.map(lambda k: one(S[k],T+k+'.trk',B),S))
  o={}
  for k,r in zip(S,R):
      a=np.fromfile(T+k+'.trk','f4').reshape(-1,24)[::2]; o[k]=a; q=a[:,4:8]; lean=np.degrees(np.arccos(np.clip(1-2*(q[:,1]**2+q[:,2]**2),-1,1))); z=-a[:,3]; w=a[:,0]>5
      print(k,r['why'],'tip',round(r['tumble'],2),'floor',round(r['crash'],2),'max',lean[w].max().round(),'at',a[w,0][lean[w].argmax()].round(2),'low',z[w].min().round(2),'end',a[-1,1:4].round(2),len(a))
  np.savez_compressed(H+'/flights.npz',**o)
