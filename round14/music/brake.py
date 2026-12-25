"""A polite waltz for a champagne tower: string quartet and harp. It gets a snare roll for each run, tips over into a big band crash at 100 km/h, one silent bar, then the waltz limps back with a wrong note."""
from music import *
def song(dur, c):
    s = Song.fit(c['r100'] + 1.65, 14, 168, key='C', minor=False); b = s.beat_at; D = s.drop_bar * 4; hit = b(c['r100'] + 1.65); T3 = 3; t0 = D % 3; N = int((b(dur) - t0) / 3) + 1; r25, r50, up, rr, aft, top, end = [b(c[k]) for k in ('r25', 'r50', 'up', 'r100', 'aft', 'top', 'end')]
    vn = s.part('violin', 40, 88, 50, 60); vl = s.part('pizz', 45, 88, 78, 50); vc = s.part('cello', 42, 88, 60, 50); hp = s.part('harp', 46, 78, 86, 60); st = s.part('strings', 48, 84, 60, 60); br = s.part('brass', 61, 96, 48, 40); tm = s.part('timp', 47, 104, 64, 40); fl = s.part('flute', 73, 70, 88, 60); dr = s.drums(KIT_ROOM, 104, 24)
    P = [0, 0, 4, 4, 1, 4, 0, 0]; M = [[(0, 2, 4), (2, 1, 2)], [(0, 1, 4), (1, 1, 7), (2, 1, 4)], [(0, 2, 3), (2, 1, 1)], [(0, 3, 3)], [(0, 1, 3), (1, 1, 5), (2, 1, 3)], [(0, 1, 1), (1, 1, 3), (2, 1, 6)], [(0, 2, 7), (2, 1, 4)], [(0, 3, 7)]]
    for k in range(N):
        q = t0 + k * 3; r = P[k % 8]; big = up - 1 <= q < hit; dead = hit - .1 <= q < aft + 1; late = q >= end - 1
        if q + 3 > hit and q < hit: big = True
        if dead: continue
        L = 0 if q < r25 - 1 else 1 if q < r50 - 1 else 2
        def cut(t, l): return min(l, max(.1, hit - t - .05)) if t < hit else l
        for x, l, n in M[k % 8]:
            if q + x >= hit > q: continue
            (hp if late else vn).n(q + x, cut(q + x, l * .95), s.deg(n, 1) + (1 if late and k % 3 == 2 and x == 0 else 0), 92 if L else 84)
            if L >= 2 and not late: fl.n(q + x, cut(q + x, l * .9), s.deg(n + 2, 1), 72)
            if big: br.n(q + x, cut(q + x, l * .9), s.deg(n, 0), 96)
        vc.n(q, cut(q, .9), s.deg(r, -2), 96)
        for x in (1, 2):
            if q + x < hit or q > hit: vl.chord(q + x, .3, [s.deg(r + d, 0) for d in (0, 2, 4)], 78)
        if L >= 1: st.chord(q, cut(q, 2.9), [s.deg(r + d, -1) for d in (0, 2, 4)], 58 + 10 * L)
        if big or L >= 2: tm.n(q, .8, s.deg(r, -2), 96); [dr.n(q + i * .5, .1, SNARE, 40 + (18 if big else 0) + 5 * i) for i in range(6) if q + i * .5 < hit]
        if big: [dr.n(q + x, .2, KICK, 100) for x in range(3) if q + x < hit]
    for t in (r25 + b(1.86) - b(0), r50 + b(.85) - b(0)): tm.n(round(t), .8, s.deg(0, -2), 100)
    dr.n(hit, 3, CRASH, 118); tm.n(hit, 2, s.deg(0, -2), 120); br.chord(hit, .4, [s.deg(0, 0), s.deg(0, 0) + 1, s.deg(3, 0) + 1], 110)
    s.cue(hit, 'riser', beats=9, amp=.09); a = np.asarray(s.render(dur, fade_out=1.0)); h = c['r100'] + 1.65
    return a * np.interp(np.arange(len(a)) / 48000, [0, c['r25'], c['r50'], c['up'], h - .05, h, h + .5, c['aft'], c['top'], c['end'], dur], [1.25, 1.1, 1.05, .95, 1.15, 1.2, .9, 1.0, 1.05, 1.4, 1.3])[:, None]
