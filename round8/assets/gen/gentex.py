import os
import numpy as np
from PIL import Image, ImageFilter
rng = np.random.default_rng(3)
def fbm(n, octaves=6, base=4):
    out = np.zeros((n, n))
    amp = 1.0
    for o in range(octaves):
        f = base * 2**o
        g = rng.standard_normal((f, f))
        # tileable upsample via FFT-free bicubic: tile then resize
        im = Image.fromarray(g.astype(np.float32), mode='F').resize((n, n), Image.BICUBIC)
        a = np.array(im)
        # make tileable by wrapping blend
        out += amp * a
        amp *= 0.55
    out = (out - out.min()) / (out.max() - out.min())
    return out
def tileable(a):
    n = a.shape[0]; h = n // 2
    w = np.minimum(np.arange(n), n - np.arange(n)) / h
    wx = w[None, :]; wy = w[:, None]
    b = np.roll(a, (h, h), (0, 1))
    m = np.clip(np.minimum(wx, wy) * 2.2, 0, 1)
    return a * m + b * (1 - m)
N = 1024
# grass
n1 = tileable(fbm(N, 7, 8)); n2 = tileable(fbm(N, 5, 32))
blades = rng.random((N, N)); blades = np.array(Image.fromarray((blades*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6)))/255.
g = 0.55*n1 + 0.25*n2 + 0.2*blades
base = np.array([62, 98, 40]); light = np.array([118, 150, 64]); dry = np.array([140, 128, 72])
col = base[None,None,:]*(1-g[...,None]) + light[None,None,:]*g[...,None]
dmask = np.clip((tileable(fbm(N,4,4))-0.62)*4,0,1)[...,None]
col = col*(1-dmask*0.6) + dry*dmask*0.6
Image.fromarray(np.clip(col,0,255).astype(np.uint8)).save(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tex/grass.png'))
# asphalt
a = 0.6*tileable(fbm(N,6,16)) + 0.4*rng.random((N,N))
col = (48 + 38*a)[...,None]*np.array([1,1,1.04])
Image.fromarray(np.clip(col,0,255).astype(np.uint8)).save(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tex/asphalt.png'))
# concrete
c = 0.7*tileable(fbm(N,6,8)) + 0.3*rng.random((N,N))
col = (150 + 50*c)[...,None]*np.array([1,0.99,0.96])
Image.fromarray(np.clip(col,0,255).astype(np.uint8)).save(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tex/concrete.png'))
# brick-ish facade with windows (for buildings)
W, H = 512, 1024
img = np.zeros((H, W, 3)) + np.array([176, 168, 156])
img += (tileable(fbm(1024,5,8))[:H,:W,None]-0.5)*30
for fy in range(8):
    for fx in range(4):
        x0, y0 = 40 + fx*118, 40 + fy*124
        img[y0:y0+80, x0:x0+70] = np.array([60, 80, 100]) + rng.random()*25
        img[y0:y0+80, x0+33:x0+37] = 90
Image.fromarray(np.clip(img,0,255).astype(np.uint8)).save(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tex/facade.png'))
# bark
b = tileable(fbm(N,6,6))
stretch = np.array(Image.fromarray((b*255).astype(np.uint8)).resize((N//8, N)).resize((N,N)))/255.
col = np.array([70,52,38])[None,None,:]*(0.6+0.8*stretch[...,None])
Image.fromarray(np.clip(col,0,255).astype(np.uint8)).save(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tex/bark.png'))
print('ok')
