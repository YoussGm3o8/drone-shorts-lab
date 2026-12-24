"""Ska with a trombone tune. While the plane goes backwards, the recording really runs backwards, and it turns round when the plane does."""
from music import *
def song(dur, c):
    s = Song.fit(c['pass'], 15, 152, key='Bb'); b = s.beat_at; D = s.drop_bar; N = int(np.ceil(b(dur) / 4)) + 1
    gt = s.part('guitar', 27, 88, 88, 30); og = s.part('organ', 16, 70, 40, 34); ba = s.part('bass', 33, 108, 64, 8); tb = s.part('bone', 57, 104, 54, 40); tp = s.part('trumpet', 56, 92, 74, 40); sx = s.part('sax', 66, 88, 44, 36); dr = s.drums(KIT_ROOM, 106, 22)
    P = [0, 5, 3, 4]; H = int(np.ceil(b(c['park']) / 4 - .2)); W = int(np.ceil(b(c['more']) / 4 - .2)); X = b(c['fix']); F = int(np.ceil(X / 4))
    T = [[(0, .5, 4), (.5, .5, 4), (1, .5, 5), (1.5, 1, 7), (2.5, .5, 5), (3, 1, 4)], [(0, .5, 2), (.5, 1, 4), (1.5, .5, 2), (2, 2, 0)], [(0, .5, 3), (.5, .5, 3), (1, .5, 4), (1.5, 1, 5), (2.5, .5, 7), (3, 1, 5)], [(0, 1.5, 4), (1.5, .5, 3), (2, 1, 1), (3, 1, 4)]]
    for k in range(N):
        q = k * 4; r = P[k % 4]; full = k >= D or k < H; park = H <= k < W; pre = b(c['param']) <= q < X
        for i in range(4): gt.chord(q + i + .5, .22, [s.deg(r + d, 1) for d in (0, 2, 4)], 92 if full else 68 if not park else 58); (og.chord(q + i + .5, .2, [s.deg(r + d, 0) for d in (0, 2, 4)], 80) if not park else None)
        if not park and not pre: [ba.n(q + i, .85, s.deg(r + d, -2), 104 if full else 92) for i, d in enumerate((0, 2, 4, 5) if k % 2 else (0, 4, 2, 1))]
        elif park: ba.n(q, 1.5, s.deg(r, -2), 84)
        for x, l, n in T[k % 4]:
            if full: tb.n(q + x, l * .9, s.deg(n, -1), 108); tp.n(q + x, l * .9, s.deg(n, 0), 100); sx.n(q + x, l * .9, s.deg(n + 2, -1), 84)
            elif not park and not pre: tb.n(q + x, l * .85, s.deg(n, -1), 96)
            elif park and k % 2 == 0: sx.n(q + x, l * .8, s.deg(n, 0), 62)
        if pre: continue
        if park: [dr.n(q + i, .2, RIM, 60) for i in (1, 3)]; [dr.n(q + i * .5, .1, HHC, 50) for i in range(8)]; continue
        [dr.n(q + i, .2, KICK, 112 if full else 92) for i in (0, 2)]; [dr.n(q + i, .2, SNARE, 110 if full else 88) for i in (1, 3)]; [dr.n(q + i * .5, .1, HHO if i % 2 and full else HHC, 84 if i % 2 else 60) for i in range(8)]
    B = D * 4 - 4; [dr.n(B + i * .25, .12, SNARE if i % 4 < 2 else TOMM, 70 + 3 * i) for i in range(16)]
    dr.n(D * 4, 2, CRASH, 118); s.cue(D * 4, 'impact', amp=.22); s.cue(D * 4, 'riser', beats=6, amp=.08)
    a = np.asarray(s.render(dur, fade_out=1.0)).copy(); R = 48000
    def rev(t0, t1):
        i, j = int(t0 * R), int(min(t1, dur) * R); x = a[i:j][::-1].copy(); f = np.minimum(1, np.minimum(np.arange(j - i), np.arange(j - i)[::-1]) / 700)[:, None]; a[i:j] = x * f
    rev(0, c['park']); rev(c['more'] + 1.5, c['fix'] + 2.0)
    return a * np.interp(np.arange(len(a)) / R, [0, c['park'] - .05, c['park'], c['more'], c['param'] - .1, c['param'], c['fix'], c['fix'] + 2, c['pass'] - .1, c['pass'], dur], [.85, .85, .5, .6, .85, .55, .6, .75, .9, 1.15, 1.1])[:, None]
