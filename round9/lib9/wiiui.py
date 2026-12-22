"""Wii-console-flavoured UI for the round 9 shorts, drawn with cairo on kit.Vec: white rounded bubble panels with a
soft drop shadow and a glossy top, light-blue rims, a rounded typeface (M PLUS Rounded 1c, SIL OFL), dark grey ink.
Same call shapes as s9's overlays so a short can swap `s9.caption(...)` for `U.caption(v, ...)`. All original."""
import math
import numpy as np
import cairo
from kit import W, H

FONT = 'Rounded Mplus 1c'
INK = (58, 64, 76); SUB = (120, 128, 142); PANEL = (252, 253, 255); RIM = (64, 184, 240)
BLUE = (40, 160, 232); SKY = (110, 200, 250); ORA = (255, 140, 30); GRN = (70, 190, 70); RED = (240, 72, 80)
YEL = (250, 186, 20); PUR = (150, 100, 230); PINK = (245, 110, 170); WH = (255, 255, 255)

# YouTube Shorts covers the top (search, camera) and the bottom (title, channel, music) of a 1080x1920 frame, and the
# like/comment/share buttons sit down the right side of the lower half. Everything drawn here stays inside this box.
SAFE_TOP, SAFE_BOT, SAFE_R, BTN_Y = 270, 1430, 925, 900
CX = 495                     # centre for panels in the lower half: a little left of middle, clear of the buttons
TOP_Y, CAP_Y = 400, 1290     # default headline height and caption height
BAD = []                     # panels that broke the safe box (checked by the shorts' contact runs)
def _chk(x, y, w, h):
    e = 14; bad = y < SAFE_TOP - e or y + h > SAFE_BOT + e or x < 30 - e or x + w > W - 30 + e or (y + h > BTN_Y and x + w > SAFE_R + e)
    if bad: BAD.append((round(x), round(y), round(w), round(h)))

def ease_out_back(x):
    x = min(max(x, 0.0), 1.0); c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2
def fade(t, t0, d=0.2): return float(np.clip((t - t0) / d, 0, 1))
def window(t, t0, t1, d=0.18): return float(np.clip(min((t - t0) / d, (t1 - t) / d), 0, 1))

def _rgb(c): return [x / 255 for x in c[:3]]
def _font(v, size, w='ExtraBold'):
    fam = {'Black': FONT + ' Black', 'ExtraBold': FONT + ' ExtraBold', 'Bold': FONT, 'Medium': FONT + ' Medium'}[w]
    v.c.select_font_face(fam, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if w == 'Bold' else cairo.FONT_WEIGHT_NORMAL); v.c.set_font_size(size)
def tw(v, s, size, w='ExtraBold'): _font(v, size, w); return v.c.text_extents(s)[4]
def text(v, s, x, y, size, col=INK, a=1.0, w='ExtraBold', anchor='lt', outline=None, ow=0):
    if a <= 0: return 0
    c = v.c; _font(v, size, w); xa = c.text_extents(s)[4]; asc, desc = c.font_extents()[:2]
    if anchor[0] == 'm': x -= xa / 2
    elif anchor[0] == 'r': x -= xa
    y = y + asc if anchor[1] == 't' else y + (asc - desc) / 2 if anchor[1] == 'm' else y
    c.move_to(x, y)
    if outline is not None:
        c.text_path(s); c.set_source_rgba(*_rgb(outline), a); c.set_line_width(ow); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke_preserve()
        c.set_source_rgba(*_rgb(col), a); c.fill()
    else:
        c.set_source_rgba(*_rgb(col), a); c.show_text(s)
    return xa

def _path(c, x, y, w, h, r):
    r = min(r, h / 2, w / 2); c.new_sub_path()
    c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()

def panel(v, x, y, w, h, r=36, a=1.0, rim=RIM, fill=PANEL, rimw=6, gloss=True, shadow=True):
    """the bubble: drop shadow, white body, glossy top half, coloured rim."""
    if a <= 0: return
    c = v.c; m = c.get_matrix(); _chk(m.x0 + x * m.xx, m.y0 + y * m.yy, w * m.xx, h * m.yy) if a > 0.5 else None
    if shadow:
        for k, al in ((14, 0.06), (9, 0.08), (5, 0.10)):
            _path(c, x - k * 0.2, y + 10 + k * 0.4, w + k * 0.4, h + k * 0.2, r + k * 0.3); c.set_source_rgba(0.1, 0.2, 0.35, al * a); c.fill()
    _path(c, x, y, w, h, r); c.set_source_rgba(*_rgb(fill), 0.96 * a); c.fill()
    if gloss:
        g = cairo.LinearGradient(0, y, 0, y + h * 0.55); g.add_color_stop_rgba(0, 1, 1, 1, 0.9 * a); g.add_color_stop_rgba(1, 1, 1, 1, 0.0)
        g2 = cairo.LinearGradient(0, y + h * 0.5, 0, y + h); g2.add_color_stop_rgba(0, 0.86, 0.93, 1.0, 0.0); g2.add_color_stop_rgba(1, 0.86, 0.93, 1.0, 0.55 * a)
        _path(c, x, y, w, h, r); c.set_source(g2); c.fill()
        _path(c, x + 6, y + 5, w - 12, h * 0.5, r * 0.85); c.set_source(g); c.fill()
    if rimw:
        _path(c, x, y, w, h, r); c.set_source_rgba(*_rgb(rim), a); c.set_line_width(rimw); c.stroke()

def _wrap(v, words, size, maxw, w='ExtraBold'):
    lines, cur = [], []
    for tok in words:
        if cur and tw(v, ' '.join(cur + [tok]), size, w) > maxw: lines.append(cur); cur = [tok]
        else: cur.append(tok)
    if cur: lines.append(cur)
    if len(lines) == 2:
        al = lines[0] + lines[1]; best = None
        for k in range(1, len(al)):
            m = max(tw(v, ' '.join(al[:k]), size, w), tw(v, ' '.join(al[k:]), size, w))
            if m <= maxw and (best is None or m < best[0]): best = (m, k)
        if best: lines = [al[:best[1]], al[best[1]:]]
    return lines

UNITS = {'m', 'cm', 's', 'km', 'km/h', 'm/s', 'kg', 'x', '°', 'rpm', '%'}
def caption(v, s, t, t0, t1, y=None, size=54, hl=None, rim=RIM, maxw=740, cx=None):
    """speech-bubble caption that pops in; hl maps a word (lowercase, no punctuation) to a colour."""
    a = window(t, t0, t1, 0.16)
    if a <= 0: return
    y = CAP_Y if y is None else y; cx = (CX if y + 150 > BTN_Y else W / 2) if cx is None else cx
    hl = hl or {}; toks = []
    for tok in s.split():
        if toks and tok.strip('.,!?:').lower() in UNITS and any(ch.isdigit() for ch in toks[-1]): toks[-1] += '\u00a0' + tok
        else: toks.append(tok)
    lines = _wrap(v, toks, size, maxw)
    lh = size * 1.28; wmax = max(tw(v, ' '.join(l), size) for l in lines); pw = wmax + 2 * size * 0.9; ph = lh * len(lines) + size * 0.95
    sc = ease_out_back(fade(t, t0, 0.22)) if t < t1 - 0.2 else 1.0
    c = v.c; c.save(); c.translate(cx, y); c.scale(sc, sc); c.translate(-cx, -y)
    x0 = cx - pw / 2; y0 = y - ph / 2
    panel(v, x0, y0, pw, ph, r=min(44, ph / 2), a=a, rim=rim)
    sp = tw(v, ' ', size)
    for li, line in enumerate(lines):
        lw = tw(v, ' '.join(line), size); x = cx - lw / 2; yy = y0 + size * 0.42 + li * lh
        for wd in line:
            key = wd.replace('\u00a0', ' ').strip('.,!?:').lower()
            col = hl.get(key, hl.get(key.split(' ')[0], INK))
            x += text(v, wd.replace('\u00a0', ' '), x, yy, size, col, a) + sp
    c.restore()

def title(v, l1, l2, a, y=TOP_Y, col=BLUE, size=108):
    """big bubbly headline: white letters, thick coloured outline, soft shadow; optional sub line in a pill."""
    if a <= 0: return
    sc = ease_out_back(min(1.0, a * 1.0)); c = v.c; c.save(); c.translate(W / 2, y); c.scale(sc, sc); c.translate(-W / 2, -y)
    text(v, l1, W / 2 + 4, y + 8, size, (20, 40, 80), 0.25 * a, 'Black', anchor='mm', outline=(20, 40, 80), ow=size * 0.26)
    text(v, l1, W / 2, y, size, WH, a, 'Black', anchor='mm', outline=col, ow=size * 0.22)
    c.restore()
    if l2: pill(v, l2, W / 2, y + size * 0.95, col, a, size=40)

def pill(v, s, cx, cy, col=BLUE, a=1.0, size=42, fg=None, fill=PANEL):
    if a <= 0: return
    w = tw(v, s, size) + size * 1.5; h = size * 1.7
    panel(v, cx - w / 2, cy - h / 2, w, h, r=h / 2, a=a, rim=col, rimw=5)
    text(v, s, cx, cy + 2, size, fg or col, a, 'ExtraBold', anchor='mm')

def badge(v, s, cx, cy, col=ORA, a=1.0, size=44):
    """solid coloured pill with white text, for alerts."""
    if a <= 0: return
    w = tw(v, s, size, 'Black') + size * 1.4; h = size * 1.7
    panel(v, cx - w / 2, cy - h / 2, w, h, r=h / 2, a=a, rim=WH, fill=col, rimw=6, gloss=True)
    text(v, s, cx, cy + 2, size, WH, a, 'Black', anchor='mm')

def gauge(v, cx, cy, r, val, lo, hi, label, txt, col=BLUE, a=1.0, warn=None):
    """round bubble dial: thick ring track, coloured progress, value in the middle."""
    if a <= 0: return
    R0 = r + 34; panel(v, cx - R0, cy - R0, 2 * R0, 2 * R0, r=R0, a=a, rimw=6)
    c = v.c; a0, a1 = math.pi * 0.75, math.pi * 2.25
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.new_sub_path(); c.arc(cx, cy, r, a0, a1); c.set_source_rgba(0.88, 0.91, 0.95, a); c.set_line_width(22); c.stroke()
    f = float(np.clip((val - lo) / (hi - lo), 0, 1)); cc = RED if (warn is not None and warn(val)) else col
    if f > 0.005:
        c.new_sub_path(); c.arc(cx, cy, r, a0, a0 + (a1 - a0) * f); c.set_source_rgba(*_rgb(cc), a); c.set_line_width(22); c.stroke()
        ex, ey = cx + r * math.cos(a0 + (a1 - a0) * f), cy + r * math.sin(a0 + (a1 - a0) * f)
        c.new_sub_path(); c.arc(ex, ey, 7, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, 0.9 * a); c.fill()
    text(v, txt, cx, cy - 4, int(r * 0.46), INK, a, 'Black', anchor='mm')
    text(v, label, cx, cy + r * 0.52, int(r * 0.2), SUB, a, 'ExtraBold', anchor='mm')

def bar(v, x, y, w, h, f, col=BLUE, a=1.0, label='', txt=''):
    """a labelled progress bar on its own bubble panel; (x, y, w, h) is the track."""
    if a <= 0: return
    panel(v, x - 26, y - 70, w + 52, h + 96, r=36, a=a)
    if label: text(v, label, x + 4, y - 56, 32, SUB, a, 'ExtraBold')
    if txt: text(v, txt, x + w - 4, y - 60, 38, col, a, 'Black', anchor='rt')
    c = v.c; f = float(np.clip(f, 0, 1))
    _path(c, x, y, w, h, h / 2); c.set_source_rgba(0.88, 0.91, 0.95, a); c.fill()
    if f > 0.01:
        _path(c, x, y, max(h, w * f), h, h / 2); c.set_source_rgba(*_rgb(col), a); c.fill()
        _path(c, x + 8, y + 6, max(h, w * f) - 16, h * 0.35, h * 0.2); c.set_source_rgba(1, 1, 1, 0.35 * a); c.fill()

def chart(v, x, y, w, h, tt, yy, t_now, col=BLUE, a=1.0, lo=None, hi=None, label='', fmt='{:.0f}', unit_='', marks=()):
    if a <= 0: return
    panel(v, x - 28, y - 70, w + 56, h + 104, r=34, a=a)
    if label: text(v, label, x, y - 56, 30, SUB, a, 'ExtraBold')
    tt = np.asarray(tt, float); yy = np.asarray(yy, float); t0, t1 = tt[0], tt[-1]
    lo = np.nanmin(yy) if lo is None else lo; hi = np.nanmax(yy) if hi is None else hi
    def P(t_, y_): return (x + (t_ - t0) / (t1 - t0 + 1e-9) * w, y + h - (y_ - lo) / (hi - lo + 1e-9) * h)
    c = v.c
    for k in range(1, 4):
        yy_ = y + h * k / 4; c.move_to(x, yy_); c.line_to(x + w, yy_); c.set_source_rgba(0.85, 0.89, 0.94, a); c.set_line_width(2); c.stroke()
    for mt, mc, ml in marks:
        if t0 <= mt <= t_now:
            px = P(mt, lo)[0]; c.move_to(px, y); c.line_to(px, y + h); c.set_source_rgba(*_rgb(mc), 0.8 * a); c.set_line_width(4); c.set_dash([10, 8]); c.stroke(); c.set_dash([])
            if ml: text(v, ml, px + 10, y + 4, 24, mc, a, 'ExtraBold')
    m = (tt <= t_now)
    if m.sum() > 1:
        pts = [P(a_, b_) for a_, b_ in zip(tt[m], np.clip(yy[m], lo, hi))]
        c.move_to(*pts[0]); [c.line_to(*p) for p in pts[1:]]; c.line_to(pts[-1][0], y + h); c.line_to(pts[0][0], y + h); c.close_path()
        c.set_source_rgba(*_rgb(col), 0.16 * a); c.fill()
        c.move_to(*pts[0]); [c.line_to(*p) for p in pts[1:]]; c.set_source_rgba(*_rgb(col), a); c.set_line_width(8); c.stroke()
        c.new_sub_path(); c.arc(*pts[-1], 12, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, a); c.fill_preserve(); c.set_source_rgba(*_rgb(col), a); c.set_line_width(5); c.stroke()
        s = fmt.format(yy[m][-1]) + unit_; right = pts[-1][0] > x + w - 140
        text(v, s, pts[-1][0] + (-18 if right else 18), pts[-1][1] - 44, 36, col, a, 'Black', anchor='rt' if right else 'lt')

def tag(v, u, s, col=BLUE, a=1.0, up=150, size=34):
    if a <= 0: return
    w = tw(v, s, size) + 48; h = size + 30; y = min(max(u[1] - up, SAFE_TOP), SAFE_BOT - h)
    x = min(max(u[0] - w / 2, 40), (SAFE_R if y + h > BTN_Y else W - 40) - w)
    if not (SAFE_TOP <= u[1] <= SAFE_BOT + 40): return
    c = v.c; c.move_to(u[0] - 14, y + h - 2); c.line_to(u[0], u[1] - 18); c.line_to(u[0] + 14, y + h - 2); c.close_path(); c.set_source_rgba(*_rgb(col), a); c.fill()
    panel(v, x, y, w, h, r=h / 2, a=a, rim=col, rimw=5)
    text(v, s, x + w / 2, y + h / 2 + 1, size, col, a, 'ExtraBold', anchor='mm')

def code_card(v, lines, x=70, y=250, a=1.0, size=30, hl=None, title=None):
    if a <= 0: return
    c = v.c; c.select_font_face('DejaVu Sans Mono', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(size)
    w = max(c.text_extents(l)[4] for l in lines) + 80
    if title: w = max(w, tw(v, title, 28, 'ExtraBold') + 80); c.select_font_face('DejaVu Sans Mono', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(size)
    lh = int(size * 1.45); h = len(lines) * lh + 60 + (56 if title else 0)
    panel(v, x, y, w, h, r=32, a=a)
    yy = y + 30
    if title: text(v, title, x + 40, yy, 28, BLUE, a, 'ExtraBold'); yy += 56
    for k, l in enumerate(lines):
        col = (hl or {}).get(k, INK); c.select_font_face('DejaVu Sans Mono', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(size)
        c.move_to(x + 40, yy + size); c.set_source_rgba(*_rgb(col), a); c.show_text(l); yy += lh

def credit(v, lines, a, y=None, head='CREDITS'):
    """credit panel; y is its top, default: just above the end card."""
    if a <= 0: return
    h = 100 + sum(int(s * 1.4) for _, s, _ in lines)
    y = (1220 - h - 40) if y is None else y
    x0, x1 = 60, SAFE_R; panel(v, x0, y, x1 - x0, h, r=40, a=a)
    badge(v, head, x0 + 40 + tw(v, head, 30, 'Black') / 2 + 30, y + 28, BLUE, a, size=30)
    yy = y + 64
    for s, sz, col in lines: text(v, s, (x0 + x1) / 2, yy, sz, col, a, 'ExtraBold', anchor='mt'); yy += int(sz * 1.4)

def endcard(v, a, l1='Code: github.com/YoussGm3o8/drone-shorts-lab', l2='Real ArduPilot SITL flight.'):
    if a <= 0: return
    x0, x1, y0 = 60, SAFE_R, 1240; cx = (x0 + x1) / 2
    panel(v, x0, y0, x1 - x0, 170, r=44, a=a)
    sz = 31
    while tw(v, l1, sz) > x1 - x0 - 60 and sz > 22: sz -= 1
    text(v, l1, cx, y0 + 56, sz, BLUE, a, 'ExtraBold', anchor='mm')
    sz2 = 28
    while tw(v, l2, sz2, 'Bold') > x1 - x0 - 60 and sz2 > 20: sz2 -= 1
    text(v, l2, cx, y0 + 116, sz2, SUB, a, 'Bold', anchor='mm')

def avoid_y(vy, y_pref, y_alt, half=200):
    """keep a panel off the vehicle: use y_alt when the vehicle's screen height vy is inside the preferred band."""
    return y_alt if (vy is not None and abs(vy - y_pref) < half) else y_pref

def report(tag=''):
    """print panels that broke the Shorts safe box since the last call."""
    import collections
    if BAD:
        c = collections.Counter((b[1] // 40 * 40, b[3]) for b in BAD)
        print(f'SAFE AREA {tag}: {len(BAD)} panel draws outside the box, e.g.', BAD[:6])
    else: print(f'SAFE AREA {tag}: ok')
    BAD.clear()
