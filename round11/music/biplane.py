"""Cocky surf rock while it hovers, everything falls apart in the crash, detective vibes over the log, then the surf band comes back for the good flight."""
from music import *
def song(dur, c):
    s = Song.fit(c['again'], 11, 118, key='A', minor=True); b = lambda t: s.beat_at(t); D = s.drop_bar; N = int(np.ceil(b(dur) / 4)) + 1; cr = b(c['why'] - .05); wy = int(np.ceil(cr / 4 - .3))
    g = s.part('twang', 27, 104, 44, 60, 40); g2 = s.part('chug', 28, 78, 90, 25); bs = s.part('bass', 34, 112, 64, 8); vb = s.part('vibes', 11, 92, 80, 60); ub = s.part('upright', 32, 112, 60, 10); br = s.part('brass', 61, 76, 70, 40); dr = s.drums(KIT_ROOM, 110, 24)
    P = [0, 0, 3, 4]; lick = [[(0, .5, 0), (.5, .5, 0), (1, .5, 2), (1.5, .5, 4), (2, 1, 7), (3, .5, 6), (3.5, .5, 4)], [(0, .5, 5), (.5, .5, 4), (1, .5, 2), (1.5, .5, 4), (2, 2, 0)], [(0, .5, 3), (.5, .5, 3), (1, .5, 5), (1.5, .5, 7), (2, 1, 8), (3, .5, 7), (3.5, .5, 5)], [(0, .5, 4), (.5, .5, 6), (1, .5, 8), (1.5, .5, 6), (2, 1.8, 4)]]
    def surf(k, j, lim=1e9, big=False):
        q = k * 4; d = P[j % 4]
        for i in range(8):
            if q + i * .5 >= lim: continue
            bs.n(q + i * .5, .42, s.deg(d + (0, 0, 4, 0, 0, 2, 4, 2)[i], -2), 102 if i % 2 == 0 else 86); dr.n(q + i * .5, .1, RIDE if big else HHC, 64 + 10 * (i % 2 == 0)); g2.chord(q + i * .5, .2, [s.deg(d, -1), s.deg(d + 4, -1)], 72)
        for x in (0, 2, 2.5):
            if q + x < lim: dr.n(q + x, .2, KICK, 104)
        for x in (1, 3, 3.5) if j % 2 else (1, 3):
            if q + x < lim: dr.n(q + x, .2, SNARE, 104)
        for x, l, n in lick[j % 4]:
            if q + x < lim: g.n(q + x, l * .95, s.deg(n, 0), 104); big and br.n(q + x, l * .8, s.deg(n, 0), 74)
    for k in range(0, int(np.ceil(cr / 4))): surf(k, k, cr)
    dr.n(cr, 2, CRASH, 100)
    for k in range(wy, D):   # detective: walking bass, finger snaps, vibes
        q = k * 4
        for x, n in ((0, 0), (1, 2), (2, 4), (3, 5 if k % 2 else 3)):
            if q + x > cr + .4: ub.n(q + x, .8, s.deg(n, -2), 98)
        for x in (1, 3):
            if q + x > cr + .4: dr.n(q + x, .2, CLAP, 58); dr.n(q + x, .2, HHP, 70)
        for x, l, n in (((.5, .4, 7), (1.5, .4, 8), (2, 1.5, 6)) if k % 2 == 0 else ((.5, .4, 4), (1.5, .4, 5), (2, 1.5, 2))):
            if q + x > cr + .4: vb.n(q + x, l, s.deg(n, 0), 82); vb.n(q + x, l, s.deg(n + 2, 0), 66)
    [dr.n(D * 4 - 2 + i * .25, .12, SNARE, 66 + 7 * i) for i in range(8)]; s.cue(D * 4, 'riser', beats=5, amp=.1); s.cue(D * 4, 'impact', amp=.24); dr.n(D * 4, 1, CRASH, 112)
    for k in range(D, N): surf(k, k - D, 1e9, True)
    return s.render(dur, fade_out=1.0)
