"""A flock of sheep after Strombom et al. 2014 (heuristics for herding): they keep off each other, bunch up and run from what scares them, copy their neighbours. Fences are line segments."""
import numpy as np
PEN = (56.0, 12.0, 11.0, 2.1)                      # south fence at n, half width, depth, half gate
def fences():
    n0, w, dp, g = PEN
    return np.array([[n0, -w, n0, -g], [n0, g, n0, w], [n0, -w, n0 + dp * 2, -w], [n0, w, n0 + dp * 2, w], [n0 + dp * 2, -w, n0 + dp * 2, w], [n0, -g, n0 - 9, -g - 7.5], [n0, g, n0 - 9, g + 7.5]], float)
class Flock:
    def __init__(self, N=40, seed=4, c=(8, 0), spread=(8, 13)):
        r = np.random.default_rng(seed); self.r = r; self.N = N; self.F = fences()
        P = []
        while len(P) < N:
            q = np.array([c[0] + r.normal() * spread[0], c[1] + r.normal() * spread[1]])
            if abs(q[0] - c[0]) < 16 and abs(q[1]) < 26 and all(np.hypot(*(q - k)) > 1.7 for k in P): P.append(q)
        self.p = np.array(P); self.h = r.uniform(-np.pi, np.pi, N); self.s = np.zeros(N); self.fear = r.uniform(.9, 1.15, N); self.fear[0] = .34      # number 0 is the stubborn one
        self.gr = r.uniform(0, 8, N); self.gv = np.zeros(N); self.t = 0; self.lat = np.zeros(N, bool)
    def inpen(self): n0, w, dp, g = PEN; return (self.p[:, 0] > n0 + .3) & (abs(self.p[:, 1]) < w)
    def step(self, dt, dr, alt, closed=False):
        p, N = self.p, self.N; self.t += dt; D = p[:, None] - p[None]; d = np.hypot(D[..., 0], D[..., 1]) + np.eye(N) * 99 + 1e-6
        inp = self.inpen(); R = 13.0 * self.fear * np.clip((11 - alt) / 6, 0, 1); e = p - dr; de = np.hypot(e[:, 0], e[:, 1]) + 1e-6; pan = np.clip(1.25 * (1 - de / np.maximum(R, .1)), 0, 1)
        near = d < 1.25; rep = (D / d[..., None] * (np.clip(1.25 - d, 0, 1.25) / 1.25 * near)[..., None]).sum(1)
        nb = (d < 5) & (inp[:, None] == inp[None]); nn = np.maximum(nb.sum(1), 1); vs = (nb * self.s[None]).sum(1) / nn; Hx = (nb * (np.cos(self.h) * self.s)[None]).sum(1) / nn; Hy = (nb * (np.sin(self.h) * self.s)[None]).sum(1) / nn
        out = ~inp; gc = p[out].mean(0) if out.any() else p.mean(0); tc = gc - p; tc /= np.hypot(tc[:, 0], tc[:, 1])[:, None] + 1.5
        copy = np.clip(vs / 1.6, 0, 1) * np.clip(self.fear, 0, 1) ** 2; act = np.maximum(pan, copy * .85)
        f = 1.35 * (e / de[:, None]) * pan[:, None] + .75 * tc * act[:, None] * out[:, None] + 2.0 * rep + .55 * np.c_[Hx, Hy] * copy[:, None]
        # gate: whoever is in the funnel sees the opening
        n0, w, dp, g = PEN; fun = out & (p[:, 0] > n0 - 11) & (abs(p[:, 1]) < g + 8) ; to = np.c_[n0 + 5 - p[:, 0], -p[:, 1] * 1.25]; to /= np.hypot(to[:, 0], to[:, 1])[:, None]; f += 1.0 * to * (fun * act)[:, None]
        deep = inp & (p[:, 0] < n0 + 8); f[:, 0] += deep * .9; act = np.maximum(act, deep * .6)
        # fences push back
        for a in self.F:
            A, B = a[:2], a[2:]; u = np.clip(((p - A) @ (B - A)) / ((B - A) @ (B - A)), 0, 1); c = A + u[:, None] * (B - A); q = p - c; dd = np.hypot(q[:, 0], q[:, 1]) + 1e-6; f += (q / dd[:, None]) * (2.4 * np.clip(1.1 - dd, 0, 1.1) / 1.1)[:, None]
        if closed: q = p[:, 0] - n0; f[:, 0] += np.where(inp & (q < 1.2), 2, 0)
        # grazing: mostly standing, a few steps now and then
        self.gr -= dt; new = self.gr < 0; self.gr[new] = self.r.uniform(2, 9, new.sum()); self.gv[new] = np.where(self.r.random(new.sum()) < .35, .35, 0); th = self.h + np.where(new & (self.gv > 0), self.r.normal(0, .7, N), 0)
        calm = (act < .08) & (np.hypot(*rep.T) < .15); L = np.hypot(f[:, 0], f[:, 1]); want = np.where(calm, th, np.arctan2(f[:, 1], f[:, 0])); sp = np.where(calm, self.gv, np.clip(L, 0, 1.1) * (0.5 + 3.4 * act * np.clip(self.fear + .35, 0, 1)))
        dh = (want - self.h + np.pi) % (2 * np.pi) - np.pi; self.h += np.clip(dh, -3.4 * dt, 3.4 * dt) * np.clip(.35 + sp, 0, 1); sp *= np.clip(np.cos(dh), .12, 1); self.s += np.clip(sp - self.s, -4 * dt, 2.6 * dt); st = np.c_[np.cos(self.h), np.sin(self.h)] * self.s[:, None] + .35 * rep; q = p + st * dt
        # nobody walks through wood
        for a in self.F:
            A, B = a[:2], a[2:]; n = np.array([-(B - A)[1], (B - A)[0]]); n /= np.hypot(*n); s0, s1 = (p - A) @ n, (q - A) @ n; u = ((q - A) @ (B - A)) / ((B - A) @ (B - A)); hit = (u > -.02) & (u < 1.02) & (abs(s1) < .42); q[hit] += (n[None] * (np.sign(s0) * .42 - s1)[:, None])[hit]
        if closed: b = inp & (q[:, 0] < n0 + .5); q[b, 0] = n0 + .5
        self.p = q
class Dog:
    """where the drone should be: behind the stray furthest out, or behind the flock"""
    def __init__(self): self.st = 'drive'; self.k = 0
    def target(self, F, dr):
        out = ~F.inpen(); out[0] &= out.sum() == 1; P = F.p[out]; goal = np.array([PEN[0] - 1, 0.0]); n0, w, dp, gg = PEN
        if not len(P): return None
        g = np.median(P, 0) if len(P) > 2 else P.mean(0); r = np.hypot(*(P - g).T); j = r.argmax(); lim = 1.2 * len(P) ** .5 + 2.2
        ew = gg + max(0, n0 - g[0]) * 7.5 / 9                                   # half width of the funnel where the flock is
        if g[0] > n0 - 11 and abs(g[1]) > ew: goal = np.array([g[0] - 14, g[1] * .9])     # stuck beside the funnel: bring them back out first
        if self.st == 'drive' and r[j] > lim * 1.35: self.st = 'collect'
        if self.st == 'collect' and r[j] < lim: self.st = 'drive'
        if self.st == 'collect' and len(P) > 1: u = (P[j] - g) / r[j]; self.k = j; T = P[j] + u * 4.2
        else: u = g - goal; u /= np.hypot(*u) + 1e-6; rr = ((P - g) @ u).max(); T = g + u * (rr + (3.6 if len(P) > 1 else 1.6)); w = np.array([-u[1], u[0]]); T = T + w * 3.4 * min(1, len(P) / 12) * np.sin(F.t * .8)
        return T
def offline(seed, gain=.8, acc=3.5, lag=.25, verbose=0):
    F = Flock(seed=seed); G = Dog(); dr = np.array([-14.0, 0.0]); alt = 10.; v = np.zeros(2); t = 0; dt = .05; q = [dr] * (int(lag / dt) + 1); n39 = 0
    while t < 260:
        T = G.target(F, dr)
        if T is None: return round(t), round(n39)
        if (~F.inpen()).sum() == 1 and not n39: n39 = t
        q.append(np.array(T)); T = q.pop(0); far = np.hypot(*(T - dr)); alt += np.clip((10.5 if far > 9 else 2.6) - alt, -3 * dt, 3 * dt); w = (T - dr) * gain; L = np.hypot(*w); w *= min(1, 9 / max(L, 1e-6)); v += np.clip(w - v, -acc * dt, acc * dt); dr = dr + v * dt; F.step(dt, dr, alt); t += dt
        if verbose and int(t / dt) % 200 == 0: o = ~F.inpen(); print(round(t), G.st, 'out', o.sum(), 'gc', F.p[o].mean(0).round(1), 'dr', dr.round(1), 'black', F.p[0].round(1))
    return None, int((~F.inpen()).sum())
if __name__ == '__main__':
    import sys; from concurrent.futures import ProcessPoolExecutor as X
    with X(2) as x:
        for sd in range(1, 11): print(sd, [f.result() for f in [x.submit(offline, sd, g, a) for g, a in ((.8, 3.5), (.6, 3), (1, 4))]], flush=True)
