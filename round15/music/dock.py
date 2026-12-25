"""Sea shanty for a boat that parks itself: a concertina alone on the quay, then fiddle, whistle, bodhran and stomping feet; it trips over its own feet when the boat hits the wrong pier, comes back a step up for the good run, goes minor for the current, and ends on two notes from a tuba."""
from music import *
def song(dur, c):
    s = Song.fit(c['a1'], 4, 108, key='D', minor=False); b = s.beat_at; D = s.drop_bar; N = int(np.ceil(b(dur) / 4)) + 1
    q = {k: b(v) for k, v in c.items()}; near = lambda x: round(x / 4)
    a2, fix, b1, b2, cur, c2, end = [near(q[k]) for k in ('a2', 'fix', 'b1', 'b2', 'cur', 'c2', 'end')]
    ac = s.part('concertina', 23, 96, 50, 44); ac2 = s.part('accordion', 21, 78, 80, 44); fd = s.part('fiddle', 40, 92, 44, 52); wh = s.part('whistle', 78, 66, 84, 60); gt = s.part('guitar', 25, 88, 30, 38); bs = s.part('bass', 32, 108, 64, 10); tb = s.part('tuba', 58, 112, 64, 34); st = s.part('strings', 48, 76, 64, 62); dr = s.drums(KIT_STANDARD, 114, 30)
    T3 = 1 / 3; CH = [0, 4, 5, 3, 0, 3, 4, 0]; MCH = [5, 3, 2, 4, 5, 3, 4, 4]; TOML, TOMH, CLAP, TAMB = 41, 45, 39, 54
    J = [[(0, 0), (2, 1), (3, 2), (5, 4), (6, 4), (7, 5), (8, 4), (9, 2), (11, 0)], [(0, 1), (2, 2), (3, 1), (5, -1), (6, -3), (9, 1), (10, 2), (11, 1)], [(0, 0), (2, 2), (3, 4), (5, 7), (6, 7), (7, 6), (8, 5), (9, 4), (11, 2)], [(0, 3), (2, 4), (3, 5), (5, 3), (6, 1), (8, 2), (9, 1), (11, -1)],
         [(0, 0), (2, 1), (3, 2), (5, 4), (6, 7), (8, 6), (9, 5), (11, 4)], [(0, 5), (1, 4), (2, 3), (3, 5), (5, 7), (6, 5), (8, 3), (9, 5), (11, 3)], [(0, 4), (2, 2), (3, 1), (5, 2), (6, 1), (8, -1), (9, -3), (11, -1)], [(0, 0), (2, 0), (3, 0), (5, -1), (6, 0)]]
    def tune(p, B, i, o, v, tr=0, gate=.92):
        m = J[i % 8]
        for j, (x, g) in enumerate(m): l = ((m[j + 1][0] if j + 1 < len(m) else 12) - x) * T3; p.n(B + x * T3, min(l, 1.2) * gate, s.deg(g, o) + tr, v + (8 if x % 3 == 0 else 0))
    for k in range(N):
        B = k * 4; i = (k - D) % 8; full = D <= k < a2 or b1 <= k < cur or c2 <= k < end; soft = k < D; jam = a2 <= k < fix; think = fix <= k < b1; tide = cur <= k < c2; tr = 2 if b1 <= k < cur or k >= c2 else 0
        r = CH[i] if not tide else MCH[(k - cur) % 8]; tn = [p + tr for p in s.triad(r, 0)]
        if soft:
            tune(ac, B, k % 8, 0, 74); [ac2.chord(B + x, 1.7, tn, 40) for x in (0, 2)]
            if k >= 1: [dr.n(B + x, .3, TOML, 92 if x == 0 else 72) for x in (0, 2)]
            if k >= 2: [dr.n(B + x, .2, CLAP, 66) for x in (1, 3)]; bs.n(B, 1.8, tn[0] - 24, 80); bs.n(B + 2, 1.8, tn[2] - 24, 76)
        if full:
            tune(fd, B, i, 1, 92, tr); tune(ac, B, i, 0, 82, tr)
            if k >= b1: tune(wh, B, i, 2, 74, tr)
            for x in range(4):
                gt.chord(B + x + (2 * T3), .25, [p + 12 for p in tn], 76, strum=.012); gt.chord(B + x, .4, tn, 92, strum=.014); bs.n(B + x, .75, (tn[0] if x % 2 == 0 else tn[2]) - 24, 106)
                dr.n(B + x, .4, KICK, 114 if x % 2 == 0 else 96); dr.n(B + x, .3, TOML, 104 if x % 2 == 0 else 60)
                [dr.n(B + x + y * T3, .15, TOMH, v) for y, v in ((1, 46), (2, 78))]
                if x % 2: dr.n(B + x, .2, CLAP, 104); dr.n(B + x, .2, SNARE, 78)
                [dr.n(B + x + y * T3, .1, TAMB, 66 if y == 0 else 44) for y in (0, 2)]
        if think:
            [ac.n(B + x * T3 * 1.5, .45, s.triad(4, 0)[x % 3] + 12, 60 + 3 * x + 8 * (k - fix)) for x in range(8)]; st.chord(B, 3.9, s.triad(4, 0), 62); bs.n(B, 3.7, s.deg(4, -2), 84)
        if tide:
            st.chord(B, 3.95, [p - 0 for p in tn] + [tn[0] - 12], 92); [bs.n(B + x, .8, tn[0] - 24, 100) for x in (0, 1.5, 2, 3.5)]
            m = [(0, 1.4, 4), (1.5, .5, 5), (2, 1.9, 7)] if (k - cur) % 2 == 0 else [(0, 1.4, 6), (1.5, .5, 5), (2, 1.9, 4)]; [fd.n(B + x, l, s.deg(g + 0, 0), 96) for x, l, g in m]
            for x in range(4): dr.n(B + x, .5, TOML, 108 if x % 2 == 0 else 84); [dr.n(B + x + y * T3, .15, TOMH, 58) for y in (1, 2)]
            [ac2.n(B + x * T3, .3, s.triad(r, 1)[x % 3], 58) for x in range(12)]
    # the wrong pier: the tune trips down the stairs
    j = a2 * 4; [(fd.n(j + i * .5, .42, s.deg(4, 1) - i, 96), ac.chord(j + i * .5, .4, [s.deg(4, 0) - i, s.deg(1, 0) - i], 86)) for i in range(5)]; tb.n(j + 2.5, 1.4, s.deg(0, -2) - 1, 112); dr.n(j + 2.5, .5, KICK, 110)
    e = end * 4; tb.n(e, .45, s.deg(4, -2), 108); tb.n(e + 1, 1.2, s.deg(0, -2), 114); ac.chord(e + 1, 1.0, s.triad(0, 0), 84); dr.n(e + 1, .4, TOML, 90)
    for B in (D * 4, b1 * 4, c2 * 4): [dr.n(B - 1 + i * T3 / 1, .12, SNARE, 84 + 10 * i) for i in range(3)]; dr.n(B, 2, CRASH, 108)
    s.cue(D * 4, 'impact', amp=.12); s.cue(b1 * 4, 'riser', beats=4, amp=.06); s.cue(b1 * 4, 'impact', amp=.15); s.cue(c2 * 4, 'riser', beats=3, amp=.05)
    a = np.asarray(s.render(dur, fade_out=.7)); T = lambda k: s.t(k * 4)
    return a * np.interp(np.arange(len(a)) / 48000, [0, T(D) - .1, T(D), T(a2), T(fix), T(b1) - .1, T(b1), T(cur), T(cur) + .2, T(c2) - .1, T(c2), T(end) - .05, T(end) + .1, dur], [1.0, 1.1, 1.05, 1.0, .8, .9, 1.12, 1.12, .95, 1.0, 1.15, 1.15, 1.0, .9])[:, None]
