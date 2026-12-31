import sys; a=sys.argv[1:]; sys.argv=sys.argv[:1]
import numpy as np; from r21 import post; from PIL import Image
im=np.asarray(Image.open(a[0]).convert('RGB')).astype(np.float32)/255
post.put(im,post._card(('*PICK* one',None,170,post.YEL)),540,400,1.,1.)
for t,x,y in (('10°',290,675),('45°',822,640),('65°',250,1140),('90°',862,1180)): post.put(im,post._card((t,None,110,post.YEL)),x,y,1.,1.)
Image.fromarray((im.clip(0,1)*255).astype('uint8')).save(a[1],quality=94)
