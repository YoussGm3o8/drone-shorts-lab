"""Round 9 toy models for the Wii look, built from signed distance fields (lib9/sdfmesh.py) so every join is a soft
fillet. Each one keeps the size and part names of its round 9 rig in vehicles.py, so the shorts animate them the
same way. Body frame FLU, origin at the c.g. All original designs."""
import math
import numpy as np
import sdfmesh as S
from rig import Rig, disc
from vehicles import M, E

X = lambda p: p[..., 0]; Y = lambda p: p[..., 1]; Z = lambda p: p[..., 2]
def un(*ds): return np.minimum.reduce(ds)
def decal(hull, region, lo, hi, step, lift=0.0025, **k):
    """paint as geometry: the hull blown up by a hair, cut by a region."""
    return S.mesh(lambda p: np.maximum(hull(p) - lift, region(p)), lo, hi, step, **k)
def paddle(R0, R, c0, c1, th=0.006, z=0.0, tipr=None):
    """sdf of a flat rounded blade along +x from R0 to R, chord c0 -> c1, at height z."""
    def f(p):
        x, y, zz = X(p), Y(p), Z(p) - z
        c = c0 + (c1 - c0) * np.clip((x - R0) / (R - R0), 0, 1)
        d = S.slab(np.maximum(np.abs(y) - c / 2, np.maximum(R0 - x, x - R)), zz, th, th * 0.7)
        return np.maximum(d, np.hypot(np.maximum(x - (R - c1 / 2), 0), y) - c1 / 2)
    return f

def prop_parts(r, name, P, R, c0, c1, mats=('blade', 'tip'), blur='blur', hub='motor', th=0.006, tip_frac=0.16, pitch=0.25, step=0.003):
    """a 2-blade prop at P turning about z: part <name> (blades, hub) and its blur disc part."""
    P = np.asarray(P, float)
    def two(p):
        q = p - P; q2 = q.copy(); q2[..., 0] = -q[..., 0]; q2[..., 1] = -q[..., 1]
        f = paddle(0.02, R, c0, c1, th)
        return np.minimum(f(q), f(q2))
    lo, hi = P + (-R - 0.01, -R - 0.01, -0.02), P + (R + 0.01, R + 0.01, 0.02)
    bl = S.mesh(two, lo, hi, step, smooth=2)
    tip = S.mesh(lambda p: np.maximum(two(p) - 0.0012, (R * (1 - tip_frac)) - np.hypot(X(p) - P[0], Y(p) - P[1])), lo, hi, step, smooth=2)
    hb = S.mesh(lambda p: S.cyl(p, P, 0.022, 0.016, rr=0.008), P - 0.04, P + 0.04, 0.003, faces=600)
    r.add(name, {mats[0]: [bl], mats[1]: [tip], hub: [hb]}, pivot=tuple(P), axis=(0, 0, 1))
    return bl

# ---------------------------------------------------------------- ag sprayer quad (SITL quad + AC_Sprayer, PLUS frame)
def sprayer_wii():
    W_ = (0.97, 0.97, 0.98); GRN_ = (0.22, 0.70, 0.26); YEL_ = (1.0, 0.80, 0.14); DK = (0.22, 0.23, 0.27)
    r = Rig('sprayer_wii', dict(body=M(W_, 0.25, 0.0, 0.8), green=M(GRN_, 0.28, 0.0, 0.8), dark=M(DK, 0.4, 0.1, 0.5),
                                motor=M((0.30, 0.31, 0.35), 0.3, 0.4, 0.7), tank=((0.90, 0.95, 1.0), 0.40), liquid=M((0.30, 0.72, 1.0), 0.1, 0.0, 0.9),
                                blade=M((0.25, 0.26, 0.30), 0.35, 0.0, 0.6), tip=M(YEL_, 0.3), blur=((0.75, 0.78, 0.84), 0.80),
                                nozzle=M((1.0, 0.45, 0.10), 0.3), steel=M((0.80, 0.82, 0.86), 0.25, 0.5, 0.8), led=E((0.4, 1.0, 0.5), (0.3, 0.9, 0.4))))
    A = 0.70; ARMS = [(math.cos(math.radians(a)), math.sin(math.radians(a))) for a in (0, 90, 180, 270)]
    def hull(p):
        d = S.ellipsoid(p, (0, 0, 0.05), (0.27, 0.23, 0.10))
        d = S.smin(d, S.ellipsoid(p, (0.02, 0, 0.12), (0.17, 0.14, 0.07)), 0.05)
        for c, s in ARMS:
            d = S.smin(d, S.round_cone(p, (0.18 * c, 0.18 * s, 0.05), (A * c, A * s, 0.07), 0.034, 0.024), 0.05)
            d = S.smin(d, S.cyl(p, (A * c, A * s, 0.075), 0.048, 0.035, rr=0.02), 0.025)
        return d
    LO, HI = (-0.78, -0.78, -0.07), (0.78, 0.78, 0.22)
    body = S.mesh(hull, LO, HI, 0.007)
    green = decal(hull, lambda p: un(0.115 - Z(p), *[S.cyl(p, (A * c, A * s, 0.075), 0.06, 0.05) for c, s in ARMS]), LO, HI, 0.007, lift=0.003)
    motor = S.mesh(lambda p: un(*[S.cyl(p, (A * c, A * s, 0.115), 0.036, 0.012, rr=0.008) for c, s in ARMS]), LO, HI, 0.005, faces=3000)
    def tank(p): return S.cyl(p, (0, 0, -0.10), 0.14, 0.085, rr=0.05)
    tk = S.mesh(tank, (-0.17, -0.17, -0.21), (0.17, 0.17, 0.0), 0.006)
    liq = S.mesh(lambda p: np.maximum(S.cyl(p, (0, 0, -0.10), 0.13, 0.075, rr=0.045), Z(p) + 0.11), (-0.17, -0.17, -0.21), (0.17, 0.17, 0.0), 0.006)
    def legs(p):
        d = np.inf
        for sy in (-1, 1):
            d = np.minimum(d, S.capsule(p, (0.32, sy * 0.30, -0.40), (-0.32, sy * 0.30, -0.40), 0.018))
            d = np.minimum(d, S.capsule(p, (0.32, sy * 0.30, -0.40), (0.38, sy * 0.30, -0.35), 0.018))
            d = np.minimum(d, S.capsule(p, (-0.32, sy * 0.30, -0.40), (-0.38, sy * 0.30, -0.35), 0.018))
            for sx in (-1, 1): d = np.minimum(d, S.capsule(p, (sx * 0.12, sy * 0.13, -0.01), (sx * 0.16, sy * 0.30, -0.40), 0.014))
        d = np.minimum(d, S.capsule(p, (0.05, -0.80, -0.27), (0.05, 0.80, -0.27), 0.014))
        d = np.minimum(d, S.capsule(p, (0.05, 0, -0.19), (0.05, 0, -0.27), 0.012))
        return d
    steel = S.mesh(legs, (-0.42, -0.83, -0.44), (0.42, 0.83, 0.0), 0.005)
    noz = S.mesh(lambda p: un(*[S.ellipsoid(p, (0.05, y, -0.295), (0.016, 0.016, 0.024)) for y in np.linspace(-0.78, 0.78, 7)]), (0.0, -0.82, -0.33), (0.1, 0.82, -0.25), 0.004)
    led = S.mesh(lambda p: S.ellipsoid(p, (0.255, 0, 0.06), (0.012, 0.07, 0.014)), (0.22, -0.09, 0.03), (0.29, 0.09, 0.09), 0.003)
    r.add('base', dict(body=[body], green=[green], motor=[motor], tank=[tk], liquid=[liq], steel=[steel], nozzle=[noz], led=[led]))
    for k, (c, s) in enumerate(ARMS):
        P = (A * c, A * s, 0.135)
        prop_parts(r, f'p{k}', P, 0.36, 0.075, 0.05)
        r.add(f'd{k}', dict(blur=[disc(0.37, 0.004, P, sec=64)]), pivot=P, axis=(0, 0, 1), cast=False)
    return r.save()

# ---------------------------------------------------------------- 4-wheel rover (SITL rover)
def rover_wii(tag='rover_wii', col=(1.0, 0.72, 0.10), led=(0.3, 0.95, 1.0)):
    DK = (0.22, 0.23, 0.27)
    r = Rig(tag, dict(body=M(col, 0.25, 0.0, 0.85), white=M((0.97, 0.97, 0.98), 0.3, 0.0, 0.7), dark=M(DK, 0.4, 0.1, 0.5),
                      tire=M((0.16, 0.16, 0.18), 0.8), rim=M((0.92, 0.93, 0.95), 0.25, 0.3, 0.8), glass=M((0.25, 0.30, 0.40), 0.05, 0.0, 1.0),
                      led=E(led, tuple(0.85 * x for x in led))))
    def hull(p):
        d = S.round_box(p, (0, 0, 0.135), (0.25, 0.14, 0.055), 0.045)
        d = S.smin(d, S.round_box(p, (-0.04, 0, 0.20), (0.13, 0.11, 0.035), 0.03), 0.04)
        d = S.smin(d, S.cyl(p, (0.10, 0, 0.245), 0.045, 0.025, rr=0.015), 0.02)     # lidar puck
        return d
    LO, HI = (-0.30, -0.19, 0.05), (0.30, 0.19, 0.30)
    body = S.mesh(hull, LO, HI, 0.004)
    white = decal(hull, lambda p: un(0.205 - Z(p) if False else np.maximum(Z(p) - 0.17, -0.5), np.abs(Z(p) - 0.105) - 0.012), LO, HI, 0.004)
    dark = decal(hull, lambda p: np.maximum(Z(p) - 0.10, -1), LO, HI, 0.004, lift=0.003)
    glass = decal(hull, lambda p: np.maximum.reduce([np.abs(Z(p) - 0.248) - 0.014, 0.08 - X(p) + 0 * Y(p), -1 + 0 * X(p)]), LO, HI, 0.004, lift=0.003)
    led_ = S.mesh(lambda p: S.round_box(p, (0.296, 0, 0.14), (0.008, 0.09, 0.012), 0.006), (0.27, -0.11, 0.11), (0.31, 0.11, 0.17), 0.003)
    r.add('base', dict(body=[body], white=[white], dark=[dark], glass=[glass], led=[led_]))
    for k, (x, y) in enumerate(((0.17, 0.18), (0.17, -0.18), (-0.17, 0.18), (-0.17, -0.18))):
        c = (x, y, 0.08)
        tire = S.mesh(lambda p: S.torus(p, c, 0.055, 0.03, axis=1), (x - 0.1, y - 0.05, -0.02), (x + 0.1, y + 0.05, 0.18), 0.004)
        def rimf(p, c=c):
            d = S.cyl(p, c, 0.05, 0.026, axis=1, rr=0.01)
            q = p - np.asarray(c); ang = np.arctan2(q[..., 2], q[..., 0])
            return np.maximum(d, -(np.hypot(q[..., 0], q[..., 2]) - 0.018) * (np.abs(q[..., 1]) > 0.016) - 0.0 + 0 * ang) if False else d
        rim = S.mesh(rimf, (x - 0.07, y - 0.04, 0.01), (x + 0.07, y + 0.04, 0.15), 0.004)
        hubc = S.mesh(lambda p, c=c: S.cyl(p, (c[0], c[1] + np.sign(y) * 0.028, c[2]), 0.018, 0.006, axis=1, rr=0.004), (x - 0.03, y - 0.05, 0.05), (x + 0.03, y + 0.05, 0.11), 0.003)
        r.add(f'w{k}', dict(tire=[tire], rim=[rim], dark=[hubc]), pivot=c, axis=(0, 1, 0))
    return r.save()

# ---------------------------------------------------------------- model yacht (SITL sailboat)
def sailboat_wii():
    """1.4 m toy yacht. Parts: base, main_p / main_s (the mainsail and boom bellied to port or to starboard, pivot on
    the mast; show the one on the leeward side), jib_p / jib_s (same idea, pivot at the bow), rudder."""
    WH = (0.98, 0.97, 0.95); RED_ = (0.92, 0.22, 0.20); NAVY = (0.14, 0.30, 0.66); WOOD = (0.86, 0.64, 0.40); YEL_ = (1.0, 0.80, 0.16)
    r = Rig('sailboat_wii', dict(hull=M(WH, 0.22, 0.0, 0.85), red=M(RED_, 0.28, 0.0, 0.8), navy=M(NAVY, 0.3, 0.0, 0.75),
                                 deck=M(WOOD, 0.6, 0.0, 0.4), keel=M((0.24, 0.25, 0.30), 0.4, 0.1, 0.5), bulb=M(YEL_, 0.3, 0.0, 0.8),
                                 steel=M((0.85, 0.86, 0.90), 0.25, 0.5, 0.8), glass=M((0.30, 0.55, 0.85), 0.05, 0.0, 1.0),
                                 sail=M((1.0, 0.99, 0.95), 0.75, 0.0, 0.5), band=M(NAVY, 0.6, 0.0, 0.5), jib=M((1.0, 0.62, 0.18), 0.7, 0.0, 0.5),
                                 flag=M(RED_, 0.6, 0.0, 0.6)))
    MX = 0.18
    def hull(p):
        x, y, z = X(p), Y(p), Z(p)
        hw = 0.21 * np.sqrt(np.clip(1 - ((x + 0.05) / 0.76) ** 2, 0, 1)) * np.where(x < -0.1, 0.85 + 0.15 * np.clip((x + 0.75) / 0.65, 0, 1), 1.0)
        zt = 0.13 + 0.05 * np.clip(x / 0.7, 0, 1) ** 2                     # sheer rising to the bow
        zb = -0.03 - 0.07 * np.clip(1 - np.abs(x + 0.05) / 0.7, 0, 1)
        q = np.stack([np.abs(y) / np.maximum(hw, 1e-3), (z - (zt + zb) / 2) / ((zt - zb) / 2)], -1)
        d = (np.linalg.norm(np.maximum(np.abs(q) - [0, 0.0], 0) * [1, 1], axis=-1) - 1) * 0.11
        d = np.maximum(d, z - zt); d = np.maximum(d, -(x + 0.72))
        d = S.smin(d, S.round_box(p, (-0.02, 0, 0.165), (0.20, 0.10, 0.045), 0.04), 0.04)    # cabin
        return d
    LO, HI = (-0.78, -0.25, -0.14), (0.78, 0.25, 0.24)
    hb = S.mesh(hull, LO, HI, 0.006)
    red = decal(hull, lambda p: np.abs(Z(p) - 0.055) - 0.022 + np.maximum(0, 0.13 - Z(p)) * 0 , LO, HI, 0.006, lift=0.003)
    navy = decal(hull, lambda p: Z(p) + 0.03, LO, HI, 0.006, lift=0.003)
    deck = decal(hull, lambda p: np.maximum.reduce([0.125 + 0.05 * np.clip(X(p) / 0.7, 0, 1) ** 2 - Z(p) - 0.006, -1 + 0 * X(p), S.round_box(p, (-0.02, 0, 0.17), (0.215, 0.115, 0.06), 0.04) * -1]), LO, HI, 0.006, lift=0.003)
    glass = decal(hull, lambda p: np.maximum(np.abs(Z(p) - 0.175) - 0.016, np.abs(X(p) + 0.02) - 0.15), LO, HI, 0.006, lift=0.003)
    def keel(p):
        d = S.slab(S.poly2d(X(p), Z(p), [(0.14, -0.04), (-0.08, -0.04), (-0.04, -0.42), (0.10, -0.42)]), Y(p), 0.014, 0.010)
        return d
    kl = S.mesh(keel, (-0.12, -0.05, -0.46), (0.18, 0.05, 0.0), 0.005)
    bulb = S.mesh(lambda p: S.ellipsoid(p, (0.04, 0, -0.45), (0.17, 0.045, 0.045)), (-0.15, -0.06, -0.51), (0.23, 0.06, -0.39), 0.005)
    def rig_(p):
        d = S.capsule(p, (MX, 0, 0.12), (MX, 0, 2.02), 0.013)
        d = np.minimum(d, S.capsule(p, (0.70, 0, 0.19), (MX, 0, 1.86), 0.0035))                         # forestay
        for sy in (-1, 1): d = np.minimum(d, S.capsule(p, (MX - 0.02, sy * 0.17, 0.14), (MX, 0, 1.86), 0.003))
        d = np.minimum(d, S.capsule(p, (MX - 0.03, -0.24, 1.25), (MX - 0.03, 0.24, 1.25), 0.008))          # spreaders
        for sy in (-1, 1): d = np.minimum(d, S.capsule(p, (-0.58, sy * 0.13, 0.15), (-0.58, sy * 0.13, 0.23), 0.008))
        d = np.minimum(d, S.capsule(p, (-0.58, -0.13, 0.23), (-0.58, 0.13, 0.23), 0.008))                  # stern rail
        return d
    st = S.mesh(rig_, (-0.62, -0.27, 0.10), (0.74, 0.27, 2.05), 0.006, faces=12000)
    top = S.mesh(lambda p: S.sphere(p, (MX, 0, 2.04), 0.035), (MX - 0.05, -0.05, 1.99), (MX + 0.05, 0.05, 2.09), 0.004)
    flag = S.mesh(lambda p: S.slab(S.poly2d(X(p), Z(p), [(MX, 1.93), (MX, 2.02), (MX - 0.20, 1.975)]), Y(p), 0.004, 0.003), (MX - 0.22, -0.02, 1.91), (MX + 0.02, 0.02, 2.04), 0.004)
    r.add('base', dict(hull=[hb], red=[red], navy=[navy], deck=[deck], glass=[glass], keel=[kl], bulb=[bulb], steel=[st], flag=[flag, top]))
    # mainsail: luff on the mast 0.20 -> 1.96 m, foot on the boom, a soft roach; bellied by `s` (+1 port, -1 starboard)
    def chord(z): return 0.06 + 0.58 * np.clip(1 - (z - 0.22) / 1.74, 0, 1) ** 0.8
    def main(s):
        def f(p):
            x, y, z = X(p) - MX, Y(p), Z(p)
            c = chord(z); u = np.clip(-x / c, 0, 1)
            yc = s * 0.16 * c * 4 * u * (1 - u) * (0.6 + 0.4 * np.clip((z - 0.2) / 1.0, 0, 1))
            reg = np.maximum.reduce([x - 0.0, -x - c, 0.22 - z, z - 1.96])
            return np.maximum(np.abs(y - yc) - 0.008, reg)
        return f
    def boom(p): return np.minimum(S.capsule(p, (MX, 0, 0.21), (MX - 0.66, 0, 0.21), 0.014), S.round_box(p, (MX - 0.66, 0, 0.21), (0.02, 0.02, 0.02), 0.01))
    def band(s):
        f = main(s); return lambda p: np.maximum(f(p) - 0.0025, np.abs(Z(p) - 0.42) - 0.045)
    def logo(s):                                         # an original mark: a navy star-ish 4-point twinkle
        f = main(s)
        def g(p):
            u, v = (X(p) - (MX - 0.17)) / 0.11, (Z(p) - 1.10) / 0.11
            return np.maximum(f(p) - 0.0025, (np.abs(u) ** 0.5 + np.abs(v) ** 0.5 - 1.0) * 0.08)
        return g
    for nm, s in (('main_p', 1), ('main_s', -1)):
        LOm, HIm = (MX - 0.70, -0.14, 0.17), (MX + 0.02, 0.14, 1.99)
        sl = S.mesh(main(s), LOm, HIm, 0.006, smooth=3)
        bd = S.mesh(band(s), LOm, HIm, 0.006, smooth=3); lg = S.mesh(logo(s), LOm, HIm, 0.006, smooth=3)
        bm = S.mesh(boom, (MX - 0.70, -0.04, 0.17), (MX + 0.03, 0.04, 0.25), 0.004)
        r.add(nm, dict(sail=[sl], band=[bd, lg], steel=[bm]), pivot=(MX, 0, 0.21), axis=(0, 0, 1))
    # jib: tack at the bow (0.66, 0, 0.20), head up the forestay, clew back near the mast; turns about the forestay
    JT = np.array([0.66, 0, 0.21]); JH = np.array([MX + 0.06, 0, 1.70]); JC = np.array([MX + 0.03, 0, 0.26])
    def jib(s):
        def f(p):
            x, z = X(p), Z(p)
            reg = S.poly2d(x, z, [tuple(JT[[0, 2]]), tuple(JH[[0, 2]]), tuple(JC[[0, 2]])])
            # belly: distance from the luff line, normalised
            lu = (JH - JT)[[0, 2]]; lu = lu / np.linalg.norm(lu); w = np.stack([x - JT[0], z - JT[2]], -1)
            dist = np.abs(w[..., 0] * lu[1] - w[..., 1] * lu[0]); yc = s * 0.10 * dist * (1 - np.clip(dist / 0.42, 0, 1)) * 2.2
            return np.maximum(np.abs(Y(p) - yc) - 0.007, reg)
        return f
    ax = JH - JT; ax = ax / np.linalg.norm(ax)
    for nm, s in (('jib_p', 1), ('jib_s', -1)):
        jm = S.mesh(jib(s), (MX, -0.12, 0.18), (0.70, 0.12, 1.73), 0.006, smooth=3)
        r.add(nm, dict(jib=[jm]), pivot=tuple(JT), axis=tuple(ax))
    def rud(p): return S.slab(S.poly2d(X(p), Z(p), [(-0.60, 0.0), (-0.72, 0.0), (-0.70, -0.24), (-0.62, -0.26)]), Y(p), 0.010, 0.007)
    r.add('rudder', dict(keel=[S.mesh(rud, (-0.75, -0.03, -0.29), (-0.57, 0.03, 0.03), 0.004)]), pivot=(-0.64, 0, 0), axis=(0, 0, 1))
    return r.save()

# ---------------------------------------------------------------- fish blimp (SITL Blimp, 4 flapping fins)
def blimp_wii():
    """0.5 m wide toy fish blimp, the size of SIM_Blimp (radius 0.25 m). Four fin parts, each hinged where the sim
    puts its fin: fin0 tail fluke at the back and fin1 chin fin at the front (both turn about body y, so their push
    swings between forward/back and up/down, like the sim's Fx/Fz), fin2 right and fin3 left (about body z, push
    swings between sideways and forward/back, like Fy/Fx). Every fin hinges on something solid: the tail on a
    tapered tail stalk, the chin fin on the nose of a keel gondola, the side fins on round shoulder bosses.
    Original design."""
    TEAL = (0.22, 0.66, 0.86); CREAM = (1.0, 0.95, 0.84); CORAL = (1.0, 0.50, 0.34); INK_ = (0.10, 0.12, 0.18)
    r = Rig('blimp_wii', dict(skin=M(TEAL, 0.18, 0.0, 0.95), belly=M(CREAM, 0.3, 0.0, 0.8), fin=M(CORAL, 0.35, 0.0, 0.7),
                              eye=M((1, 1, 1), 0.1, 0.0, 1.0), pupil=M(INK_, 0.1, 0.0, 1.0), pod=M((0.96, 0.96, 0.97), 0.3),
                              dark=M((0.24, 0.25, 0.30), 0.4, 0.2, 0.6), led=E((0.3, 1.0, 0.5), (0.25, 0.9, 0.4)), glint=E((1, 1, 1), (0.9, 0.9, 0.9)), stripe=M((0.98, 0.84, 0.30), 0.3, 0.0, 0.8)))
    TAIL = (-0.47, 0, 0.0); CHIN = (0.27, 0, -0.262); SIDE = (0.02, 0.262, -0.04)
    def body(p):
        x, y, z = X(p), Y(p), Z(p)
        rr = 0.25 * np.sqrt(np.clip(1 - ((x - 0.04) / 0.46) ** 2, 0, 1)) ** 0.85         # plump front, tapering tail
        rr = rr * np.where(x < 0.04, 0.82 + 0.18 * np.clip((x + 0.42) / 0.46, 0, 1), 1.0)
        d = (np.hypot(y, z * 1.04) - rr) * 0.9
        d = np.maximum(d, -(x + 0.43)); d = np.maximum(d, x - 0.50)
        d = S.smin(d, S.slab(S.poly2d(X(p), Z(p), [(0.10, 0.18), (-0.18, 0.18), (-0.24, 0.30), (0.02, 0.30)]), Y(p), 0.012, 0.010), 0.04)   # dorsal fin
        d = S.smin(d, S.round_cone(p, (-0.30, 0, 0.0), (TAIL[0] + 0.012, 0, 0.0), 0.075, 0.022), 0.05)                      # tail stalk to the fluke hinge
        for sy in (-1, 1):                                                                                                   # shoulder bosses for the side fins
            d = S.smin(d, S.sphere(p, (SIDE[0], sy * (SIDE[1] - 0.012), SIDE[2]), 0.034), 0.03)
        return d
    LO, HI = (-0.50, -0.30, -0.27), (0.52, 0.30, 0.33)
    sk = S.mesh(body, LO, HI, 0.004)
    def paint(c):          # 0 skin, 1 cream belly (a gentle wave), 2 yellow band
        x, z = c[:, 0], c[:, 2]
        lab = np.where(z + 0.06 - 0.03 * np.cos(x * 5) < 0, 1, 0)
        return np.where(np.abs(x + 0.12 + 0.05 * z) < 0.025, 2, lab)
    sk_, bel, strp = S.split(sk, paint, 3)
    eyes, pups, glints = [], [], []
    for sy in (-1, 1):
        c = np.array([0.30, sy * 0.175, 0.08])
        eyes.append(S.mesh(lambda p, c=c: S.sphere(p, c, 0.055), c - 0.07, c + 0.07, 0.004))
        pc = c + [0.025, sy * 0.035, 0.0]
        pups.append(S.mesh(lambda p, c=pc: S.sphere(p, c, 0.030), pc - 0.04, pc + 0.04, 0.003))
        gc = pc + [0.018, sy * 0.020, 0.014]
        glints.append(S.mesh(lambda p, c=gc: S.sphere(p, c, 0.008), gc - 0.015, gc + 0.015, 0.002))
    mouth = S.mesh(lambda p: S.torus(p, (0.49, 0, -0.03), 0.028, 0.008, axis=0), (0.45, -0.05, -0.07), (0.53, 0.05, 0.01), 0.003)
    # keel gondola: a pod slung on a wide pylon that grows out of the belly, its rounded nose is the chin fin's hinge
    def pod(p):
        g = S.round_cone(p, (0.0, 0, -0.262), (CHIN[0] - 0.014, 0, CHIN[2]), 0.032, 0.016)
        g = np.maximum(g, -(Z(p) + 0.30))
        pyl = S.slab(S.poly2d(X(p), Z(p), [(-0.02, -0.255), (0.22, -0.255), (0.17, -0.20), (0.02, -0.20)]), Y(p), 0.012, 0.008)
        return S.smin(g, pyl, 0.02)
    pd = S.mesh(pod, (-0.07, -0.05, -0.31), (0.31, 0.05, -0.18), 0.003)
    led = S.mesh(lambda p: S.sphere(p, (0.07, 0, -0.288), 0.007), (0.055, -0.015, -0.30), (0.085, 0.015, -0.27), 0.002)
    r.add('base', dict(skin=[sk_], belly=[bel], stripe=[strp], eye=eyes, pupil=pups + [mouth], pod=[pd], led=[led], glint=glints))
    def fluke(P, L, span, back=True):
        """flat tail-style fin along -x (back) or +x, forked tip, plate in the x-y plane."""
        P = np.asarray(P, float); sx = -1 if back else 1
        def f(p):
            u = (X(p) - P[0]) * sx; v = Y(p) - P[1]
            pts = [(0.0, -0.022), (0.0, 0.022), (L * 0.35, 0.05), (L, span / 2), (L * 0.80, 0.0), (L, -span / 2), (L * 0.35, -0.05)]
            return S.slab(S.poly2d(u, v, pts), Z(p) - P[2], 0.005, 0.004)
        lo = P + (-L - 0.02 if back else -0.02, -span / 2 - 0.02, -0.02); hi = P + (0.02 if back else L + 0.02, span / 2 + 0.02, 0.02)
        return S.mesh(f, lo, hi, 0.003, smooth=2)
    def pectoral(P, L, sy):
        """side fin along +-y, swept back, plate in the y-z plane, rounded tip."""
        P = np.asarray(P, float)
        def f(p):
            u = (Y(p) - P[1]) * sy; v = Z(p) - P[2]
            pts = [(0.0, -0.040), (0.0, 0.040), (L * 0.55, 0.050), (L, 0.030), (L, -0.012), (L * 0.6, -0.042)]
            return S.slab(S.poly2d(u, v, pts), X(p) - P[0], 0.005, 0.004)
        lo = P + (-0.02, -L - 0.03 if sy < 0 else -0.02, -0.07); hi = P + (0.02, 0.02 if sy < 0 else L + 0.03, 0.07)
        return S.mesh(f, lo, hi, 0.003, smooth=2)
    hinge = lambda P, ax: S.mesh(lambda p: S.cyl(p, P, 0.010, 0.022, axis=ax, rr=0.005), np.asarray(P) - 0.03, np.asarray(P) + 0.03, 0.002)
    r.add('fin0', dict(fin=[fluke(TAIL, 0.19, 0.28)], dark=[hinge(TAIL, 1)]), pivot=TAIL, axis=(0, 1, 0))
    r.add('fin1', dict(fin=[fluke(CHIN, 0.12, 0.15, back=False)], dark=[hinge(CHIN, 1)]), pivot=CHIN, axis=(0, 1, 0))
    for nm, sy in (('fin2', -1), ('fin3', 1)):
        P = (SIDE[0], sy * SIDE[1], SIDE[2])
        r.add(nm, dict(fin=[pectoral(P, 0.15, sy)], dark=[hinge(P, 2)]), pivot=P, axis=(0, 0, 1))
    return r.save()

# ---------------------------------------------------------------- balance bot (SITL balancebot: inverted pendulum, r_w 0.05 m)
def balancebot_wii():
    """24 cm toy balance bot. Origin on the wheel axle (so pitch turns it about the axle). Parts: base, wl, wr (wheels,
    about body y)."""
    RED_ = (0.96, 0.34, 0.26); CREAM = (1.0, 0.96, 0.88); DK = (0.20, 0.21, 0.26)
    r = Rig('balancebot_wii', dict(body=M(RED_, 0.22, 0.0, 0.9), face=M(CREAM, 0.3, 0.0, 0.8), screen=M((0.10, 0.12, 0.18), 0.05, 0.0, 1.0),
                                   eye=E((0.4, 0.95, 1.0), (0.35, 0.85, 0.95)), dark=M(DK, 0.4, 0.1, 0.5), tire=M((0.16, 0.16, 0.18), 0.8),
                                   rim=M((0.98, 0.84, 0.30), 0.25, 0.0, 0.85), ball=E((1.0, 0.85, 0.3), (0.9, 0.7, 0.2))))
    def hull(p):
        d = S.round_box(p, (0, 0, 0.115), (0.045, 0.062, 0.105), 0.035)
        d = S.smin(d, S.ellipsoid(p, (0, 0, 0.215), (0.050, 0.066, 0.040)), 0.03)
        d = S.smin(d, S.cyl(p, (0, 0, 0.0), 0.022, 0.075, axis=1, rr=0.008), 0.02)            # axle housing
        return d
    LO, HI = (-0.07, -0.09, -0.04), (0.07, 0.09, 0.27)
    body = S.mesh(hull, LO, HI, 0.0025)
    face = decal(hull, lambda p: np.maximum.reduce([0.02 - X(p), np.abs(Z(p) - 0.165) - 0.055, np.abs(Y(p)) - 0.050]), LO, HI, 0.0025, lift=0.002)
    scr = decal(hull, lambda p: np.maximum.reduce([0.02 - X(p), np.abs(Z(p) - 0.168) - 0.036, np.abs(Y(p)) - 0.038]), LO, HI, 0.0025, lift=0.0035)
    eyes = [S.mesh(lambda p, sy=sy: S.ellipsoid(p, (0.052, sy * 0.017, 0.172), (0.006, 0.008, 0.013)), (0.04, sy * 0.017 - 0.012, 0.155), (0.064, sy * 0.017 + 0.012, 0.19), 0.0015) for sy in (-1, 1)]
    ant = S.mesh(lambda p: S.capsule(p, (-0.01, 0.02, 0.24), (-0.02, 0.03, 0.30), 0.003), (-0.03, 0.01, 0.23), (0.0, 0.04, 0.31), 0.0015)
    ball = S.mesh(lambda p: S.sphere(p, (-0.02, 0.03, 0.305), 0.010), (-0.035, 0.015, 0.29), (-0.005, 0.045, 0.32), 0.0015)
    belt = decal(hull, lambda p: np.abs(Z(p) - 0.075) - 0.008, LO, HI, 0.0025, lift=0.002)
    r.add('base', dict(body=[body], face=[face, belt], screen=[scr], eye=eyes, dark=[ant], ball=[ball]))
    for nm, sy in (('wl', 1), ('wr', -1)):
        c = (0.0, sy * 0.092, 0.0)
        tire = S.mesh(lambda p, c=c: S.torus(p, c, 0.036, 0.014, axis=1), (-0.06, c[1] - 0.02, -0.06), (0.06, c[1] + 0.02, 0.06), 0.002)
        def rimf(p, c=c):
            q = p - np.asarray(c); d = S.cyl(p, c, 0.034, 0.010, axis=1, rr=0.004)
            spokes = np.minimum(np.abs(q[..., 0]) - 0.006, np.abs(q[..., 2]) - 0.006)
            hole = np.maximum(-spokes, 0.013 - np.hypot(q[..., 0], q[..., 2]))
            return np.maximum(d, -np.maximum(hole, np.hypot(q[..., 0], q[..., 2]) - 0.027) * (1.0))
        rim = S.mesh(rimf, (-0.04, c[1] - 0.015, -0.04), (0.04, c[1] + 0.015, 0.04), 0.0015)
        r.add(nm, dict(tire=[tire], rim=[rim]), pivot=c, axis=(0, 1, 0))
    return r.save()

# ---------------------------------------------------------------- tiltrotor (SITL quadplane-tilt: X quad, motors 1 and 3 tilt)
TILT_PIV = {'tr': (0.42, -0.40, 0.085), 'tl': (0.42, 0.40, 0.085)}       # front nacelle hinges (motor 1 front right, motor 3 front left)
TILT_HUB = {'tr': (0.42, -0.40, 0.235), 'tl': (0.42, 0.40, 0.235)}       # their prop hubs with the nacelle straight up
REAR_HUB = {'br': (-0.42, -0.40, 0.175), 'bl': (-0.42, 0.40, 0.175)}     # motor 4 back right, motor 2 back left
def tiltrotor_wii():
    """1.9 m span toy tiltrotor. Parts: base; tr, tl (front nacelles, hinge about body y, + tilts the motor forward);
    ptr, ptl (front props, built at the straight-up hub, axis z: the short composes nacelle tilt and spin itself);
    pbr, pbl (rear props) and their blur discs dtr, dtl, dbr, dbl."""
    SKY = (0.30, 0.64, 1.0); WH_ = (0.98, 0.97, 0.95); ORA_ = (1.0, 0.55, 0.14); DK = (0.22, 0.23, 0.27); YEL_ = (1.0, 0.82, 0.16)
    r = Rig('tiltrotor_wii', dict(body=M(SKY, 0.25, 0.0, 0.8), wing=M(WH_, 0.3, 0.0, 0.7), ora=M(ORA_, 0.3, 0.0, 0.8),
                                  glass=M((0.16, 0.22, 0.34), 0.08, 0.2, 1.0), dark=M(DK, 0.4, 0.1, 0.5), motor=M((0.30, 0.31, 0.35), 0.3, 0.4, 0.7),
                                  blade=M((0.24, 0.25, 0.29), 0.35, 0.0, 0.6), tip=M(YEL_, 0.3), blur=((0.75, 0.78, 0.84), 0.80),
                                  led_r=E((1, 0.3, 0.25), (0.9, 0.2, 0.15)), led_g=E((0.3, 1, 0.4), (0.2, 0.9, 0.3))))
    def fus(p):
        d = S.ellipsoid(p, (0.06, 0, 0.0), (0.50, 0.115, 0.125))
        d = S.smin(d, S.ellipsoid(p, (0.30, 0, 0.02), (0.26, 0.10, 0.11)), 0.06)
        return d
    def wing(p): return S.round_box(p, (0.0, 0, 0.115), (0.115, 0.95, 0.016), 0.014)
    def booms(p): return un(*[S.capsule(p, (0.40, s * 0.40, 0.07), (-0.80, s * 0.40, 0.07), 0.026) for s in (-1, 1)])
    def tail(p):
        d = S.round_box(p, (-0.80, 0, 0.115), (0.075, 0.44, 0.011), 0.01)
        for s in (-1, 1): d = np.minimum(d, S.round_box(p, (-0.82, s * 0.40, 0.17), (0.075, 0.010, 0.085), 0.009))
        return d
    def rear_pods(p): return un(*[S.cyl(p, (h[0], h[1], 0.12), 0.034, 0.045, rr=0.014) for h in REAR_HUB.values()])
    def body_all(p): return S.smin(S.smin(fus(p), wing(p), 0.04), S.smin(booms(p), rear_pods(p), 0.02), 0.03)
    LO, HI = (-0.92, -1.0, -0.16), (0.62, 1.0, 0.27)
    body = S.mesh(lambda p: S.smin(fus(p), booms(p), 0.03), LO, HI, 0.007)
    wg = S.mesh(lambda p: np.maximum(wing(p), np.abs(Y(p)) - 0.80), LO, HI, 0.006)
    tips = S.mesh(lambda p: np.maximum(wing(p), 0.80 - np.abs(Y(p))), LO, HI, 0.006)
    tl_ = S.mesh(tail, LO, HI, 0.006)
    pods = S.mesh(rear_pods, LO, HI, 0.005, faces=3000)
    glass = S.mesh(lambda p: S.ellipsoid(p, (0.30, 0, 0.085), (0.17, 0.075, 0.07)), (0.1, -0.1, 0.0), (0.5, 0.1, 0.17), 0.004)
    belly = S.mesh(lambda p: np.maximum(fus(p) - 0.002, Z(p) + 0.035), LO, HI, 0.007)
    legs = S.mesh(lambda p: un(*[S.capsule(p, (x, s * 0.08, -0.08), (x, s * 0.13, -0.15), 0.011) for x in (0.22, -0.18) for s in (-1, 1)],
                               *[S.capsule(p, (0.30, s * 0.13, -0.15), (-0.26, s * 0.13, -0.15), 0.013) for s in (-1, 1)]),
                  (-0.32, -0.17, -0.18), (0.34, 0.17, -0.05), 0.004)
    ledr = S.mesh(lambda p: S.ellipsoid(p, (0.0, -0.955, 0.115), (0.03, 0.012, 0.012)), (-0.05, -0.98, 0.09), (0.05, -0.93, 0.14), 0.003)
    ledg = S.mesh(lambda p: S.ellipsoid(p, (0.0, 0.955, 0.115), (0.03, 0.012, 0.012)), (-0.05, 0.93, 0.09), (0.05, 0.98, 0.14), 0.003)
    r.add('base', dict(body=[body], wing=[wg, tl_], ora=[tips, pods], glass=[glass], dark=[belly, legs], led_r=[ledr], led_g=[ledg]))
    for k in ('tr', 'tl'):
        pv = np.array(TILT_PIV[k]); hb = np.array(TILT_HUB[k])
        def nac(p, pv=pv): return S.smin(S.round_cone(p, pv + (0, 0, 0.0), pv + (0, 0, 0.11), 0.034, 0.030), S.ellipsoid(p, pv, (0.04, 0.045, 0.03)), 0.02)
        lo, hi = pv - (0.07, 0.07, 0.05), pv + (0.07, 0.07, 0.16)
        r.add(k, dict(ora=[S.mesh(nac, lo, hi, 0.004)], motor=[S.mesh(lambda p, pv=pv: S.cyl(p, pv + (0, 0, 0.125), 0.036, 0.016, rr=0.007), lo, hi, 0.003, faces=1500)]),
              pivot=tuple(pv), axis=(0, 1, 0))
        prop_parts(r, 'p' + k, hb, 0.17, 0.05, 0.035)
        r.add('d' + k, dict(blur=[disc(0.175, 0.003, tuple(hb), sec=64)]), pivot=tuple(hb), axis=(0, 0, 1), cast=False)
    for k, hb in REAR_HUB.items():
        prop_parts(r, 'p' + k, hb, 0.17, 0.05, 0.035)
        r.add('d' + k, dict(blur=[disc(0.175, 0.003, tuple(hb), sec=64)]), pivot=tuple(hb), axis=(0, 0, 1), cast=False)
    return r.save()

# ---------------------------------------------------------------- ArduSub ROV (SITL 'vectored': 4 angled + 2 vertical)
# motor n -> (hub in body FLU, thrust axis). 1..4 horizontal at the corners, angled 45°, 5 right / 6 left vertical.
SUB_THR = {1: ((0.150, -0.150, -0.055), (0.7071, 0.7071, 0.0)), 2: ((0.150, 0.150, -0.055), (0.7071, -0.7071, 0.0)),
           3: ((-0.150, -0.150, -0.055), (0.7071, -0.7071, 0.0)), 4: ((-0.150, 0.150, -0.055), (0.7071, 0.7071, 0.0)),
           5: ((0.0, -0.205, 0.035), (0.0, 0.0, 1.0)), 6: ((0.0, 0.205, 0.035), (0.0, 0.0, 1.0))}
SUB_SONAR = (0.07, 0.0, -0.135)
def _to_axis(m, hub, ax):
    """a mesh built about +z at the origin -> turned to axis ax and moved to hub."""
    import trimesh
    R = np.eye(4); a = np.asarray(ax, float); a /= np.linalg.norm(a)
    z = np.array([0, 0, 1.0]); v = np.cross(z, a); s = np.linalg.norm(v); c = float(z @ a)
    if s < 1e-9: Rm = np.eye(3) if c > 0 else np.diag([1, -1, -1.0])
    else:
        K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); Rm = np.eye(3) + K + K @ K * ((1 - c) / s ** 2)
    R[:3, :3] = Rm; R[:3, 3] = hub; m = m.copy(); m.apply_transform(R); return m
def sub_wii():
    """0.46 m toy ROV. Parts: base; t1..t6 (props, axis = thrust axis) and their blur discs b1..b6."""
    YEL_ = (1.0, 0.80, 0.14); DK = (0.20, 0.21, 0.25); ORA_ = (1.0, 0.50, 0.14); WH_ = (0.97, 0.96, 0.94)
    r = Rig('sub_wii', dict(float_=M(YEL_, 0.25, 0.0, 0.85), frame=M(DK, 0.4, 0.1, 0.5), duct=M(ORA_, 0.3, 0.0, 0.8),
                            tube=M(WH_, 0.25, 0.1, 0.7), glass=M((0.55, 0.78, 0.95), 0.05, 0.3, 1.0), eye=M((0.08, 0.09, 0.12), 0.05, 0.5, 1.0),
                            lens=E((0.35, 0.75, 1.0), (0.15, 0.45, 0.9)), lamp=E((1.0, 0.98, 0.85), (1.0, 0.95, 0.75)),
                            motor=M((0.30, 0.31, 0.35), 0.3, 0.4, 0.7), blade=M((0.24, 0.25, 0.29), 0.35, 0.0, 0.6), tip=M(YEL_, 0.3),
                            blur=((0.80, 0.84, 0.88), 0.75), red=M((0.95, 0.25, 0.22), 0.3), tether=M((1.0, 0.86, 0.25), 0.3)))
    LO, HI = (-0.30, -0.26, -0.17), (0.30, 0.26, 0.20)
    def flt(p): return S.round_box(p, (-0.015, 0, 0.115), (0.185, 0.135, 0.035), 0.03)
    def plates(p):
        d = un(*[S.round_box(p, (0.0, s * 0.155, -0.01), (0.215, 0.008, 0.105), 0.006) for s in (-1, 1)])
        hole = un(*[S.round_box(p, (0.0, s * 0.155, -0.03), (0.09, 0.03, 0.045), 0.03) for s in (-1, 1)])
        return np.maximum(d, -hole)
    def rails(p): return un(*[S.capsule(p, (0.20, s * 0.12, -0.13), (-0.20, s * 0.12, -0.13), 0.014) for s in (-1, 1)],
                            *[S.capsule(p, (x, -0.12, -0.13), (x, 0.12, -0.13), 0.010) for x in (0.14, -0.14)])
    def tube(p): return S.cyl(p, (-0.02, 0, 0.0), 0.058, 0.17, axis=0, rr=0.015)
    fl = S.mesh(flt, LO, HI, 0.006)
    stripe = decal(flt, lambda p: np.abs(X(p) - 0.10) - 0.025, LO, HI, 0.006)
    fr = S.mesh(lambda p: np.minimum(plates(p), rails(p)), LO, HI, 0.005)
    tb = S.mesh(tube, LO, HI, 0.005)
    dome = S.mesh(lambda p: np.maximum(S.sphere(p, (0.15, 0, 0.0), 0.062), 0.15 - X(p)), (0.12, -0.08, -0.08), (0.24, 0.08, 0.08), 0.004)
    eye = S.mesh(lambda p: S.sphere(p, (0.17, 0, 0.005), 0.030), (0.13, -0.04, -0.04), (0.21, 0.04, 0.05), 0.003)
    lens = S.mesh(lambda p: S.sphere(p, (0.197, 0, 0.010), 0.012), (0.18, -0.02, -0.01), (0.215, 0.02, 0.03), 0.002)
    lamps = S.mesh(lambda p: un(*[S.cyl(p, (0.205, s * 0.095, 0.065), 0.022, 0.012, axis=0, rr=0.005) for s in (-1, 1)]), (0.18, -0.13, 0.03), (0.23, 0.13, 0.10), 0.003)
    sonar = S.mesh(lambda p: S.cyl(p, SUB_SONAR, 0.032, 0.014, rr=0.006), (0.02, -0.05, -0.17), (0.12, 0.05, -0.10), 0.003)
    sring = S.mesh(lambda p: S.torus(p, (SUB_SONAR[0], 0, SUB_SONAR[2] + 0.004), 0.032, 0.007), (0.02, -0.05, -0.17), (0.12, 0.05, -0.10), 0.003)
    teth = S.mesh(lambda p: un(*[S.capsule(p, a, b, 0.008) for a, b in zip(
        [(-0.20, 0, 0.11), (-0.26, 0, 0.16), (-0.32, 0, 0.26), (-0.36, 0, 0.40)], [(-0.26, 0, 0.16), (-0.32, 0, 0.26), (-0.36, 0, 0.40), (-0.38, 0, 0.62)])]),
        (-0.42, -0.03, 0.08), (-0.16, 0.03, 0.66), 0.004)
    ducts, mounts = [], []
    def duct0(p): return np.maximum(np.abs(np.hypot(X(p), Y(p)) - 0.050) - 0.007, np.abs(Z(p)) - 0.030)
    def strut0(p): return un(S.cyl(p, (0, 0, 0), 0.018, 0.026, rr=0.006), *[S.capsule(p, (0, 0, 0), (math.cos(a) * 0.05, math.sin(a) * 0.05, 0), 0.005) for a in (0.6, 2.7, 4.8)])
    dm = S.mesh(duct0, (-0.07, -0.07, -0.04), (0.07, 0.07, 0.04), 0.003); sm_ = S.mesh(strut0, (-0.06, -0.06, -0.035), (0.06, 0.06, 0.035), 0.003)
    for k, (hub, ax) in SUB_THR.items():
        ducts.append(_to_axis(dm, hub, ax)); mounts.append(_to_axis(sm_, hub, ax))
    arms = S.mesh(lambda p: un(*[S.capsule(p, (0.0, s * 0.16, 0.035), (0.0, s * 0.155, 0.035), 0.012) for s in (-1, 1)]), LO, HI, 0.005)
    r.add('base', dict(float_=[fl], red=[stripe], frame=[fr, arms], tube=[tb], glass=[dome], eye=[eye], lens=[lens], lamp=[lamps],
                       duct=ducts, motor=mounts + [sonar], tether=[teth]))
    r.parts['base']['meshes']['red'] = [stripe, sring]
    # props: two blades about +z at the origin, then turned to the thrust axis
    def two(p):
        q2 = p.copy(); q2[..., 0] = -p[..., 0]; q2[..., 1] = -p[..., 1]; f = paddle(0.012, 0.042, 0.032, 0.026, 0.004)
        return np.minimum(f(p), f(q2))
    bl = S.mesh(two, (-0.05, -0.05, -0.012), (0.05, 0.05, 0.012), 0.0018, smooth=2)
    tp = S.mesh(lambda p: np.maximum(two(p) - 0.001, 0.034 - np.hypot(X(p), Y(p))), (-0.05, -0.05, -0.012), (0.05, 0.05, 0.012), 0.0018, smooth=2)
    for k, (hub, ax) in SUB_THR.items():
        r.add(f't{k}', dict(blade=[_to_axis(bl, hub, ax)], tip=[_to_axis(tp, hub, ax)]), pivot=hub, axis=ax)
        dsk = disc(0.044, 0.002, (0, 0, 0), sec=40)
        r.add(f'b{k}', dict(blur=[_to_axis(dsk, hub, ax)]), pivot=hub, axis=ax, cast=False)
    return r.save()

def reef_wii():
    """seabed props: rock (base), kelp (base of a second rig), all original."""
    rk = Rig('rock_wii', dict(rock=M((0.52, 0.50, 0.48), 0.55, 0.0, 0.4), moss=M((0.36, 0.62, 0.40), 0.6)))
    def rock(p): return S.smin(S.ellipsoid(p, (0, 0, 0.0), (0.9, 0.7, 0.55)), S.ellipsoid(p, (0.5, 0.3, -0.1), (0.6, 0.5, 0.4)), 0.25)
    rm = S.mesh(rock, (-1.0, -0.9, -0.7), (1.2, 1.0, 0.7), 0.04)
    mo = decal(rock, lambda p: 0.38 - Z(p), (-1.0, -0.9, -0.7), (1.2, 1.0, 0.7), 0.04, lift=0.02)
    rk.add('base', dict(rock=[rm], moss=[mo])); rk.save()
    kp = Rig('kelp_wii', dict(kelp=M((0.42, 0.66, 0.22), 0.5, 0.0, 0.6), kelp2=M((0.62, 0.78, 0.25), 0.5)))
    def stalk(x0, y0, h, ph):
        pts = [(x0 + 0.25 * math.sin(ph + z * 0.9), y0 + 0.15 * math.cos(ph + z * 0.7), z) for z in np.linspace(0, h, 7)]
        return lambda p: un(*[S.capsule(p, a, b, 0.05) for a, b in zip(pts[:-1], pts[1:])],
                            *[S.ellipsoid(p, (q[0] + 0.12, q[1], q[2]), (0.16, 0.05, 0.30)) for q in pts[1::2]])
    s1, s2, s3 = stalk(0, 0, 3.2, 0.0), stalk(0.5, 0.3, 2.4, 1.3), stalk(-0.4, 0.35, 2.8, 2.1)
    kp.add('base', dict(kelp=[S.mesh(lambda p: np.minimum(s1(p), s3(p)), (-1.0, -0.4, -0.2), (0.8, 1.0, 3.6), 0.05)],
                        kelp2=[S.mesh(s2, (-0.1, -0.2, -0.2), (1.2, 0.9, 2.8), 0.05)]))
    kp.save()
    return rk, kp

# ---------------------------------------------------------------- motor glider (SITL 'plane-soaring')
GLIDER_HUB = (0.585, 0.0, 0.0)                                          # nose prop hub, thrust along +x
def glider_wii():
    """2.6 m span toy motor glider: long thin polyhedral wing, slim pod and boom, T-tail, folding-style nose prop.
    Parts: base; p (prop, axis x); d (its blur disc). Original design."""
    WH_ = (0.98, 0.97, 0.95); ORA_ = (1.0, 0.52, 0.14); SKY = (0.28, 0.60, 1.0); DK = (0.22, 0.23, 0.27); RED_ = (0.95, 0.28, 0.25)
    r = Rig('glider_wii', dict(body=M(WH_, 0.25, 0.0, 0.85), wing=M(WH_, 0.3, 0.0, 0.75), ora=M(ORA_, 0.3, 0.0, 0.8),
                               blue=M(SKY, 0.25, 0.0, 0.8), red=M(RED_, 0.3, 0.0, 0.8), glass=M((0.16, 0.24, 0.38), 0.06, 0.25, 1.0),
                               dark=M(DK, 0.4, 0.1, 0.5), motor=M((0.30, 0.31, 0.35), 0.3, 0.4, 0.7),
                               blade=M((0.24, 0.25, 0.29), 0.35, 0.0, 0.6), tip=M((1.0, 0.82, 0.16), 0.3), blur=((0.78, 0.80, 0.86), 0.78)))
    SPAN = 1.30
    def wz(y): return 0.055 + 0.09 * np.clip((np.abs(y) - 0.45) / (SPAN - 0.45), 0, 1) ** 1.6     # polyhedral: tips 9 cm up
    def wing(p):
        x, y, z = X(p), Y(p), Z(p); ay = np.abs(y); f = np.clip(ay / SPAN, 0, 1)
        c = 0.20 - 0.09 * f ** 1.4; xc = 0.04 - 0.03 * f
        d2 = np.maximum(np.abs(x - xc) - c / 2, ay - SPAN)
        d2 = np.maximum(d2, np.hypot(np.maximum(ay - (SPAN - 0.05), 0), x - xc) - 0.055 + 0.0)
        return S.slab(d2, z - wz(y) - 0.006 * (1 - 4 * ((x - xc) / np.maximum(c, 1e-3)) ** 2), 0.011, 0.008)
    def pod(p):
        d = S.ellipsoid(p, (0.22, 0, 0.0), (0.36, 0.068, 0.085))
        d = S.smin(d, S.round_cone(p, (0.05, 0, 0.02), (-0.92, 0, 0.06), 0.040, 0.016), 0.06)
        return d
    def tail(p):
        fin = S.slab(S.poly2d(X(p), Z(p), [(-0.80, 0.05), (-0.98, 0.05), (-1.00, 0.30), (-0.90, 0.30)]), Y(p), 0.008, 0.006)
        st = S.slab(np.maximum(np.abs(X(p) + 0.945) - 0.055 + 0.02 * np.abs(Y(p)) / 0.30, np.abs(Y(p)) - 0.30), Z(p) - 0.305, 0.007, 0.006)
        return np.minimum(fin, st)
    LO, HI = (-1.06, -SPAN - 0.04, -0.12), (0.62, SPAN + 0.04, 0.36)
    body = S.mesh(lambda p: S.smin(pod(p), S.round_box(p, (0.04, 0, 0.045), (0.10, 0.06, 0.02), 0.02), 0.04), (-1.0, -0.1, -0.12), (0.62, 0.1, 0.12), 0.005)
    wg = S.mesh(lambda p: np.maximum(wing(p), np.abs(Y(p)) - (SPAN - 0.16)), (-0.12, -SPAN - 0.04, 0.0), (0.18, SPAN + 0.04, 0.16), 0.006)
    tips = S.mesh(lambda p: np.maximum(wing(p), (SPAN - 0.16) - np.abs(Y(p))), (-0.12, -SPAN - 0.04, 0.0), (0.18, SPAN + 0.04, 0.16), 0.005)
    stripe = decal(wing, lambda p: np.maximum(np.abs(np.abs(Y(p)) - 0.80) - 0.035, -Z(p)), (-0.12, -SPAN - 0.04, 0.0), (0.18, SPAN + 0.04, 0.16), 0.005)
    tl_ = S.mesh(tail, (-1.04, -0.32, 0.0), (-0.76, 0.32, 0.33), 0.004)
    rud = decal(tail, lambda p: np.maximum(X(p) + 0.93, np.maximum(Z(p) - 0.29, 0.06 - Z(p))), (-1.04, -0.32, 0.0), (-0.76, 0.32, 0.33), 0.004)
    glass = S.mesh(lambda p: S.ellipsoid(p, (0.30, 0, 0.055), (0.20, 0.052, 0.055)), (0.08, -0.07, 0.0), (0.52, 0.07, 0.12), 0.004)
    nose = S.mesh(lambda p: S.smin(S.ellipsoid(p, (0.555, 0, 0.0), (0.035, 0.032, 0.032)), S.cyl(p, (0.548, 0, 0), 0.028, 0.012, axis=0, rr=0.006), 0.01),
                  (0.50, -0.05, -0.05), (0.60, 0.05, 0.05), 0.003)
    belly = decal(pod, lambda p: Z(p) + 0.03, (-1.0, -0.1, -0.12), (0.62, 0.1, 0.12), 0.005)
    wheel = S.mesh(lambda p: S.cyl(p, (0.12, 0, -0.088), 0.032, 0.012, axis=1, rr=0.006), (0.07, -0.03, -0.13), (0.17, 0.03, -0.05), 0.003)
    r.add('base', dict(body=[body], wing=[wg, tl_], ora=[tips, nose], red=[stripe, rud], blue=[belly], glass=[glass], dark=[wheel]))
    # folding-style prop: two slim blades about +z at the origin, then turned to +x at the nose
    def two(p):
        q2 = p.copy(); q2[..., 0] = -p[..., 0]; q2[..., 1] = -p[..., 1]; f = paddle(0.02, 0.15, 0.040, 0.022, 0.005)
        return np.minimum(f(p), f(q2))
    bl = S.mesh(two, (-0.16, -0.16, -0.014), (0.16, 0.16, 0.014), 0.0025, smooth=2)
    tp = S.mesh(lambda p: np.maximum(two(p) - 0.001, 0.125 - np.hypot(X(p), Y(p))), (-0.16, -0.16, -0.014), (0.16, 0.16, 0.014), 0.0025, smooth=2)
    r.add('p', dict(blade=[_to_axis(bl, GLIDER_HUB, (1, 0, 0))], tip=[_to_axis(tp, GLIDER_HUB, (1, 0, 0))]), pivot=GLIDER_HUB, axis=(1, 0, 0))
    r.add('d', dict(blur=[_to_axis(disc(0.155, 0.003, (0, 0, 0), sec=64), GLIDER_HUB, (1, 0, 0))]), pivot=GLIDER_HUB, axis=(1, 0, 0), cast=False)
    return r.save()

# ---------------------------------------------------------------- balloon-drop glider (SITL 'glider', SIM_Glider.cpp)
STRATO_TAIL = (-1.0, 0.0, 0.0)                                          # tether attachment, as SIM_Glider's tether_pos_bf
def stratoglider_wii():
    """SIM_Glider sized toy (1.83 m span, 0.51 m mean chord, 9 kg): stubby straight wing, fat torpedo body, hi-vis
    orange nose and tips, cross tail with the tow ring at the tail. One part: base. Original design."""
    WH_ = (0.97, 0.97, 0.96); ORA_ = (1.0, 0.45, 0.10); NAVY = (0.16, 0.26, 0.62); DK = (0.20, 0.21, 0.25); SIL = (0.78, 0.80, 0.84)
    r = Rig('strato_wii', dict(body=M(WH_, 0.25, 0.0, 0.85), ora=M(ORA_, 0.3, 0.0, 0.8), navy=M(NAVY, 0.3, 0.0, 0.8),
                               dark=M(DK, 0.35, 0.2, 0.6), glass=M((0.10, 0.16, 0.30), 0.05, 0.3, 1.0), sil=M(SIL, 0.25, 0.7, 0.9)))
    SPAN = 0.915
    def wing(p):
        x, y, z = X(p), Y(p), Z(p); ay = np.abs(y); f = np.clip(ay / SPAN, 0, 1)
        c = 0.60 - 0.20 * f; xc = 0.04 - 0.07 * f                       # a little taper and sweep
        d2 = np.maximum(np.abs(x - xc) - c / 2, ay - SPAN)
        d2 = np.maximum(d2, np.hypot(np.maximum(ay - (SPAN - 0.12), 0), (x - xc) * 0.55) - 0.12)    # rounded tips
        zc = 0.07 + 0.05 * f                                               # 3 degrees of dihedral
        return S.slab(d2, z - zc - 0.012 * (1 - 4 * ((x - xc) / np.maximum(c, 1e-3)) ** 2), 0.022, 0.016)
    def fus(p):
        d = S.ellipsoid(p, (0.18, 0, 0.0), (0.52, 0.12, 0.13))
        return S.smin(d, S.round_cone(p, (0.0, 0, 0.01), (-0.98, 0, 0.04), 0.10, 0.035), 0.12)
    def tail(p):
        fin = S.slab(S.poly2d(X(p), Z(p), [(-0.72, 0.04), (-1.00, 0.04), (-1.02, 0.34), (-0.88, 0.34)]), Y(p), 0.012, 0.009)
        st = S.slab(np.maximum(np.maximum(-0.98 - X(p), X(p) + 0.74 + 0.10 * np.abs(Y(p)) / 0.36), np.abs(Y(p)) - 0.36), Z(p) - 0.05, 0.010, 0.008)
        return np.minimum(fin, st)
    lo_w, hi_w = (-0.42, -SPAN - 0.03, 0.0), (0.40, SPAN + 0.03, 0.18)
    body = S.mesh(fus, (-1.03, -0.15, -0.16), (0.72, 0.15, 0.16), 0.008, faces=30000)
    wg = S.mesh(lambda p: np.maximum(wing(p), np.abs(Y(p)) - (SPAN - 0.20)), lo_w, hi_w, 0.008, faces=24000)
    tips = S.mesh(lambda p: np.maximum(wing(p), (SPAN - 0.20) - np.abs(Y(p))), lo_w, hi_w, 0.006)
    tl_ = S.mesh(tail, (-1.06, -0.38, 0.0), (-0.68, 0.38, 0.37), 0.005)
    fin_tip = decal(tail, lambda p: np.maximum(0.26 - Z(p), np.abs(Y(p)) - 0.05), (-1.06, -0.38, 0.0), (-0.68, 0.38, 0.37), 0.005)
    nose = decal(fus, lambda p: 0.46 - X(p), (0.40, -0.15, -0.16), (0.72, 0.15, 0.16), 0.006)
    stripe = decal(fus, lambda p: np.maximum(np.abs(Z(p) + 0.0) - 0.022, np.maximum(X(p) - 0.42, -0.85 - X(p))), (-1.0, -0.15, -0.16), (0.72, 0.15, 0.16), 0.007)
    win = S.mesh(lambda p: S.ellipsoid(p, (0.36, 0, 0.085), (0.15, 0.06, 0.05)), (0.18, -0.08, 0.02), (0.54, 0.08, 0.15), 0.004)
    pitot = S.mesh(lambda p: S.cyl(p, (0.78, 0, -0.02), 0.009, 0.18, axis=0, rr=0.004), (0.66, -0.02, -0.04), (0.90, 0.02, 0.0), 0.003)
    ring = S.mesh(lambda p: S.torus(p, (-1.0, 0, 0.0), 0.028, 0.007, axis=1), (-1.05, -0.02, -0.05), (-0.95, 0.02, 0.05), 0.002)
    skid = S.mesh(lambda p: S.capsule(p, (0.30, 0, -0.14), (-0.20, 0, -0.10), 0.018), (-0.24, -0.03, -0.17), (0.34, 0.03, -0.07), 0.004)
    r.add('base', dict(body=[body, wg, tl_], ora=[tips, nose, fin_tip], navy=[stripe], glass=[win], sil=[pitot, ring], dark=[skid]))
    return r.save()

BALLOON_NECK = (0.0, 0.0, 0.0)                                          # origin at the neck, envelope above it
def balloon_wii(d=5.0):
    """latex sounding balloon, d metres across, neck at the origin: soft pearl envelope, a knot and a small ring."""
    PEARL = (0.99, 0.96, 0.92); TAN = (0.93, 0.80, 0.58); RED_ = (0.95, 0.30, 0.24)
    r = Rig('balloon_wii', dict(env=M(PEARL, 0.2, 0.0, 0.9), neck=M(TAN, 0.35, 0.0, 0.6), red=M(RED_, 0.3, 0.0, 0.8)))
    R0 = d / 2
    def env(p):
        e = S.ellipsoid(p, (0, 0, 0.55 + R0 * 1.05), (R0, R0, R0 * 1.08))
        return S.smin(e, S.round_cone(p, (0, 0, 0.25), (0, 0, 0.55 + R0 * 0.4), 0.10, R0 * 0.55), 0.6)
    e = S.mesh(env, (-R0 - 0.1, -R0 - 0.1, 0.1), (R0 + 0.1, R0 + 0.1, 0.8 + 2.3 * R0), d / 70, faces=9000)
    nk = S.mesh(lambda p: S.round_cone(p, (0, 0, 0.06), (0, 0, 0.32), 0.07, 0.10), (-0.15, -0.15, 0.0), (0.15, 0.15, 0.36), 0.008)
    rg = S.mesh(lambda p: S.torus(p, (0, 0, 0.0), 0.06, 0.015, axis=2), (-0.09, -0.09, -0.03), (0.09, 0.09, 0.03), 0.004)
    r.add('base', dict(env=[e], neck=[nk], red=[rg]))
    return r.save()
