"""python thumb.py out.jpg    the picture for the video list: just before the bricks"""
import sys; o=sys.argv.pop(1); import walls,cv2; from r21 import post
F=walls.F; F.ov.T.clear(); F.ov.N.clear(); t=12.60; F.ov.text(t-1,t+1,'Which wall\n*STOPS* it?',y=350,size=150,pop=False)
im=post.frame(F,int(t*F.fps)); cv2.imwrite(o,im[...,::-1],[1,94])
