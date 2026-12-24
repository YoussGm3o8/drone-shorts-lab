"""Cat and mouse jazz. A walking bass and finger snaps while the antenna stares, muted trumpet and brushes when the plane tries to get away, a full big band shout when it goes overhead, one last snap."""
from music import *
def song(dur, c):
    s = Song.fit(c['far'], 4, 126, key='D', minor=True); b = s.beat_at; D = s.drop_bar; N = int(np.ceil(b(dur) / 4)) + 1; ci = b(c['circle']); ov = b(c['over']); sh = b(c['over'] + 2.4); en = b(c['end'] + .5)
    bs = s.part('upright', 32, 112, 60, 14); vb = s.part('vibes', 11, 92, 84, 44); mt = s.part('muted', 59, 96, 50, 40); br = s.part('brass', 61, 104, 70, 34); sx = s.part('saxes', 66, 88, 44, 30); pn = s.part('piano', 0, 80, 30, 26); dr = s.drums(KIT_ROOM, 104, 24)
    P = [0, 0, 3, 4, 0, 5, 1, 4]; W = [(0, 2, 4, 5), (0, -1, -2, 1), (0, 1, 2, 4), (0, 2, 1, -1)]; T = [[(0, .67, 4), (.67, .33, 3), (1, 1, 4), (2.67, .33, 2), (3, 1, 0)], [(1.67, .33, 0), (2, .67, 2), (2.67, .33, 3), (3, 1, 2)], [(0, .67, 5), (.67, .33, 4), (1, .67, 3), (1.67, .33, 2), (2, 1.5, 3)], [(1, .67, 4), (1.67, .33, 6), (2, .67, 5), (2.67, 1, 4)]]
    for k in range(N):
        q = k * 4; full = q >= sh - .3; j = k % 8; r = P[j]; hush = ov - .3 <= q < sh - .3
        for x in range(4):
            if q + x > b(dur) - 1.5: break
            if not hush: bs.n(q + x, .9, s.deg(r + W[j % 4][x], -2), 104 if x % 2 == 0 else 92)
        if hush: [bs.n(q + x, .3, s.deg(0, -2), 90) for x in (0, .67)]; [dr.n(q + i / 3, .1, SNARE, 44 + 3 * i) for i in range(12)]; continue
        [dr.n(q + x, .2, CLAP if k < D else HHP, 84 if k < D else 66) for x in (1, 3)]
        if k >= D: [dr.n(q + x, .3, RIDE, v) for x, v in ((0, 78), (1, 86), (1.67, 60), (2, 78), (3, 86), (3.67, 60))]; [dr.n(q + x, .1, RIM, 58) for x in (1.67,)]
        if k >= 1 and not full: [(vb if (k // 4) % 2 == 0 or k < D else mt).n(q + x, l * .9, s.deg(n, 0), 88) for x, l, n in T[j % 4]]
        if q >= ci - .3 and not full: [pn.chord(q + x, .25, [s.deg(r + d, -1) for d in (2, 4, 6)], 76) for x in (.67, 2.67)]; [sx.n(q + x, l, s.deg(n, -1), 64) for x, l, n in ((0, 3.6, r),)]
        if full:
            for x, l, n in T[j % 4]: br.chord(q + x, l * .8, [s.deg(n + d, 0) for d in (0, 2, 4)], 106); sx.n(q + x, l * .8, s.deg(n, 0), 96)
            [dr.n(q + x, .2, KICK, 104) for x in (0, 2)]; [dr.n(q + x, .2, SNARE, 106) for x in (1, 3)]
    dr.n(sh, 2, CRASH, 118); dr.n(en, 2, CRASH, 100); s.cue(sh, 'riser', beats=6, amp=.08); s.cue(sh, 'impact', amp=.16)
    a = np.asarray(s.render(dur, fade_out=.8)); return a * np.interp(np.arange(len(a)) / 48000, [0, c['far'] - .1, c['far'], c['pass'], c['over'], c['over'] + .3, c['over'] + 2.3, c['over'] + 2.45, dur], [.62, .66, .9, .95, .95, .5, .7, 1.2, 1.1])[:, None]
