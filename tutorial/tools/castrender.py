#!/usr/bin/env python3
"""Render an asciicast (from castrec.py) to a 1920x1080 30 fps mp4 of a terminal window.
Long command waits are sped up; a badge shows the speed and the real elapsed time.
Usage: castrender.py in.cast out.mp4 [--maxwait 5] [--title "pilot@ubuntu: ~"] [--tail 1.5]
Also writes out.mp4.json with the output-time of each command mark (for captions)."""
import json, sys, subprocess, argparse, math
import pyte
from PIL import Image, ImageDraw, ImageFont
ap = argparse.ArgumentParser(); ap.add_argument("cast"); ap.add_argument("out")
ap.add_argument("--maxwait", type=float, default=5.0); ap.add_argument("--title", default="pilot@ubuntu: ~")
ap.add_argument("--tail", type=float, default=1.5); ap.add_argument("--fps", type=int, default=30)
ap.add_argument("--W", type=int, default=1920); ap.add_argument("--H", type=int, default=1080)
ap.add_argument("--win", default="80,50,1760,890")
a = ap.parse_args()
lines = open(a.cast).read().splitlines(); hdr = json.loads(lines[0]); ev = [json.loads(l) for l in lines[1:]]
cols, rows = hdr["width"], hdr["height"]
outs = [(t, d) for t, k, d in ev if k == "o"]; marks = [(t, d) for t, k, d in ev if k == "m"]
end_t = max([t for t, _ in outs] + [t for t, _ in marks]) + a.tail
# segments: list of (cast_start, cast_end, speed)
segs = []; cur = 0.0; pend = None
for t, m in marks:
    if m == "enter": pend = t
    elif m == "done" and pend is not None:
        D = t - pend
        if D > a.maxwait + 1:
            if pend > cur: segs.append((cur, pend, 1.0))
            segs.append((pend, t, D / a.maxwait)); cur = t
        pend = None
if end_t > cur: segs.append((cur, end_t, 1.0))
seg_out = []; o = 0.0
for s, e, sp in segs: seg_out.append((o, o + (e - s) / sp, s, e, sp)); o += (e - s) / sp
total_out = o
def c_of(to):
    for os_, oe, s, e, sp in seg_out:
        if to <= oe: return s + (to - os_) * sp, sp, (s, e)
    return end_t, 1.0, None
def o_of(tc):
    for os_, oe, s, e, sp in seg_out:
        if tc <= e: return os_ + (tc - s) / sp
    return total_out
json.dump({"duration": total_out, "marks": [[o_of(t), m] for t, m in marks]}, open(a.out + ".json", "w"), indent=0)
# drawing
W, H = a.W, a.H; wx, wy, ww, wh = map(int, a.win.split(","))
bar = 46; pad = 26
fs = 40
while True:
    f = ImageFont.truetype("/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Regular.ttf", fs)
    cw = f.getlength("M"); ch = int(fs * 1.28)
    if cw * cols <= ww - 2 * pad and ch * rows <= wh - bar - 2 * pad: break
    fs -= 1
fb = ImageFont.truetype("/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Bold.ttf", fs)
ui = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-SemiBold.otf", 22)
uib = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Bold.otf", 30)
PAL = {"black": (40, 42, 54), "red": (255, 92, 87), "green": (90, 247, 142), "brown": (243, 249, 157), "yellow": (243, 249, 157),
       "blue": (87, 199, 255), "magenta": (255, 106, 193), "cyan": (154, 237, 254), "white": (225, 228, 232), "default": (225, 228, 232)}
BRIGHT = {"black": (104, 104, 104), "red": (255, 110, 103), "green": (95, 250, 104), "brown": (255, 252, 103), "yellow": (255, 252, 103),
          "blue": (104, 178, 255), "magenta": (255, 119, 255), "cyan": (96, 253, 255), "white": (255, 255, 255)}
BG = (22, 24, 30)
def col(c, bold=False, fg=True):
    if c == "default": return PAL["white"] if fg else BG
    if c in PAL: return (BRIGHT.get(c, PAL[c]) if bold and fg else PAL[c])
    if c.startswith("bright"):
        return BRIGHT.get(c[6:], PAL["white"])
    try: return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
    except Exception: return PAL["white"]
base = Image.new("RGB", (W, H)); bd = ImageDraw.Draw(base)
for y in range(H):
    k = y / H; bd.line([(0, y), (W, y)], fill=(int(28 + 14 * k), int(30 + 10 * k), int(44 + 20 * k)))
sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle([wx + 6, wy + 14, wx + ww + 6, wy + wh + 14], 18, fill=(0, 0, 0, 120))
base.paste(sh, (0, 0), sh)
bd.rounded_rectangle([wx, wy, wx + ww, wy + wh], 16, fill=BG)
bd.rounded_rectangle([wx, wy, wx + ww, wy + bar + 16], 16, fill=(44, 47, 56)); bd.rectangle([wx, wy + bar, wx + ww, wy + bar + 16], fill=BG)
for i, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
    bd.ellipse([wx + 22 + i * 30, wy + 15, wx + 38 + i * 30, wy + 31], fill=c)
tw = ui.getlength(a.title); bd.text((wx + ww / 2 - tw / 2, wy + 11), a.title, font=ui, fill=(180, 184, 194))
tx0 = wx + pad; ty0 = wy + bar + pad
screen = pyte.Screen(cols, rows); stream = pyte.Stream(screen)
ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(a.fps), "-i", "-",
                       "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", a.out], stdin=subprocess.PIPE)
ei = 0; last_key = None; last_bytes = None
nframes = int(math.ceil(total_out * a.fps))
def fmt(s):
    s = int(s); return f"{s // 60}:{s % 60:02d}"
for fi in range(nframes):
    to = fi / a.fps; tc, sp, seg = c_of(to)
    dirty = False
    while ei < len(outs) and outs[ei][0] <= tc:
        stream.feed(outs[ei][1]); ei += 1; dirty = True
    blink = (int(to * 2) % 2 == 0) or sp > 1
    key = (ei, blink, round(sp, 1), int(tc) if sp > 1 else 0)
    if key == last_key: ff.stdin.write(last_bytes); continue
    img = base.copy(); d = ImageDraw.Draw(img)
    for y in range(rows):
        line = screen.buffer[y]; x = 0
        while x < cols:
            c0 = line[x]; st = (c0.fg, c0.bg, c0.bold, c0.reverse); run = c0.data; x2 = x + 1
            while x2 < cols and (line[x2].fg, line[x2].bg, line[x2].bold, line[x2].reverse) == st: run += line[x2].data; x2 += 1
            fg = col(c0.fg, c0.bold); bg = col(c0.bg, fg=False)
            if c0.reverse: fg, bg = bg if bg != BG else (22, 24, 30), fg
            px = tx0 + x * cw; py = ty0 + y * ch
            if bg != BG: d.rectangle([px, py, tx0 + x2 * cw, py + ch], fill=bg)
            if run.strip(): d.text((px, py + 3), run, font=fb if c0.bold else f, fill=fg)
            x = x2
    if blink and not screen.cursor.hidden:
        cx, cy = screen.cursor.x, screen.cursor.y
        d.rectangle([tx0 + cx * cw, ty0 + cy * ch + 2, tx0 + cx * cw + cw - 1, ty0 + cy * ch + ch - 2], fill=(225, 228, 232))
    if sp > 1 and seg:
        txt = f"\u25b6\u25b6 {sp:.0f}x   real time {fmt(tc - seg[0])}"
        bw = uib.getlength(txt) + 40
        d.rounded_rectangle([wx + ww - bw - 20, wy + bar + 14, wx + ww - 20, wy + bar + 66], 12, fill=(255, 140, 40))
        d.text((wx + ww - bw, wy + bar + 22), txt, font=uib, fill=(20, 20, 24))
    last_bytes = img.tobytes(); last_key = key; ff.stdin.write(last_bytes)
ff.stdin.close(); ff.wait(); print("wrote", a.out, round(total_out, 1), "s")
