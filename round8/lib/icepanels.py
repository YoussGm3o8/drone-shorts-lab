"""2D explainers for the Ice-Dart short: (A) servo squeezes the friction disks, (B) 5 m/s drop, plain spring vs friction
hip, (C) forces on a 60 degree face with and without reverse thrust. Physics here is my own simple model built from the
team's published numbers (2.65 kg, 38 disks) and the gear behaviour described to me; it is labelled as such on screen."""
import math
import numpy as np

G = 9.81; M = 2.65; S = 0.127; V0 = 5.0           # mass, leg stroke (m), drop speed (m/s)
ICE = (120, 210, 255); RED = (255, 92, 80); WH = (255, 255, 255); AMB = (255, 196, 70); GRY = (150, 158, 172)
STEEL = (205, 210, 220); BRONZE = (214, 140, 62); HEAT = (255, 120, 40); BLUE = (110, 200, 255); GRN = (120, 230, 150)

# ---------------- (B) 1D drop model ----------------
def drop_sim(kind, T=1.3, dt=1e-4):
    """body height above the ground-contact height (m) and energy split, for a vertical drop at V0.
    spring: linear spring sized to use the full stroke, 10% loss per cycle.
    washer: constant friction force sized to stop in the stroke; static friction then holds; weak reset spring."""
    k_sp = M * V0 ** 2 / S ** 2
    F_fr = M * G + 0.5 * M * V0 ** 2 / S
    x, v = 0.0, -V0                                  # x: body height relative to touchdown (feet just touching at x=0)
    out = []; heat = 0.0; stuck = False
    n = int(T / dt)
    for i in range(n):
        if kind == 'spring':
            if x < 0:
                f = -k_sp * x - 2 * 0.035 * math.sqrt(k_sp * M) * v
                heat += 2 * 0.035 * math.sqrt(k_sp * M) * v * v * dt
            else: f = 0.0
            a = f / M - G
        else:
            if x < 0 and not stuck:
                f = F_fr if v < 0 else 0.0
                a = f / M - G
                if v + a * dt >= 0: v = 0.0; a = 0.0; stuck = True
                heat += F_fr * (-v) * dt
            elif stuck: a = 0.0; v = 0.0
            else: a = -G
        v += a * dt; x += v * dt
        if kind == 'washer' and x < -S: x = -S
        if i % 33 == 0:
            ke = 0.5 * M * v * v; pe_sp = 0.5 * k_sp * x * x if (kind == 'spring' and x < 0) else 0.0
            out.append((i * dt, x, v, ke, pe_sp, heat))
    return np.array(out)

SP, WA = drop_sim('spring'), drop_sim('washer')
E0 = 0.5 * M * V0 ** 2

def _at(tab, t):
    i = np.clip(np.searchsorted(tab[:, 0], t), 0, len(tab) - 1); return tab[i]

# ---------------- drawing helpers ----------------
def panel(v, a, y0=150, h=1420, title=None, sub=None):
    v.rrect(40, y0, 1000, h, 34, (9, 12, 20), 0.95 * a)
    if title: v.text(title, 90, y0 + 44, 46, AMB, a, 'Black')
    if sub: v.text(sub, 90, y0 + 106, 30, GRY, a, 'Bold')

def disk_stack(v, cx, cy, squeeze, a, heat=0.0, n=19, w=300, h_disk=300):
    """side view of the stack: tall thin rectangles alternating steel/bronze; squeeze 0..1 closes the gaps."""
    gap = 11 * (1 - squeeze) + 2; th = 14
    tot = n * th + (n - 1) * gap; x = cx - tot / 2
    for k in range(n):
        col = STEEL if k % 2 == 0 else BRONZE
        hh = h_disk if k % 2 == 0 else h_disk * 0.86
        if heat > 0:
            col = tuple(int(c * (1 - 0.55 * heat) + hc * 0.55 * heat) for c, hc in zip(col, HEAT))
        v.rrect(x, cy - hh / 2, th, hh, 3, col, a)
        x += th + gap
    return cx - tot / 2, cx + tot / 2

def servo(v, x, y, ang, a):
    """servo body with a horn at angle ang (rad, 0 = straight down)."""
    v.rrect(x - 60, y - 40, 120, 80, 12, (30, 70, 190), a)
    v.text('SERVO', x, y, 24, WH, a, 'Black', anchor='mm')
    hx, hy = x + 70, y
    ex, ey = hx + 90 * math.sin(ang), hy + 90 * math.cos(ang)
    v.line([(hx, hy), (ex, ey)], (240, 240, 240), 14, a)
    v.circle((hx, hy), 12, (240, 240, 240), a, fill=True)
    return ex, ey

def heat_glow(v, cx, cy, r, k, a):
    for j in range(6):
        rr = r * (1 + 0.35 * j); v.circle((cx, cy), rr, HEAT, a * k * 0.12 * (1 - j / 6), fill=True)

# ---------------- (A) squeeze -> friction torque ----------------
def panel_squeeze(v, tl, a):
    """tl: seconds into the shot (about 7.2 s)."""
    panel(v, a, title='HOW THE HIP MAKES FRICTION', sub='One leg pivot, seen from the side')
    sq = float(np.clip((tl - 0.6) / 1.4, 0, 1)); sq = sq * sq * (3 - 2 * sq)
    # servo + pushrod pressing a plate onto the stack
    cy = 680
    left, right = disk_stack(v, 620, cy, sq, a)
    ang = math.radians(-40 + 40 * sq)
    ex, ey = servo(v, 170, cy - 300, ang, a)
    px = left - 18 - 10 * (1 - sq)
    v.line([(ex, ey), (px - 8, cy - 140)], (200, 200, 205), 9, a)
    v.rrect(px - 16, cy - 170, 24, 340, 6, (170, 175, 185), a)                    # pressure plate
    v.rrect(right + 6, cy - 170, 24, 340, 6, (170, 175, 185), a)                  # fixed end plate
    v.line([(px - 30, cy), (right + 50, cy)], (90, 95, 105), 6, a)                # clamp bolt / hinge axis
    if sq > 0.05:
        L = 40 + 140 * sq
        v.arrow((px - 30 - L, cy + 210), (px - 30, cy + 210), AMB, w=12, head=32, a=a)
        v.arrow((right + 60 + L, cy + 210), (right + 60, cy + 210), AMB, w=12, head=32, a=a)
        v.text('squeeze N', 620, cy + 250, 38, AMB, a, 'ExtraBold', anchor='mt')
    v.text('38 disks, steel and bronze.', 90, cy + 320, 32, WH, a * fade(tl, 1.8), 'ExtraBold')
    v.text('Every other one turns with the leg.', 90, cy + 365, 32, WH, a * fade(tl, 1.8), 'ExtraBold')
    # formula
    fa = fade(tl, 2.6)
    v.rrect(90, 1040, 900, 150, 24, (20, 24, 36), 0.95 * a * fa)
    v.text('T = μ · N · r · 37', 540, 1115, 64, WH, a * fa, 'Black', anchor='mm')
    v.text('friction torque = grip × squeeze × radius × rubbing faces', 540, 1220, 26, GRY, a * fa, 'Bold', anchor='mm')
    # heavier drone -> more squeeze
    fb = fade(tl, 4.0)
    if fb > 0:
        ph = float(np.clip((tl - 4.2) / 2.0, 0, 1))
        mass = 2.0 + 1.5 * (0.5 - 0.5 * math.cos(ph * math.pi * 2))
        v.text('Set the squeeze for the drone\'s weight', 90, 1270, 36, ICE, a * fb, 'ExtraBold')
        x0, x1, yb = 120, 960, 1380
        v.line([(x0, yb), (x1, yb)], (60, 66, 80), 14, a * fb)
        f = (mass - 2.0) / 1.5; xm = x0 + (x1 - x0) * f
        v.line([(x0, yb), (xm, yb)], ICE, 14, a * fb)
        v.circle((xm, yb), 20, WH, a * fb, fill=True)
        v.text(f'{mass:.2f} kg', xm, yb - 40, 32, WH, a * fb, 'ExtraBold', anchor='mb')
        Nrel = mass / 2.65
        v.text(f'servo squeeze ×{Nrel:.2f}', 540, 1460, 40, AMB, a * fb, 'Black', anchor='mm')
        v.text('Ice-Dart frame: 2.65 kg', 540, 1520, 26, GRY, a * fb, 'Bold', anchor='mm')

def fade(t, t0, d=0.3): return float(np.clip((t - t0) / d, 0, 1))

# ---------------- (B) drop test ----------------
def pill(v, s_, x, y, size, col, a, anchor='lm'):
    w = v.text_w(s_, size, 'ExtraBold') + 28; h = size * 1.5
    x0 = x - (w / 2 if anchor[0] == 'm' else (w if anchor[0] == 'r' else 0))
    v.rrect(x0, y - h / 2, w, h, h / 2, (12, 15, 24), 0.88 * a)
    v.text(s_, x0 + 14, y, size, col, a, 'ExtraBold', anchor='lm')

FLY = 290.0; CMP = 85.0 / S     # px per metre in the air, exaggerated px per metre of leg stroke
def _rig(v, cx, ground, x, a, label, col, heat, hipcol):
    leg_h = 130.0
    by = ground - leg_h - (x * FLY if x >= 0 else x * CMP)
    v.rrect(cx - 120, by - 44, 240, 50, 18, (235, 238, 245), a)
    v.line([(cx - 165, by - 52), (cx + 165, by - 52)], (60, 64, 76), 7, a)
    for sgn in (-1, 1):
        hip = (cx + sgn * 75, by + 4)
        reach = 160.0
        dy = (ground - hip[1]) if x < 0 else leg_h - 4
        dx = math.sqrt(max(reach ** 2 - min(dy, reach - 1) ** 2, 0)); foot = (hip[0] + sgn * dx, hip[1] + dy)
        v.line([hip, foot], (120, 128, 145), 14, a)
        if heat > 0.02: heat_glow(v, hip[0], hip[1], 22, heat, a)
        v.circle(hip, 18, hipcol, a, fill=True)
    v.text(label, cx, ground + 30, 36, col, a, 'ExtraBold', anchor='mt')

def panel_drop(v, tl, a, slow=0.25, t_lead=0.1):
    panel(v, a, title='SAME DROP, TWO HIPS', sub=f'{M} kg hitting at {V0:.0f} m/s, slowed down 4x. My model.')
    t = tl * slow - t_lead            # sim time, 0 = touchdown
    ground = 820
    v.line([(70, ground), (1010, ground)], (180, 220, 255), 6, a)
    def h(tab):
        return (-V0 * t) if t < 0 else _at(tab, t)[1]
    hw = float(np.clip(_at(WA, t)[5] / E0, 0, 1)) if t > 0 else 0.0
    glow = hw * float(np.clip(1 - (t - 0.4) / 1.0, 0.3, 1)) if t > 0 else 0.0
    _rig(v, 290, ground, h(SP), a, 'Plain spring', RED, 0, (190, 195, 205))
    _rig(v, 790, ground, h(WA), a, 'Friction disks', AMB, glow, BRONZE)
    if t > 0.22: pill(v, 'gives it back: bounces', 290, 935, 28, RED, a * fade(t, 0.22, 0.05), 'mm')
    if t > 0.06: pill(v, 'turns it into heat: stops', 790, 935, 28, AMB, a * fade(t, 0.06, 0.05), 'mm')
    # height graph
    gx0, gx1, gy0, gy1 = 110, 970, 1035, 1255; T = 1.3
    v.text('body height over time', gx0, gy0 - 30, 26, GRY, a, 'Bold')
    zero = gy1 - 60; kpx = (zero - gy0) / 1.05
    v.line([(gx0, zero), (gx1, zero)], (60, 66, 80), 3, a)
    for tab, col in ((SP, RED), (WA, AMB)):
        m = tab[:, 0] <= t
        if m.sum() > 1:
            v.line([(gx0 + (gx1 - gx0) * tt / T, zero - max(hh, -0.15) * kpx) for tt, hh in zip(tab[m, 0], tab[m, 1])], col, 6, a)
    # energy bars
    by0 = 1300
    v.text('where the impact energy goes', 110, by0, 28, GRY, a, 'Bold')
    for row, (tab, name, col) in enumerate(((SP, 'spring', RED), (WA, 'disks', AMB))):
        r = _at(tab, t) if t > 0 else np.array([0, -V0 * t, -V0, E0, 0, 0])
        pe = M * G * (r[1] + S); mo = r[3] + pe
        tot = mo + r[4] + r[5]; y = by0 + 50 + row * 80
        v.text(name, 110, y + 22, 30, col, a, 'ExtraBold', anchor='lm')
        x = 250; wfull = 720
        for val, c in ((mo, (235, 238, 245)), (r[4], BLUE), (r[5], HEAT)):
            w = wfull * val / max(tot, 1e-6)
            if w > 1: v.rrect(x, y, w, 44, 8, c, a)
            x += w
    yl = by0 + 225
    v.circle((260, yl), 10, (235, 238, 245), a, fill=True); v.text('speed + height', 280, yl, 26, (235, 238, 245), a, 'Bold', anchor='lm')
    v.circle((520, yl), 10, BLUE, a, fill=True); v.text('in the spring', 540, yl, 26, BLUE, a, 'Bold', anchor='lm')
    v.circle((760, yl), 10, HEAT, a, fill=True); v.text('heat', 780, yl, 26, HEAT, a, 'Bold', anchor='lm')

# ---------------- (C) the 60 degree face ----------------
def panel_slope(v, tl, a):
    panel(v, a, title='WHY IT DOESN\'T SLIDE', sub='Forces on a 60° face, 2.65 kg Ice-Dart frame. Push: my model.')
    th = math.radians(60)
    o = np.array([300.0, 1540.0]); L = 1180
    up = np.array([math.cos(th), -math.sin(th)]); nrm = np.array([-math.sin(th), -math.cos(th)])
    top = o + up * L
    v.c.save(); v.c.move_to(*o); v.c.line_to(*top); v.c.line_to(top[0], o[1]); v.c.close_path()
    v.rgba((196, 228, 248), 0.92 * a); v.c.fill(); v.c.restore()
    v.line([tuple(o), tuple(top)], WH, 7, a)
    v.text('60°', o[0] + 120, o[1] - 70, 46, (40, 60, 80), a, 'Black')
    c = o + up * L * 0.42 + nrm * 95
    v.c.save(); v.c.translate(*c); v.c.rotate(-th)
    v.rrect(-150, -40, 300, 64, 22, (40, 44, 54), a); v.rrect(-210, -56, 420, 12, 6, (90, 95, 110), a)
    for sx in (-1, 1):
        v.line([(sx * 85, 20), (sx * 120, 92)], (25, 27, 34), 13, a)
        v.line([(sx * 120, 92), (sx * 120 + 10, 112)], STEEL, 5, a)
    v.c.restore()
    cg = c; sc = 12.0
    W_ = M * G; Wt = W_ * math.sin(th); Wn = W_ * math.cos(th)
    s1 = fade(tl, 0.5); s2 = fade(tl, 1.4); s3 = fade(tl, 3.4); s4 = fade(tl, 5.2)
    v.arrow(tuple(cg), tuple(cg + np.array([0, W_ * sc])), WH, w=11, head=32, a=a * s1)
    pill(v, f'weight {W_:.0f} N', cg[0] + 30, cg[1] + W_ * sc * 0.75, 28, WH, a * s1)
    v.arrow(tuple(cg), tuple(cg - up * Wt * sc), RED, w=11, head=32, a=a * s2)
    tip = cg - up * Wt * sc
    pill(v, f'down the face {Wt:.1f} N', tip[0] - 20, tip[1] + 50, 28, RED, a * s2, 'mm')
    R_ = 22.0; Nn = Wn + R_ * s3
    if s3 > 0:
        st = cg + nrm * 330
        v.arrow(tuple(st), tuple(st - nrm * 200), BLUE, w=14, head=38, a=a * s3)
        pill(v, f'reverse thrust {R_:.0f} N', st[0] + 10, st[1] - 40, 30, BLUE, a * s3)
    need = Wt / Nn
    v.text('grip needed to stay put', 90, 300, 32, GRY, a * s2, 'Bold')
    v.text(f'{need:.2f}', 90, 345, 120, RED if need > 1 else AMB, a * s2, 'Black')
    if s3 > 0: v.text('more push, more grip', 90, 500, 30, BLUE, a * s3, 'ExtraBold')
    v.text('bare ice gives about 0.1', 470, 400, 32, ICE, a * fade(tl, 2.3), 'ExtraBold')
    if s4 > 0:
        v.rrect(90, 1300 - 640, 560, 210, 24, (14, 18, 28), 0.95 * a * s4)
        v.text('So the steel spines', 120, 700, 36, WH, a * s4, 'ExtraBold')
        v.text('do the holding.', 120, 745, 36, WH, a * s4, 'ExtraBold')
        v.text('The push keeps the feet', 120, 800, 30, BLUE, a * s4, 'Bold')
        v.text('planted until they bite.', 120, 840, 30, BLUE, a * s4, 'Bold')
