"""Bossa nova on a beach bar, then a full samba once the glass stays full. Everything stops for the spill."""
from music import *
def song(dur, c):
    s = Song.fit(c['try2'], 12, 138, key='F', minor=False); b = s.beat_at; N = int(np.ceil(b(dur) / 4)) + 1; X = lambda k: b(c[k])
    gt = s.part('nylon', 24, 96, 78, 40); ba = s.part('bass', 32, 108, 60, 10); fl = s.part('flute', 73, 92, 50, 55); vb = s.part('vibes', 11, 78, 90, 50); br = s.part('brass', 61, 84, 64, 35); st = s.part('strings', 48, 62, 64, 70); dr = s.drums(KIT_BRUSH, 96, 22); dl = s.drums(KIT_ROOM, 104, 24)
    P = [[53, 57, 60, 64], [55, 58, 62, 65], [55, 58, 60, 64], [53, 57, 60, 62]]; R = [41, 43, 36, 41]
    T = [[(0, 1.5, 76), (1.5, .5, 74), (2, 1, 72), (3, 1, 69)], [(0, 1.5, 70), (1.5, .5, 72), (2, 1.5, 74), (3.5, .5, 77)], [(0, 1, 76), (1, .5, 74), (1.5, 1.5, 70), (3, 1, 67)], [(0, 3, 69)]]
    why, trick, t2, slow, three, land, spill, end = [X(k) for k in ('why', 'trick', 'try2', 'slow', 'three', 'land', 'spill', 'end')]
    for k in range(-1, N):
        q = k * 4; i = k % 4; ch = P[i]; hush = why - 1 <= q < trick - 1; build = trick - 1 <= q < t2 - .5; full = (t2 - .5 <= q < slow - 1) or (three - 1.5 <= q < land - .5); mid = slow - 1 <= q < three - 1.5; quiet = land - .5 <= q < end - .5; fin = q >= end - .5
        if quiet:
            if q < spill - 1: gt.chord(q, 3.5, ch, 60, strum=.05); [dr.n(q + j, .1, RIM, 46) for j in (1, 3)]
            else: st.chord(q, 4, [x + 12 for x in ch[:3]], 54); [vb.n(q + j, .8, 84 - int(j * 2) - 2 * (k % 2), 62) for j in (0, 1, 2, 3)]
            continue
        if hush: st.chord(q, 4, [x - 1 if j == 1 else x for j, x in enumerate(ch[:3])], 66); ba.n(q, 3, R[i], 80); [dr.n(q + j, .1, RIM, 50) for j in (0, 2)]; continue
        v = 100 if full or fin else 84 if build else 74
        for x in (0, 1, 1.5, 2.5, 3.5) if i % 2 == 0 else (.5, 1, 2, 3, 3.5): gt.chord(q + x, .35, ch, v * .82, strum=.02)
        ba.n(q, 1.4, R[i], v); ba.n(q + 1.5, .5, R[i] + 7, v * .9); ba.n(q + 2, 1.4, R[i] + 7, v); ba.n(q + 3.5, .5, R[i], v * .9)
        for j in range(8): dr.n(q + j * .5, .1, HHC, 44 + 18 * (j % 2) + 12 * full)
        for x in ((0, 1.5, 3) if i % 2 == 0 else (1, 2.5)): dr.n(q + x, .1, RIM, 72)
        for x, l, n in T[i]:
            if mid: vb.n(q + x, l, n, 80)
            elif not build: fl.n(q + x, l * .92, n + (0 if not full else 0), v)
            if full or fin: br.n(q + x, l * .8, n, 82); br.n(q + x, l * .8, n - 12, 88); vb.n(q + x, .4, n + 12, 70)
        if full or fin:
            for x in (0, 2): dl.n(q + x, .2, KICK, 108); dl.n(q + x + 1.5, .2, KICK, 88)
            for j in range(16): dl.n(q + j * .25, .08, 70, [92, 58, 66, 84][j % 4])
            for x in (.75, 1.5, 2.5, 3.25): dl.n(q + x, .15, 67 + (x > 2), 78)
            dl.n(q + 1, .2, SNARE, 82); dl.n(q + 3, .2, SNARE, 88)
        if build: st.chord(q, 4, [x + 12 for x in ch[:3]], 60 + 6 * (k - int(trick / 4)))
    for t0 in (t2, three): [dl.n(t0 - 2 + j * .25, .1, SNARE if j % 3 else TOMM, 60 + 6 * j) for j in range(8)]; dl.n(t0, 2, CRASH, 112); s.cue(t0, 'impact', amp=.18)
    s.cue(t2, 'riser', beats=5, amp=.07); dl.n(end, 2, CRASH, 104)
    a = np.asarray(s.render(dur, fade_out=1.0)).copy()
    return a * np.interp(np.arange(len(a)) / 48000, [0, c['why'] - .1, c['why'] + .2, c['trick'] - .1, c['try2'], c['slow'], c['three'], c['land'] - .1, c['land'] + .2, c['end'] - .1, c['end'] + .1, dur], [1.35, 1.35, .75, .8, 1.1, .95, 1.15, 1.15, .75, .6, 1.1, 1.1])[:, None]
