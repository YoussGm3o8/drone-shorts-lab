"""A disco band that is powered by the engines: every time the engines stop, the band stops with them (only a lonely tuba is left). With the fix it plays on."""
from music import *
def song(dur, c):
    s = Song.fit(c['both'], 14, 122, key='A', minor=True); b = s.beat_at; N = int(np.ceil(b(dur) / 4)) + 1; hb = b(c['both']); P = [0, 5, 2, 6]
    gt = s.part('guitar', 28, 90, 96, 26); st = s.part('strings', 48, 84, 36, 46); bs = s.part('bass', 36, 112, 64, 8); br = s.part('brass', 61, 100, 54, 34); ld = s.part('lead', 81, 72, 76, 40); dr = s.drums(KIT_POWER, 116, 16)
    T = [[(0, .75, 4), (1, .5, 4), (1.5, .5, 5), (2, 1, 4), (3.5, .5, 2)], [(0, .75, 3), (1, .5, 3), (1.5, .5, 4), (2, 1.5, 2)], [(0, .75, 4), (1, .5, 4), (1.5, .5, 6), (2, 1, 7), (3.5, .5, 6)], [(0, .5, 5), (.75, .5, 4), (1.5, .5, 3), (2, 1.5, 1)]]
    for k in range(N):
        q = k * 4; r = P[k % 4]; full = q >= hb - .5
        [bs.n(q + i * .5, .42, s.deg(r, -2) + (12 if i % 2 else 0), 108) for i in range(8)]
        [gt.chord(q + x, .14, [s.deg(r + d, 0) for d in (0, 2, 4)], 88) for x in (.5, .75, 1.5, 2.5, 2.75, 3.5)]
        st.chord(q, 3.8, [s.deg(r + d, 0) for d in (0, 2, 4)] + [s.deg(r, 1)], 78 if full else 62)
        [dr.n(q + x, .2, KICK, 114) for x in range(4)]; [dr.n(q + x, .2, SNARE, 104) for x in (1, 3)]; [dr.n(q + x + .5, .2, HHO, 82) for x in range(4)]; [dr.n(q + i * .25, .1, HHC, 60) for i in range(16)]
        if k % 2 == 1 or full: [ld.n(q + x, l * .9, s.deg(d, 1), 88) for x, l, d in T[k % 4]]
        if full or k % 4 == 3: br.chord(q, .4, [s.deg(r + d, 0) for d in (0, 2, 4)], 104); br.chord(q + 1.5, .3, [s.deg(r + d, 0) for d in (0, 2, 4)], 98); br.chord(q + 2.5, .8, [s.deg(r + d, 0) for d in (0, 2, 4)], 100)
    for B in (0, round(hb / 4) * 4): dr.n(B, 2, CRASH, 112)
    s.cue(hb, 'riser', beats=6, amp=.07); a = np.asarray(s.render(dur, fade_out=.5)); t = np.arange(len(a)) / 48000
    # the gate: the band follows the engines, down like a tape that loses power
    g = np.ones(len(a)); ev = sorted((v, k[-1] == '+') for k, v in c.items() if k[0] == 'g' and k[-1] in '+-'); on = True; last = 0
    blk = [('hook', 'up'), ('done', 'loop'), ('loop', 'plot'), ('plot', 'why')]
    for x, y in blk:
        E = [e for e in ev if c[x] <= e[0] < c[y]]; st0 = not E[0][1]; cur = st0; p = c[x]
        for v, o in E + [(c[y], None)]:
            if not cur: g[(t >= p) & (t < v)] = 0
            p, cur = v, o
    m = g[:]; k = int(.02 * 48000); m = np.convolve(m, np.ones(k) / k, 'same'); out = a * m[:, None]
    for x, y in blk:      # tape stop at each cut
        for v, o in [e for e in ev if c[x] <= e[0] < c[y] and not e[1]]:
            i = int(v * 48000); D = int(.30 * 48000 if x != 'plot' else .12 * 48000); u = np.arange(D) / D; pos = i + np.cumsum(1 - u); pos = np.clip(pos, 0, len(a) - 2); j = pos.astype(int); f = (pos - j)[:, None]; z = (a[j] * (1 - f) + a[j + 1] * f) * (1 - u ** 3)[:, None]; e = min(len(out), i + D); out[i:e] = z[:e - i]
    vol = np.interp(t, [0, c['why'] - .05, c['why'], c['both'] - .05, c['both'], dur], [.95, .95, .55, .60, 1.1, 1.1]); return out * vol[:, None]
