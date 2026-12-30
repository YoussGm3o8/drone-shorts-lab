"""crops of finished frames in a row, full size: crop.py out.jpg x,y,w,h f1,f2.."""
import sys,numpy as np,cv2,car
from r21 import post
F=car.F; F.ov.draw=lambda im,t:None; x,y,w,h=map(int,sys.argv[2].split(',')); L=[np.asarray(post.frame(F,int(i)))[y:y+h,x:x+w] for i in sys.argv[3].split(',')]; cv2.imwrite(sys.argv[1],np.hstack(L)[...,::-1],[1,94])
