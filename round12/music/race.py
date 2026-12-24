"""Surf rock. A lone twangy guitar over a ticking hat on the start line, the whole band on GO, a half-time groove while the quad works for it, full speed again for the finish."""
from music import *
def song(dur, c):
    s = Song.fit(c['go'] + .7, 3, 172, key='E', minor=True); b = s.beat_at; D = s.drop_bar; N = int(np.ceil(b(dur) / 4)) + 1; hq = b(c['quad']); hp = b(c['plane']); hf = b(c['half']); h3 = b(c['fin3']); w = b(c['fin3'] + 2.6)
    ld = s.part('twang', 27, 104, 44, 58); rh = s.part('rhythm', 28, 84, 92, 30); bs = s.part('bass', 34, 104, 64, 8); og = s.part('organ', 16, 74, 74, 40); tr = s.part('trumpets', 56, 90, 54, 46); dr = s.drums(KIT_ROOM, 112, 22)
    P = [0, 0, 5, 6, 0, 0, 3, 4]; T = [[(0, .5, 0), (.5, .5, 0), (1, .5, 2), (1.5, .5, 3), (2, 1, 4), (3, .5, 3), (3.5, .5, 2)], [(0, 1.5, 0), (1.5, .5, -1), (2, 2, 0)], [(0, .5, 5), (.5, .5, 5), (1, .5, 7), (1.5, .5, 5), (2, 1, 4), (3, 1, 2)], [(0, 1.5, 3), (1.5, .5, 2), (2, 2, 1)]]
    for k in range(N):
        q = k * 4; full = k >= D; j = (k - D) % 8 if full else k % 8; r = P[j]; slow = hq - .2 <= q < hp - .2 or hf - .2 <= q < w - 4
        for x, l, n in T[j % 4]:
            if not full and k == D - 1 and x >= 2: continue
            if not slow: ld.n(q + x, l * .9, s.deg(n, 0), 104 if full else 78)
            if full and not slow and q >= b(c['fin1']) - .2: tr.n(q + x, l * .85, s.deg(n + 2, 0), 84)
        if slow: [ld.n(q + x, .3, s.deg(r + d, 0), 74) for x, d in ((0, 0), (1.5, 2), (3, 4))]
        if full:
            [bs.n(q + i * .5, .42, s.deg(r + (0, 0, 4, 0, 2, 2, 4, 4)[i], -2), 104 if i % 2 == 0 else 86) for i in range(0, 8, 2 if slow else 1)]
            if not slow: [rh.chord(q + x, .16, [s.deg(r + d, 0) for d in (0, 2, 4)], 78) for x in (.5, 1.5, 2.5, 3.5)]
            og.chord(q, 3.8, [s.deg(r + d, 0) for d in (0, 2, 4)], 58)
            if slow: dr.n(q, .2, KICK, 100); dr.n(q + 2, .2, RIM, 92); [dr.n(q + x, .1, HHC, 60) for x in range(4)]
            else: [dr.n(q + x, .2, KICK, 110) for x in (0, 1.5, 2)]; [dr.n(q + x, .2, SNARE, 108) for x in (1, 3)]; dr.n(q + 3.5, .2, SNARE, 78); [dr.n(q + i * .5, .1, RIDE, 86 if i % 2 == 0 else 66) for i in range(8)]
        else: [dr.n(q + x, .1, HHC, 62) for x in range(4)]
    for B in (D * 4, round(hp / 4) * 4, round(w / 4) * 4): [dr.n(B - 2 + i * .25, .12, (TOMH if i < 3 else TOML) if 'TOMH' in globals() else TOML, 84 + 4 * i) for i in range(8)]; dr.n(B, 2, CRASH, 116)
    s.cue(D * 4, 'riser', beats=5, amp=.08); s.cue(D * 4, 'impact', amp=.2); a = np.asarray(s.render(dur, fade_out=1.0)); g = c['go'] + .7
    return a * np.interp(np.arange(len(a)) / 48000, [0, g - .1, g, c['quad'], c['quad'] + .3, c['plane'] - .2, c['plane'], c['half'], c['half'] + .3, c['fin3'] + 2.4, c['fin3'] + 2.6, dur], [.55, .6, 1.1, 1.05, .62, .62, 1.05, 1.1, .55, .6, 1.15, 1.1])[:, None]
