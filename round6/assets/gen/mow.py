import numpy as np
from PIL import Image, ImageFilter
rng=np.random.default_rng(7); n=1024
def tile_noise(scale, amp):
    f=n//scale; g=rng.standard_normal((f,f))
    im=Image.fromarray(((g-g.min())/np.ptp(g)*255).astype(np.uint8)).resize((n,n),Image.BICUBIC)
    # make tileable by wrapping blur
    a=np.array(im,float)/255-0.5
    return a*amp
base=np.zeros((n,n))
for s,a in ((4,0.35),(16,0.25),(64,0.18),(256,0.12)): base+=tile_noise(s,a)
x=np.arange(n)
band=np.where((x//(n//2))%2==0, 1.0, 0.0)[None,:]
band=np.array(Image.fromarray((band*255).astype(np.uint8).repeat(n,0)).filter(ImageFilter.GaussianBlur(6)),float)/255
blade=rng.standard_normal((n,n))*0.06
g0=np.array([0.30,0.52,0.17]); g1=np.array([0.24,0.43,0.13])
col=(g0[None,None,:]*band[...,None]+g1[None,None,:]*(1-band[...,None]))
col=col*(1+base[...,None]*0.5+blade[...,None])
# dry patches
dry=np.clip(tile_noise(8,1.0)*2-0.35,0,1)[...,None]*0.25
col=col*(1-dry)+np.array([0.45,0.45,0.22])*dry
img=Image.fromarray((np.clip(col,0,1)*255).astype(np.uint8))
img.save('tex/grass_mow.png'); img.resize((256,256)).save('/tmp/gm.png')
