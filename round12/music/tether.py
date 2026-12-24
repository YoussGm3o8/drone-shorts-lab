"""Disco funk that climbs one step every two bars, as the drone does. A snare build at full throttle, a hole when the cable goes, then the tune an octave up."""
from music import *
def song(dur, c):
    s = Song.fit(c['cut'] + 1.3, 13, 118, key='D', minor=True); b = s.beat_at; D = s.drop_bar; N = int(np.ceil(b(dur) / 4)) + 1; hc = b(c['climb']); he = b(c['even']); hs = b(c['stuck'] + 2.6); ct = D * 4
    cl = s.part('clav', 7, 88, 88, 24); bs = s.part('bass', 38, 104, 64, 8); st = s.part('strings', 48, 78, 54, 50); ld = s.part('lead', 80, 78, 72, 40); br = s.part('brass', 61, 88, 46, 40); dr = s.drums(KIT_ROOM, 112, 18)
    P = [0, 0, 5, 6]; T = [[(0, .5, 0), (.75, .5, 2), (1.5, .5, 4), (2.5, .5, 3), (3, .75, 2)], [(0, .5, 0), (.75, .5, 2), (1.5, 1, 4), (3, .5, 5), (3.5, .5, 4)]]
    for k in range(N):
        q = k * 4; after = q >= ct; up = 0 if after or q < hc - 1 else min(4, int((q - hc + 1) // 8) + 1); r = P[k % 4] % 7 + up; tight = hs - 2 < q < ct
        for x, l, n in T[k % 2]: (ld.n(q + x, l * .85, s.deg(n + up + (r - up if after else 0), 1 if after else 0), 92 if after or up else 76))
        [cl.chord(q + x, .16, [s.deg(r + d, 0) for d in (0, 2, 4)], 80 if i % 2 else 66) for i, x in enumerate((.5, 1.25, 2.5, 3.25))]
        [bs.n(q + i * .5, .34, s.deg(r, -2 if i % 2 == 0 else -1), 106 if i % 2 == 0 else 84) for i in range(8)]
        st.chord(q, 3.8, [s.deg(r + d, 0) for d in (0, 2, 4)], 50 + 8 * up)
        if q >= he - 2 or after: br.chord(q, .4, [s.deg(r + d, 0) for d in (0, 2, 4)], 96); br.chord(q + 1.5, .3, [s.deg(r + d, 0) for d in (0, 2, 4)], 84)
        if tight: [dr.n(q + i * .25, .1, SNARE, 50 + 3 * i) for i in range(16)]; [dr.n(q + x, .2, KICK, 108) for x in range(4)]
        elif k > 0 or True: [dr.n(q + x, .2, KICK, 110) for x in range(4)]; [dr.n(q + x, .2, SNARE, 100) for x in (1, 3)]; [dr.n(q + x, .1, HHC, 60) for x in range(4)]; [dr.n(q + x + .5, .2, HHO, 74) for x in range(4)]
    for B in (round(hc / 4) * 4, round(he / 4) * 4, ct + 4): dr.n(B, 2, CRASH, 110)
    s.cue(ct, 'riser', beats=8, amp=.08); s.cue(ct, 'impact', amp=.22); a = np.asarray(s.render(dur, fade_out=1.0)); g = c['cut'] + 1.3
    return a * np.interp(np.arange(len(a)) / 48000, [0, c['climb'] - .2, c['climb'], c['stuck'] + 2.6, g - .1, g + .02, g + 1.0, g + 1.1, dur], [.72, .72, .95, 1.05, 1.15, .12, .12, 1.15, 1.1])[:, None]
