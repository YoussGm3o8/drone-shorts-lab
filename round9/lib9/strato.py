"""A single-scattering-flavoured sky and a curved Earth for any altitude from the ground to 35 km.
Same output as look.sky_and_rays (half-res sky image 0..255 and world ray directions), so look.compose can key it in
behind the Gazebo render via sky_img=.

Model: Rayleigh optical depth per colour channel (0.05, 0.10, 0.22 vertical at sea level, scale height 8 km) plus a
grey haze layer (0.12, 1.3 km). A ray's optical depth is the vertical depth at its lowest point times an air-mass
(Chapman-like, 40 at the horizon). Sky brightness = 1 - exp(-tau) shaped by a sun phase term, so the zenith goes
from blue to black as the camera climbs and the horizon thins into a bright band on a horizon that dips by
acos(R / (R + h)). Rays below that dip hit a sphere of radius R textured with land and cloud tops."""
import math
import numpy as np
from scipy.spatial.transform import Rotation as Rot
import r9
import look
from look import rays, sample, noise, sundir

RE = 6371000.0; HR = 8000.0; HA = 1300.0
TAU_R = np.array([0.055, 0.115, 0.26]); TAU_A = 0.07
SUN = np.array([255, 246, 228.0])

def depth(z):
    """vertical optical depth above altitude z (m), per channel."""
    z = np.maximum(z, 0.0)[..., None]
    return TAU_R * np.exp(-z / HR) + TAU_A * np.exp(-z / HA)

def airmass(s):
    """one-sided air mass for a ray with sin(elevation) s >= 0 (40 at the horizon)."""
    return 1.0 / (np.maximum(s, 0) + 0.025 * np.exp(-11 * np.maximum(s, 0)))

_MIP = {}
def mips(tex):
    """box-filtered pyramid of a tiling noise texture (each level half the size of the last)."""
    k = id(tex)
    if k not in _MIP:
        lv = [tex]
        while lv[-1].shape[0] > 4:
            a = lv[-1]; lv.append(0.25 * (a[0::2, 0::2] + a[1::2, 0::2] + a[0::2, 1::2] + a[1::2, 1::2]))
        _MIP[k] = lv
    return _MIP[k]

def msample(tex, u, v, fuv):
    """trilinear sample: fuv is the pixel footprint in texture units (1 = one tile), picks the mip level that
    matches it so distant ground doesn't alias into a checkerboard."""
    lv = mips(tex); n = tex.shape[0]
    lod = np.clip(np.log2(np.maximum(fuv * n, 1e-6)), 0, len(lv) - 1.001)
    l0 = np.floor(lod).astype(int); f = lod - l0
    out = np.zeros_like(u, dtype=float)
    for L in np.unique(l0):
        m = l0 == L
        a = sample(lv[L], u[m], v[m]); b = sample(lv[L + 1], u[m], v[m])
        out[m] = a * (1 - f[m]) + b * f[m]
    return out

LAND = None
def _land():
    global LAND
    if LAND is None:
        LAND = dict(a=noise(21, 2.0), b=noise(22, 2.4), c=noise(23, 1.8), cl=noise(24, 2.2), cl2=noise(25, 2.8))
    return LAND

def ground_col(x, y, foot):
    """albedo colour (0..1) of the Earth at local east/north metres x, y: farmland, hills, lakes and a cumulus deck.
    Each octave sums two copies of a tiling noise on rotated grids with periods 1 : 1.37, so the tiles never line up
    into a visible lattice, and fine octaves fade out once a pixel covers more than they hold."""
    L = _land()
    def S(tex, xx, yy, per): return msample(tex, xx / per, yy / per, foot / per)
    def O(tex, tex2, per, ang):
        c, s_ = np.cos(ang), np.sin(ang)
        return (S(tex, c * x - s_ * y, s_ * x + c * y, per) + S(tex2, c * y + s_ * x + 1.7e5, -s_ * y + c * x, per * 1.37)) / 1.414
    big = O(L['a'], L['b'], 4.0e5, 0.4)
    mid = O(L['b'], L['c'], 7.0e4, 1.1)
    fine = O(L['c'], L['a'], 1.4e4, 2.3) * np.clip(1.6 - foot / 90.0, 0, 1) + 0.6 * O(L['a'], L['c'], 2.6e3, 0.2) * np.clip(1.6 - foot / 18.0, 0, 1)
    green = np.array([0.17, 0.25, 0.11]); brown = np.array([0.40, 0.34, 0.22]); dry = np.array([0.58, 0.50, 0.34])
    t = np.clip(0.5 + 0.3 * big + 0.35 * mid + 0.15 * fine, 0, 1)[:, None]
    col = green * (1 - t) + brown * t + dry * np.clip(mid + 0.4 * fine - 0.8, 0, 1)[:, None]
    w = np.clip((-big - 0.85 - 0.25 * mid) * 5, 0, 1)[:, None]
    col = col * (1 - w) + np.array([0.04, 0.09, 0.16]) * w
    cl = (O(L['cl'], L['cl2'], 9.0e4, 0.7) * 0.75 + O(L['cl2'], L['cl'], 2.1e4, 1.9) * 0.5 * np.clip(1.6 - foot / 160.0, 0.25, 1)
          + O(L['cl'], L['b'], 4.4e3, 1.3) * 0.3 * np.clip(1.6 - foot / 35.0, 0, 1))
    field = O(L['a'], L['cl'], 1.1e6, 2.9)
    cov = np.clip((cl - 0.9 + 0.55 * field) * 1.8, 0, 1)[:, None]
    return col * (1 - 0.35 * cov) * (1 - cov) + np.array([0.93, 0.94, 0.96]) * cov

def sky(cam_p, cam_q, hfov, alt, t=0.0, sun_e=35.0, sun_a=250.0, origin_xy=(0.0, 0.0), gain=1.0):
    """cam_p ENU (only x, y used for the ground texture), cam_q wxyz, alt: camera altitude above sea level (m).
    Returns (img h x w x 3 float 0..255, D h x w x 3)."""
    R_ = rays(hfov); q = cam_q
    D = Rot.from_quat([q[1], q[2], q[3], q[0]]).apply(R_.d); s = np.clip(D[:, 2], -1, 1)
    h = max(alt, 1.0); r0 = RE + h
    dip = math.acos(RE / r0)                                   # horizon dip angle
    e = np.arcsin(s); sd = sundir(sun_e, sun_a); cosg = D @ sd
    phase = 0.75 * (1 + cosg ** 2)[:, None]                    # Rayleigh phase
    mie = (0.35 * np.exp(-np.arccos(np.clip(cosg, -1, 1)) / 0.18))[:, None]
    hit = e < -dip
    # sky rays: lowest point altitude, air mass
    zt = np.where(s >= 0, h, r0 * np.cos(e) - RE)
    zt = np.maximum(zt, 0)
    m1 = airmass(np.abs(s))
    tau_sky = np.where((s >= 0)[:, None], depth(np.full_like(s, h)) * m1[:, None],
                       2 * depth(zt) * 40.0 - depth(np.full_like(s, h)) * m1[:, None])
    tau_sky = np.maximum(tau_sky, 0)
    sun_t = np.exp(-depth(np.array([h]))[0] * airmass(np.array([math.sin(math.radians(max(sun_e, 0.5)))]))[0])  # sunlight reaching the scatterers
    L = (1 - np.exp(-tau_sky)) * (phase * 0.62 + mie * np.clip(tau_sky.mean(1, keepdims=True) * 4, 0, 1)) * sun_t
    col = L * 255 * 1.35 * gain
    # ground
    if hit.any():
        Dh = D[hit]; sh = s[hit]
        # ray-sphere: |c + d t| = RE with c = (0, 0, r0)
        b = r0 * sh; disc = b * b - (r0 * r0 - RE * RE)
        tt = -b - np.sqrt(np.maximum(disc, 0))
        Pg = np.c_[Dh[:, 0] * tt, Dh[:, 1] * tt, r0 + Dh[:, 2] * tt]
        ang = np.arctan2(np.hypot(Pg[:, 0], Pg[:, 1]), Pg[:, 2]); az = np.arctan2(Pg[:, 1], Pg[:, 0])
        gx = cam_p[0] + origin_xy[0] + RE * ang * np.cos(az); gy = cam_p[1] + origin_xy[1] + RE * ang * np.sin(az)
        foot = tt * (hfov / (look.W / 2)) * 2 / np.maximum(np.abs(sh), 0.03)
        alb = ground_col(gx, gy, foot)
        nrm = Pg / RE; mu = np.clip(nrm @ sd, 0, 1)[:, None]        # sun on the ground, darkening toward the terminator
        # slant optical depth from the camera to the ground
        cosz = np.clip((Pg / RE * -Dh).sum(1), 0.02, 1)
        tau_g = (depth(np.zeros(len(sh))) - depth(np.full(len(sh), h))) / cosz[:, None]
        tau_g = np.minimum(tau_g, 2 * depth(np.zeros(len(sh))) * 40.0)
        Tr = np.exp(-tau_g)
        gnd = alb * mu * 255 * 1.1 * sun_t * Tr + (1 - Tr) * (phase[hit] * 0.62 + mie[hit] * 0.5) * 255 * 1.0 * sun_t
        col[hit] = gnd * gain
    # sun disc
    ang = np.arccos(np.clip(cosg, -1, 1))
    disc = np.clip((math.radians(0.55) - ang) / math.radians(0.15), 0, 1) * (~hit)
    col = col + (SUN * 3.0 - col) * disc[:, None]
    glare = np.exp(-ang / 0.05) * 160 * np.exp(-h / 9000.0 * 0) * (~hit)
    col = col + SUN * (glare / 255.0)[:, None] * 0.6
    if h > 15000:                                           # a few stars come out above the bright blue
        k = np.clip((h - 15000) / 15000, 0, 1)
        az = np.arctan2(D[:, 1], D[:, 0]); sv = sample(noise(11, 0.0), az / (2 * math.pi) * 3, e / math.pi * 3)
        lum = col.mean(1)
        star = np.clip((sv - 2.5) * 1.3, 0, 1) * (~hit) * np.clip(1 - lum / 40, 0, 1) * k
        col = col + np.array([220, 228, 255.0]) * star[:, None]
    # soft filmic tone curve so the limb and clouds roll off
    col = 255 * (1 - np.exp(-col / 255 * 1.6)) / (1 - math.exp(-1.6))
    return np.clip(col, 0, 255).reshape(R_.h, R_.w, 3), D.reshape(R_.h, R_.w, 3)

def dip_deg(alt): return math.degrees(math.acos(RE / (RE + max(alt, 1.0))))
def horizon_km(alt): return math.sqrt((RE + alt) ** 2 - RE ** 2) / 1000.0

# standard atmosphere for the panels (same as ArduPilot's AP_Baro::get_air_density_for_alt_amsl band 0..47 km)
def isa(alt):
    """(T K, p Pa, rho kg/m^3) for geometric altitude alt m, ISA, troposphere/tropopause/stratosphere bands."""
    g, Rg = 9.80665, 287.05
    if alt < 11000: T = 288.15 - 0.0065 * alt; p = 101325 * (T / 288.15) ** (g / (Rg * 0.0065))
    elif alt < 20000: T = 216.65; p = 22632.1 * math.exp(-g * (alt - 11000) / (Rg * T))
    else: T = 216.65 + 0.001 * (alt - 20000); p = 5474.89 * (T / 216.65) ** (-g / (Rg * 0.001))
    return T, p, p / (Rg * T)
