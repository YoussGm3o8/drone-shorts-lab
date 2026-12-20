"""Planar touchdown model of an Ice-Dart style lander on a steep ice slope (my own model, not the Sherbrooke team's code).

Bodies: a 2.65 kg frame (x, z, pitch) and two legs (uphill, downhill) pinned at the hips by stiff penalty joints.
Each hip has a torque law:
  washer stack: Coulomb friction torque T_f set by the servo clamp (T_f = mu_w * F_clamp * r_eff * n_faces)
                plus a weak torsion spring that only resets the leg after landing
  plain spring: a stiff torsion spring with light damping, same travel
Feet: penalty contact on the slope with spines that bite only while the leg is compressed
(downhill spine strong, uphill spine weaker), otherwise steel on ice.
Motors: hold attitude and a constant descent speed until the first foot touches, then reverse thrust
for a short pulse (pushes the frame into the ice), then off.
Everything is in SI units; the slope rises toward +x and passes through the origin."""
import math
import numpy as np

G = 9.81

def run(variant='washer', v_desc=5.0, slope_deg=60.0, t_end=3.0, dt=2e-5, rev=None, t_rev=0.30, T_f=None,
        k_spring=None, x0=-0.45, h0=1.4, log_hz=1000, mu_spine=(2.6, 1.2), mu_ice=0.10, F_dep=30.0):
    s = math.radians(slope_deg)
    n = np.array([-math.sin(s), math.cos(s)]); tg = np.array([math.cos(s), math.sin(s)])   # surface normal, uphill tangent
    m, I = 2.65, 0.032
    mL, L = 0.035, 0.24; IL = mL * L * L / 12; IH = mL * L * L / 3
    a0, a_max, a_min = math.radians(25), math.radians(68), math.radians(-5)
    hip = [np.array([0.11, -0.025]), np.array([-0.11, -0.025])]; sg = [1.0, -1.0]      # 0 = uphill leg (+x), 1 = downhill
    if variant == 'washer':
        Tf = 13.0 if T_f is None else T_f; k = 1.2 if k_spring is None else k_spring; c_j = 0.02
    else:
        Tf = 0.0; k = 60.0 if k_spring is None else k_spring; c_j = 0.15
    R_rev = (0.55 * m * G) if rev is None else rev
    KP, CP = 4e5, 300.0           # hip pin penalty
    KC, CC = 6e4, 700.0           # foot / frame contact penalty
    # start: level, hovering descent, feet clear of the slope
    zc = x0 * math.tan(s) + h0
    xb = np.array([x0, zc]); vb = np.array([0.0, -v_desc]); th = 0.0; wb = 0.0
    legs = []
    for i in range(2):
        ph = th + sg[i] * a0; d = np.array([math.sin(ph), -math.cos(ph)])
        H = xb + hip[i]; legs.append(dict(c=H + d * L / 2, v=vb.copy(), ph=ph, w=0.0))
    def rot(a, p): c, sn = math.cos(a), math.sin(a); return np.array([c * p[0] - sn * p[1], sn * p[0] + c * p[1]])
    def cross(r, f): return r[0] * f[1] - r[1] * f[0]
    body_pts = [np.array([0.13, 0.03]), np.array([-0.13, 0.03]), np.array([0.10, -0.045]), np.array([-0.10, -0.045])]
    t = 0.0; t_touch = None; nlog = int(round(1 / (log_hz * dt))); step = 0
    out = {k_: [] for k_ in ('t', 'x', 'z', 'th', 'a0', 'a1', 'N0', 'N1', 'F0', 'F1', 'T0', 'T1', 'heat', 'ke', 'thrust', 'spine0', 'spine1', 'slip0', 'slip1', 'hit')}
    heat = 0.0; hit = 0.0
    while t < t_end:
        F = np.array([0.0, -m * G]); tau = 0.0
        # motors
        if t_touch is None:
            T = m * (G + 6.0 * (-v_desc - vb[1])) / max(math.cos(th), 0.5); tau += -6.0 * th - 0.6 * wb
        elif t - t_touch < t_rev: T = -R_rev
        else: T = 0.0
        F += T * np.array([-math.sin(th), math.cos(th)])
        info = []
        for i, lg in enumerate(legs):
            d = np.array([math.sin(lg['ph']), -math.cos(lg['ph'])])
            r_h = rot(th, hip[i]); H = xb + r_h; vH = vb + wb * np.array([-r_h[1], r_h[0]])
            r_t = -d * L / 2; Ptop = lg['c'] + r_t; vP = lg['v'] + lg['w'] * np.array([-r_t[1], r_t[0]])
            Fp = KP * (H - Ptop) + CP * (vH - vP)
            fL = np.array([0.0, -mL * G]) + Fp; tL = cross(r_t, Fp)
            F -= Fp; tau -= cross(r_h, Fp)
            # hip torque law on relative angle a = sg*(ph - th)
            a = sg[i] * (lg['ph'] - th); ad = sg[i] * (lg['w'] - wb)
            tf = max(-Tf, min(Tf, -IH * ad / dt))   # Coulomb friction, stick when it can (stable stick-slip)
            tj = -k * (a - a0) + tf - c_j * ad
            if a > a_max: tj -= 400 * (a - a_max) + 4 * ad
            if a < a_min: tj += 400 * (a_min - a) - 4 * ad * (ad < 0)
            tL += sg[i] * tj; tau -= sg[i] * tj
            heat += abs(tf * ad) * dt + c_j * ad * ad * dt
            # foot contact
            r_f = d * L / 2; pf = lg['c'] + r_f; vf = lg['v'] + lg['w'] * np.array([-r_f[1], r_f[0]])
            pen = -float(n @ pf); N = 0.0; Ft = 0.0; spine = False; vt = float(tg @ vf)
            if pen <= 0:
                lg['air'] = lg.get('air', 0.0) + dt
                if lg['air'] > 0.02: lg['sp'] = False   # off the ice: spines spring back in
            if pen > 0:
                N = max(0.0, KC * pen - CC * float(n @ vf))
                lg['air'] = 0.0
                if N > F_dep or abs(a - a0) > math.radians(4): lg['sp'] = True   # gear loads up: spines pushed out
                spine = lg.get('sp', False)
                mu = (mu_spine[0] if vt < 0 else mu_spine[1]) if spine else mu_ice
                Ft = max(-mu * N, min(mu * N, -mL * vt / dt))
                fc = N * n + Ft * tg; fL += fc; tL += cross(r_f, fc)
                if t_touch is None: t_touch = t
            info.append((a, N, Ft, tj, spine, vt))
            lg['v'] += fL / mL * dt; lg['w'] += tL / IL * dt
        for bp in body_pts:   # frame hitting the ice
            r = rot(th, bp); p = xb + r; pen = -float(n @ p)
            if pen > 0:
                vp = vb + wb * np.array([-r[1], r[0]]); N = max(0.0, KC * pen - CC * float(n @ vp)); vt = float(tg @ vp)
                fc = N * n - 0.15 * N * math.tanh(vt / 0.05) * tg; F += fc; tau += cross(r, fc); hit = max(hit, N)
        vb += F / m * dt; wb += tau / I * dt
        xb += vb * dt; th += wb * dt
        for lg in legs: lg['c'] += lg['v'] * dt; lg['ph'] += lg['w'] * dt
        if step % nlog == 0:
            ke = 0.5 * m * vb @ vb + 0.5 * I * wb * wb
            vals = dict(t=t, x=xb[0], z=xb[1], th=th, a0=info[0][0], a1=info[1][0], N0=info[0][1], N1=info[1][1], F0=info[0][2], F1=info[1][2],
                        T0=info[0][3], T1=info[1][3], heat=heat, ke=ke, thrust=T, spine0=info[0][4], spine1=info[1][4], slip0=info[0][5], slip1=info[1][5], hit=hit)
            for k_, v_ in vals.items(): out[k_].append(v_)
        t += dt; step += 1
    o = {k_: np.array(v_) for k_, v_ in out.items()}
    o['t_touch'] = t_touch; o['slope'] = slope_deg; o['L'] = L; o['hip'] = hip; o['variant'] = variant; o['Tf'] = Tf; o['k'] = k
    return o

def summary(o):
    t, tt = o['t'], o['t_touch']
    after = t > tt
    # clearance of the body centre from the slope, along the normal
    s = math.radians(o['slope']); nn = np.array([-math.sin(s), math.cos(s)])
    clr = -math.sin(s) * o['x'] + math.cos(s) * o['z']
    vn = np.gradient(clr, t)
    bounce = clr[after].max() - clr[after][:50].min() if after.any() else 0
    slide = (math.cos(s) * o['x'] + math.sin(s) * o['z'])
    return dict(t_touch=round(tt, 3), clr_end=round(clr[-1], 3), max_rebound_up_speed=round(float(vn[after].max()), 2),
                slide_m=round(float(slide[-1] - slide[np.searchsorted(t, tt)]), 3), heat_J=round(float(o['heat'][-1]), 1),
                a_end=(round(math.degrees(o['a0'][-1]), 1), round(math.degrees(o['a1'][-1]), 1)), frame_hit_N=round(float(o['hit'][-1]), 1),
                th_end=round(math.degrees(o['th'][-1]), 1))

if __name__ == '__main__':
    import sys, time
    for var in sys.argv[1:] or ['washer', 'spring']:
        t0 = time.time(); o = run(var, t_end=2.2); print(var, summary(o), '%.1fs' % (time.time() - t0))
