"""A quiz show band under water: tiptoe marimba for the question, then a rubbery bass and brass groove that climbs a step with every hole, a spinning run for the corkscrew, a winner's fanfare, and a bassoon that thinks it can do it too."""
from music import *
def song(dur, c):
    s = Song.fit(c['flat'], 3, 126, key='G', minor=False); b = s.beat_at; D = s.drop_bar; N = int(np.ceil(b(dur) / 4)) + 1; near = lambda x: round(b(c[x]) / 4)
    rule, diag, flip, nose, tilt, cork, inn, out, want, stuck = [near(k) for k in ('rule', 'diag', 'flip', 'nose', 'tilt', 'cork', 'in', 'out', 'want', 'stuck')]
    ma = s.part('marimba', 12, 104, 44, 44); vi = s.part('vibes', 11, 88, 84, 60); bs = s.part('slap bass', 36, 106, 62, 18); ep = s.part('epiano', 4, 84, 76, 40); br = s.part('brass', 61, 92, 60, 44); tp = s.part('muted trumpet', 59, 88, 46, 46); fl = s.part('flute', 73, 92, 84, 56); pz = s.part('pizz', 45, 100, 70, 46); bn = s.part('bassoon', 70, 112, 56, 40); tu = s.part('tuba', 58, 112, 62, 30); hp = s.part('harp', 46, 96, 40, 60); st = s.part('strings', 48, 84, 70, 60); gl = s.part('glock', 9, 74, 92, 60); dr = s.drums(KIT_STANDARD, 104, 34)
    CH = [0, 5, 3, 4]; HK = [[(0, .5, 4), (.75, .5, 5), (1.5, .5, 7), (2.5, .25, 7), (3, .75, 9)], [(0, .5, 9), (.75, .5, 7), (1.5, 1, 5), (3, .5, 4)], [(0, .5, 5), (.75, .5, 6), (1.5, .5, 7), (2.5, .25, 7), (3, .75, 10)], [(0, .5, 9), (.75, .5, 8), (1.5, 1.5, 6), (3.5, .5, 4)]]
    def groove(B, k, v, up, lead):
        r = CH[k % 4]; R = s.deg(r, -2) + up; t = [p + up for p in s.triad(r, 0)]
        for x, l, d in ((0, .4, 0), (.75, .2, 0), (1.5, .3, 12), (2, .4, 0), (2.75, .2, 7), (3.5, .3, 10)): bs.n(B + x, l, R + d, v)
        for x in (.5, 1.5, 2.75, 3.5): ep.chord(B + x, .22, t, v - 24)
        for x in (0, 2): dr.n(B + x, .2, KICK, v + 4)
        dr.n(B + 2.75, .2, KICK, v - 22)
        for x in (1, 3): dr.n(B + x, .1, SNARE, v - 8); dr.n(B + x, .1, CLAP, v - 24)
        for i in range(16): dr.n(B + i * .25, .05, HHC, 34 + 18 * (i % 4 == 2) + 8 * (i % 2 == 0))
        for x, h in ((.5, CONGA_H), (1.25, CONGA_L), (2.25, CONGA_H), (3.25, CONGA_L)): dr.n(B + x, .1, h, v - 26)
        for x, l, g in HK[k % 4]:
            for w, o, d in lead: w.n(B + x, l * .9, s.deg(g, o) + up, v - d)
    for k in range(N):
        B = k * 4
        if k < rule: [ma.n(B + x, .25, s.deg(g, 0), 76 + 4 * i) for i, (x, g) in enumerate(((0, 0), (.5, 2), (1, 4), (1.5, 5), (2, 4), (3, 6)))]; pz.n(B, .4, s.deg(0, -1), 88); pz.n(B + 2, .4, s.deg(4, -2), 80); [dr.n(B + x, .1, RIM, 56) for x in (1, 3)]
        elif k < D:
            r = [3, 4][(k - rule) % 2]; [bs.n(B + x, .35, s.deg(r, -2), 88) for x in (0, 1.5, 2, 3.5)]; vi.chord(B, 3.6, s.triad(r, 0) + [s.deg(r + 6, 0)], 72); [ma.n(B + i * .5, .3, s.deg(r + (0, 2, 4, 7, 4, 2, 4, 6)[i], 0), 72 + 2 * i) for i in range(8)]; [dr.n(B + i * .5, .05, HHC, 46 + 12 * (i % 2)) for i in range(8)]; [dr.n(B + x, .1, RIM, 72) for x in (1, 3)]
            if k == D - 1: [dr.n(B + 2 + i * .25, .1, SNARE, 50 + 7 * i) for i in range(8)]
        elif k < cork:
            up = sum(k >= x for x in (diag, flip, nose, tilt)); lead = [(tp, 0, 6), (ma, 1, 14)]
            if k >= flip: lead += [(fl, 1, 10)]
            if k >= tilt: lead += [(br, 0, 10)]
            groove(B, k - D, 94 + 2 * up, up, lead)
            if k in (diag, flip, nose, tilt): dr.n(B, 1.5, CRASH, 78); br.chord(B, .3, [p + up for p in s.triad(CH[(k - D) % 4], 0)], 92)
        elif k < inn: st.chord(B, 3.95, [s.deg(4, 0) + 4, s.deg(6, 0) + 4, s.deg(8, 0) + 4], 74 + 8 * (k - cork)); [hp.n(B + i * .25, .5, s.deg(4 + i % 8, 0) + 4 + 12 * (i // 8), 66 + 2 * i) for i in range(16)]; [dr.n(B + i * .25, .1, SNARE, 30 + 3 * i + 14 * (k - cork)) for i in range(16)]; bs.n(B, 3.6, s.deg(4, -2) + 4, 92)
        elif k < out:
            up = 5; groove(B, k - inn, 104, up, [(br, 0, 2), (tp, 1, 12), (gl, 1, 16)]); n = k - inn; [fl.n(B + i * .25, .24, s.deg((i + 4 * n) % 14, 1) + up, 80) for i in range(16)]; st.chord(B, 3.9, [p + up for p in s.triad(CH[n % 4], 0)], 76)
        elif k < want:
            if k == out: br.chord(B, .3, [p + 5 for p in s.triad(0, 0)], 104); br.chord(B + .75, .3, [p + 5 for p in s.triad(0, 0)], 96); br.chord(B + 1.5, 2.2, [p + 5 for p in s.triad(0, 1)], 108); dr.n(B, 2, CRASH, 108); dr.n(B + 1.5, 1, KICK, 104); [gl.n(B + 1.5 + i * .25, .3, s.deg(i * 2, 1) + 5, 74) for i in range(6)]; tu.n(B + 1.5, 2, s.deg(0, -2) + 5, 100)
        elif k < stuck + 1 and b(c['stuck'] + .6) > B:
            for x, l, g in ((0, .4, 0), (.5, .3, 2), (1, .4, 4), (2, .3, 3), (2.5, .3, 1), (3, .6, -1)):
                if B + x < b(c['stuck'] + .55): bn.n(B + x, l, s.deg(g, -1), 98); pz.n(B + x, .3, s.deg(g, 0), 66)
            [dr.n(B + x, .1, RIM, 54) for x in (1, 3) if B + x < b(c['stuck'] + .5)]
    e = b(c['stuck'] + 1.45); [(tu.n(e + i * .75, .62 if i < 3 else 1.6, s.deg(4, -2) - i, 108 - 3 * i), br.chord(e + i * .75, .6 if i < 3 else 1.5, [s.deg(4, 0) - i, s.deg(6, 0) - i], 70 - 3 * i)) for i in range(4)]
    dr.n(D * 4, 2, CRASH, 100); dr.n(inn * 4, 2, CRASH, 110); s.cue(D * 4, 'riser', beats=4, amp=.05); s.cue(D * 4, 'impact', amp=.10); s.cue(inn * 4, 'riser', beats=5, amp=.07); s.cue(inn * 4, 'impact', amp=.14)
    a = np.asarray(s.render(dur, fade_out=.5)); T = lambda k: s.t(k * 4); X = c['stuck']
    return a * np.interp(np.arange(len(a)) / 48000, [0, T(rule), T(D) - .1, T(D), T(cork) - .05, T(cork), T(inn) - .15, T(inn) - .05, T(inn), T(out), T(want) - .1, T(want), X + .7, X + .8, X + 1.35, X + 1.45, dur], [.85, .85, .95, 1.0, 1.05, .8, 1.0, .5, 1.12, 1.12, .9, .8, .8, .3, .3, 1.0, .9])[:, None]
