import sys, os, json
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); sys.path.insert(0, os.path.join(ROOT, 'lib'))
from PIL import Image, ImageDraw
import comp as C

def raw(render, i):
    fr = json.load(open(f'{ROOT}/renders/{render}/done.json'))
    return Image.open(fr[i]).convert('RGB')

def sheet(render, idx, out, cols=6):
    ims = [raw(render, i).resize((216, 384)) for i in idx]
    rows = (len(ims) + cols - 1) // cols
    S = Image.new('RGB', (216 * cols, 384 * rows)); d = ImageDraw.Draw(S)
    for k, (im, i) in enumerate(zip(ims, idx)):
        S.paste(im, ((k % cols) * 216, (k // cols) * 384)); d.text(((k % cols) * 216 + 6, (k // cols) * 384 + 6), str(i), fill=(255, 0, 0))
    S.save(out, quality=80)

def big(img, text, y, col, size=150, maxw=980):
    d = ImageDraw.Draw(img)
    while True:
        f = C.font(size, 'Black') if False else C.font(size, 'ExtraBold')
        w = d.textlength(text, font=f)
        if w <= maxw or size < 60: break
        size -= 6
    d.text((C.W / 2, y), text, font=f, fill=col, anchor='mm', stroke_width=max(8, size // 12), stroke_fill=(0, 0, 0))

def make(img, l1, l2, out, y1=650, y2=800, c2=C.RED):
    img = img.convert('RGBA'); C.badge(img)
    big(img, l1, y1, C.WHT); big(img, l2, y2, c2)
    img.convert('RGB').save(out, quality=92)
