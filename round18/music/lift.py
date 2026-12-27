"""Elevator music that refuses to notice: a sleepy bossa with vibraphone and flute, it only flinches when something hits the drone, picks up a full latin band for the laser, runs in double time for the express and ends on a polite chord."""
from music import *
def song(dur, c):
    s = Song.fit(c['laser'], 7, 126, key='F', minor=False); b = s.beat_at; D = s.drop_bar * 4; up, dn, las, fa, end = [b(c[k]) for k in ('up', 'down', 'laser', 'fast', 'end')]; h1, h2, h3 = b(c['up'] + 2.35), b(c['down'] + 2.28), b(c['fast'] + 2.27)
    ep = s.part('ep', 4, 92, 70, 50, 40); gt = s.part('nylon', 24, 96, 44, 40); bs = s.part('bass', 32, 104, 64, 18); vb = s.part('vibes', 11, 92, 86, 60); fl = s.part('flute', 73, 92, 56, 58); tb = s.part('bone', 57, 86, 92, 46); tp = s.part('trpt', 56, 84, 36, 46); st = s.part('strings', 49, 78, 64, 70); br = s.drums(KIT_BRUSH, 88, 36); dr = s.drums(KIT_ROOM, 92, 26)
    CH = [(1, [0, 2, 4, 6]), (1, [0, 2, 4, 6]), (1, [1, 3, 5, 7]), (1, [4, 6, 8, 10])]; RT = [0, 0, 1, 4]
    M = [[(0, 1.5, 9), (1.5, .5, 8), (2, 1.5, 7), (3.5, .5, 6)], [(0, 3, 4), (3, .5, 4), (3.5, .5, 6)], [(0, 1.5, 8), (1.5, .5, 7), (2, 1.5, 5), (3.5, .5, 3)], [(0, 3, 4), (3.5, .5, 8)]]
    def comp(q0, q1, lv, full, kill=()):
        q = q0
        while q < q1 - .05:
            i = int(q // 4) % 4; r = RT[i]; ok = lambda x: q + x < q1 - .05 and q + x >= q0 - .01 and not any(k - .15 <= q + x < k + 1.3 for k in kill)
            for x in (0, 1.5, 3, 3.5) if i % 2 == 0 else (.5, 1.5, 2.5, 3.5):
                if ok(x): gt.chord(q + x, .35, [s.deg(d, 0) for d in CH[i][1]], 78 * lv, .012); 
            if ok(0): ep.chord(q, 3.6, [s.deg(d, -1 if d > 4 else 0) for d in CH[i][1]], 58 * lv)
            for x, d in ((0, 0), (1.5, 4), (2, 4), (3.5, 0)):
                if ok(x): bs.n(q + x, .5 if x in (1.5, 3.5) else 1.2, s.deg(r + d - (7 if r + d > 5 else 0), -2), 98 * lv)
            for x in range(8):
                if ok(x * .5): br.n(q + x * .5, .1, HHC, (52 if x % 2 else 36) * lv); 
                if full and ok(x * .5): dr.n(q + x * .5, .1, SHAKER, 60 if x % 2 else 44)
            for x in (0, 1.5, 3, 5, 6.5) if False else (0, 1.5, 3):
                if ok(x): br.n(q + x, .1, RIM, 70 * lv)
            if full:
                for x in (0, 2): ok(x) and dr.n(q + x, .2, KICK, 92)
                for x, z in ((.5, CONGA_H), (1.5, CONGA_H), (2.5, CONGA_H), (3, CONGA_L), (3.5, CONGA_L)): ok(x) and dr.n(q + x, .15, z, 84)
            q = (q // 4 + 1) * 4
    def tune(q0, q1, P, o, lv, kill=()):
        q = (q0 // 4) * 4
        while q < q1:
            for x, l, n in M[int(q // 4) % 4]:
                if q0 <= q + x < q1 - .1 and not any(k - .15 <= q + x < k + 1.3 for k in kill): [p.n(q + x, min(l * .92, q1 - q - x), s.deg(n, oo), lv) for p, oo in P]
            q += 4
    comp(0, D, .74, False, (h1, h2)); tune(0, up, [(vb, 0)], 0, 72); tune(up, dn, [(fl, 0)], 0, 78, (h1,)); tune(dn, D, [(vb, 0), (fl, 0)], 0, 84, (h2,))
    for h, m in ((h1, 0), (h2, 1), (h3, 2)): vb.chord(h, .5, [s.deg(0, 0) + 1, s.deg(3, 0) + 1, s.deg(6, 0)], 78); bs.n(h, .8, s.deg(0, -2) - 1, 104); br.n(h, 1.4, SPLASH, 78)
    comp(D, end, 1.0, True, (h3,)); tune(D, fa, [(tp, 0), (tb, -1), (fl, 1)], 0, 100); tune(fa, end, [(tp, 0), (tb, -1)], 0, 98, (h3,)); st.chord(D, end - D, [s.deg(d, 0) for d in (0, 2, 4)], 60); dr.n(D, 2, CRASH, 92)
    if h3 - fa > 1:
        k = int((h3 - fa) / .25)
        for i in range(k): dr.n(h3 - (k - i) * .25, .1, SNARE, 34 + int(50 * i / k)); gt.n(h3 - (k - i) * .25, .2, s.deg([0, 2, 4, 6, 7, 6, 4, 2][i % 8] + i // 8, 0), 82)
    e = np.ceil(end); comp(e, b(dur), .62, False); tune(e, b(dur), [(vb, 0)], 0, 80)
    a = np.asarray(s.render(dur, fade_out=1.0)); return a * np.interp(np.arange(len(a)) / 48000, [0, c['down'], c['laser'] - .1, c['laser'], c['end'], c['end'] + .3, dur], [.62, .72, .74, 1.12, 1.12, .85, .8])[:, None]
