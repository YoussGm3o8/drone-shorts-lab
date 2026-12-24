"""Bright indie rock: muted guitar and claps while the drone sits crooked, full band when the wing starts to fly."""
from music import *
def song(dur, c):
    s = Song.fit(c['lean'] + 2.75, 5, 124, key='E', minor=False); b = lambda t: s.beat_at(t); D = s.drop_bar; N = int(np.ceil(b(dur) / 4)) + 1; st = int(round(b(c['stop']) / 4)); en = int(round(b(c['end']) / 4))
    g1 = s.part('muted', 28, 96, 40, 20); g2 = s.part('crunch', 29, 78, 26, 25); g3 = s.part('crunch2', 30, 60, 102, 25); cl = s.part('clean', 27, 86, 88, 45, 30); bs = s.part('bass', 33, 112, 64, 6); gl = s.part('glock', 9, 74, 80, 50); st_ = s.part('strings', 48, 62, 64, 60); dr = s.drums(KIT_POWER, 108, 22)
    P = [0, 4, 5, 3]
    riff = [(0, 0), (.5, 0), (1, 2), (1.5, 0), (2, 4), (2.5, 0), (3, 2), (3.5, 1)]
    for k in range(0, D):
        q = k * 4; d = P[k % 4] if k else 0
        for x, g in riff: g1.n(q + x, .22, s.deg(d + g, -1), 92 if x % 1 == 0 else 74)
        for x in (1, 3): dr.n(q + x, .2, CLAP, 84 if k else 70)
        if k >= 1: [dr.n(q + x, .2, KICK, 92) for x in (0, 2, 2.5)]; bs.n(q, 1.8, s.deg(d, -2), 88); bs.n(q + 2, 1.6, s.deg(d, -2), 88)
        if k >= 2: [dr.n(q + i * .5, .1, HHC, 54 + 8 * (i % 2 == 0)) for i in range(8)]
        if k == D - 1: [dr.n(q + 2 + i * .25, .12, SNARE if i % 2 else TOMM, 70 + 6 * i) for i in range(8)]
    s.cue(D * 4, 'riser', beats=7, amp=.12); s.cue(D * 4, 'impact', amp=.28); dr.n(D * 4, 1, CRASH, 112)
    mel = [[(0, 1.5, 7), (1.5, .5, 6), (2, 1, 4), (3, 1, 2)], [(0, 1.5, 4), (1.5, .5, 5), (2, 2, 6)], [(0, 1.5, 7), (1.5, .5, 9), (2, 1, 8), (3, 1, 7)], [(0, 1, 5), (1, 1, 7), (2, 2, 5)]]
    for k in range(D, N):
        q = k * 4; d = P[(k - D) % 4]; quiet = st <= k < st + 1; r = s.deg(d, -2)
        if quiet:
            cl.chord(q, 3.6, s.voice(d, 64, n=4), 74, strum=.06); bs.n(q, 3.5, r, 84); dr.n(q, 1, CRASH, 74); [dr.n(q + 2 + i * .5, .1, TOML, 70 + 9 * i) for i in range(4)]
            for x, l, g in mel[(k - D) % 4]: gl.n(q + x, l, s.deg(g, 1), 80)
            continue
        for i in range(8): bs.n(q + i * .5, .42, r, 104 if i % 2 == 0 else 90)
        for g, o in ((g2, 0), (g3, 0)):
            for x, l in ((0, .9), (1, .4), (1.5, .9), (2.5, .4), (3, .9)): g.chord(q + x, l, [s.deg(d, -1), s.deg(d + 4, -1), s.deg(d, 0)], 92)
        for x in (0, 1.5, 2.5): dr.n(q + x, .2, KICK, 108)
        for x in (1, 3): dr.n(q + x, .2, SNARE, 108); dr.n(q + x, .2, CLAP, 64)
        for i in range(8): dr.n(q + i * .5, .1, HHO if i % 2 else HHC, 58)
        for x, l, g in mel[(k - D) % 4]: cl.n(q + x, l, s.deg(g, 0), 100); gl.n(q + x, l, s.deg(g, 1), 70)
        st_.chord(q, 3.9, s.voice(d, 67, n=3), 66)
        if (k - D) % 4 == 3 or k == st - 1: [dr.n(q + 3 + i * .25, .12, SNARE, 80 + 8 * i) for i in range(4)]
        if (k - D) % 4 == 0 or k == st + 1: dr.n(q, 1, CRASH, 102)
    return s.render(dur, fade_out=1.0)
