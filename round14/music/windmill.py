"""A Dutch street organ polka. It gets one more layer for every speed the mill goes up, stops dead when the sail hits, wobbles while the drone tumbles and comes back a tone higher once it is flying again."""
from music import *
def song(dur, c):
    s = Song.fit(c['save'] + .75, 18, 138, key='G', minor=False); b = s.beat_at; D = s.drop_bar * 4; N = int(np.ceil(b(dur) / 4)) + 1; lv = [b(c[k]) for k in ('p20', 'p40', 'p60', 'p80')]; hh = b(c['hit'] + 1.9); ha = b(c['hit'])
    ld = s.part('accordion', 21, 92, 58, 40); pc = s.part('piccolo', 72, 70, 84, 50); mb = s.part('musicbox', 10, 84, 70, 60); ch = s.part('chords', 21, 62, 40, 30); tb = s.part('tuba', 58, 104, 64, 14); gl = s.part('glock', 9, 60, 90, 50); st = s.part('strings', 48, 70, 50, 60); dr = s.drums(KIT_ROOM, 104, 20)
    P = [0, 0, 4, 4, 4, 4, 0, 0]; A = [[0, 2, 4, 2, 7, 4, 2, 4], [0, 2, 4, 7, 9, 7, 4, 2], [1, 3, 4, 3, 6, 4, 3, 1], [4, 6, 8, 6, 4, 3, 1, 3], [1, 3, 4, 3, 6, 4, 8, 6], [4, 3, 4, 6, 8, 10, 8, 6], [7, 4, 2, 4, 0, 2, 4, 7], [7, 9, 7, 4, 7, None, 7, None]]
    for k in range(N):
        q = k * 4; aft = q >= D; L = 5 if aft else sum(q >= x - 1 for x in lv); r = P[k % 8]; up = 2 if aft else 0
        if not aft and q >= hh - .3: continue
        def ok(t): return aft or t < hh - .15
        for i, n in enumerate(A[k % 8]):
            t = q + i * .5
            if n is None or not ok(t): continue
            if L == 0:
                if i % 2 == 0: mb.n(t, .9, s.deg(n, 1), 72)
            else: ld.n(t, .4, s.deg(n, 0) + up, 92 if i % 4 == 0 else 78)
            if L >= 3: pc.n(t, .4, s.deg(n, 1) + up, 70)
            if L >= 5 and i % 2 == 0: gl.n(t, .5, s.deg(n, 1) + up, 74)
        if ha - 1 < q + 2 and not aft: [dr.n(q + i * .25, .1, SNARE, 44 + 3 * i) for i in range(16) if ok(q + i * .25)]
        for x in range(4):
            if not ok(q + x): continue
            if L >= 1 and x % 2 == 0: tb.n(q + x, .6, s.deg(r if x == 0 else r - 3, -2) + up, 104)
            if L >= 1 and x % 2: ch.chord(q + x, .3, [s.deg(r + d, 0) + up for d in (0, 2, 4)], 78)
            if L >= 2: dr.n(q + x, .2, KICK if x % 2 == 0 else SNARE, 104 if x % 2 == 0 else 84)
            if L >= 3: dr.n(q + x + .5, .1, HHC, 62)
            if L >= 4: [dr.n(q + x + y, .1, SNARE, 40) for y in (.5, .75)]
        if L >= 4: st.chord(q, 3.8 if aft or q + 4 < hh else max(.3, hh - q - .2), [s.deg(r + d, 0) + up for d in (0, 2, 4)], 62)
    # tumbling: a dizzy music box and a held, uneasy chord
    a0, a1 = b(c['fling'] + .7), D - .5; st.chord(a0, a1 - a0, [s.deg(1, -1), s.deg(3, -1), s.deg(6, -1)], 46); [mb.n(a0 + i * .75, .7, s.deg([7, 6, 4, 6, 3, 4, 1, 3, 0, 1, 3, 4, 6][i % 13], 1), 56 + 2 * i) for i in range(int((a1 - a0) / .75))]
    for B in lv[1:] + [D]: dr.n(round(B / 4) * 4, 2, CRASH, 92)
    s.cue(D, 'riser', beats=5, amp=.06); s.cue(D, 'impact', amp=.18); a = np.asarray(s.render(dur, fade_out=1.0)); h = c['hit'] + 1.9; g = c['save'] + .75
    return a * np.interp(np.arange(len(a)) / 48000, [0, c['p20'] - .05, c['p20'], c['p40'], c['p80'], c['hit'], h - .05, h + .02, c['fling'] + .5, c['fling'] + .8, g - .1, g, dur], [3.0, 3.0, .7, .85, 1.0, 1.0, 1.15, 0, 0, .5, .7, 1.15, 1.1])[:, None]
