"""The slot course for the ROV: where each panel stands (metres north) and which way round the sub goes through (roll, pitch, yaw deg)."""
import numpy as np
DEPTH = 5.0; V = .7
PANELS = [(5, 0, 0, 0, 'flat'), (9.5, 90, 0, 0, 'side'), (14, 45, 0, 0, 'diag'), (18.5, 180, 0, 0, 'upside down'), (23, 0, -90, 0, 'nose down'), (27.5, 60, 0, 90, 'sideways and tilted')]
TW0, TW1, TURN = 33.0, 38.0, 360.0          # corkscrew tunnel: from, to, how far it twists
END = 41.0
def qm(a, b):
    w, x, y, z = a; W, X, Y, Z = b
    return np.array([w*W-x*X-y*Y-z*Z, w*X+x*W+y*Z-z*Y, w*Y-x*Z+y*W+z*X, w*Z+x*Y-y*X+z*W])
def qax(ax, deg): h = np.radians(deg)/2; q = np.zeros(4); q[0] = np.cos(h); q[1+ax] = np.sin(h); return q
def rpy(r, p, y): return qm(qm(qax(2, y), qax(1, p)), qax(0, r))
def panel_q(r, p, y):
    """the tilt is about the way of travel (north) for every panel, so a hole is the outline turned in its own plane"""
    return qm(qax(0, r), rpy(0, p, y))
def slerp(a, b, u):
    d = float(a@b)
    if d < 0: b = -b; d = -d
    if d > .9999: q = a+(b-a)*u; return q/np.linalg.norm(q)
    t = np.arccos(d); return (np.sin((1-u)*t)*a+np.sin(u*t)*b)/np.sin(t)
def ref_q(n):
    """attitude for a place along the course: holds within .75 m of a panel, turns in between"""
    K = [(-2, rpy(0, 0, 0))]+[(p[0], panel_q(*p[1:4])) for p in PANELS]
    if n >= TW0: return qax(0, TURN*np.clip((n-TW0)/(TW1-TW0), 0, 1))
    K.append((TW0, rpy(0, 0, 0)))
    for (a, qa), (b, qb) in zip(K, K[1:]):
        if a <= n <= b:
            u = np.clip((n-a-.75)/(b-a-1.5), 0, 1); return slerp(qa, qb, u*u*(3-2*u))
    return K[0][1]
