"""A penguin's space programme: a bassoon and pizzicato waddle under a snare roll, the full orchestra for the launch and the long fall, a held breath before the engine lights, and a waddle that falls over at the end."""
from music import *
def song(dur, c):
    s = Song.fit(c['up'], 2, 124, key='C', minor=True); b = s.beat_at; D = s.drop_bar; N = int(np.ceil(b(dur) / 4)) + 1
    q = {k: b(v) for k, v in c.items()}; near = lambda x: round(x / 4)
    over, fall, flip, land, four, c17, c15, end = [near(q[k]) for k in ('over', 'fall', 'flip', 'land', 'four', 'c17', 'c15', 'end')]
    bn = s.part('bassoon', 70, 104, 46, 44); pz = s.part('pizz', 45, 100, 78, 50); st = s.part('strings', 48, 92, 64, 62); sp = s.part('spicc', 48, 88, 40, 44); hn = s.part('horns', 60, 108, 52, 58); tp = s.part('trumpets', 56, 92, 84, 50); tb = s.part('low brass', 57, 104, 64, 50); tu = s.part('tuba', 58, 112, 60, 34); ce = s.part('cello', 43, 104, 60, 40); gl = s.part('glock', 9, 70, 90, 50); ti = s.part('timpani', 47, 112, 64, 50); ch = s.part('choir', 52, 78, 64, 66); dr = s.drums(KIT_STANDARD, 104, 40)
    P = [0, 5, 2, 6]; W = [(0, 0), (1, 2), (2, 4), (2.5, 3), (3, 2)], [(0, 1), (1, 3), (2, 4), (3, -1)]
    H = [[(0, 1.5, 0), (1.5, .5, 2), (2, 2, 4)], [(0, 1.5, 5), (1.5, .5, 4), (2, 2, 2)], [(0, 1, 4), (1, 1, 6), (2, 2, 7)], [(0, 1, 6), (1, 1, 4), (2, 2, 3)]]
    def waddle(B, k, v):
        for x, g in W[k % 2]: bn.n(B + x, .32, s.deg(g, -1), v)
        for x in range(4): pz.n(B + x, .3, s.deg(0 if x % 2 == 0 else 4, -2), v - 6); pz.chord(B + x + .5, .25, s.triad(0 if k % 2 == 0 else 4, 0), v - 22)
    def full(B, k, v, melody=True):
        r = P[k % 4]; tn = s.triad(r, 0)
        for i in range(16): sp.n(B + i * .25, .2, [tn[0], tn[2], tn[1] + 12, tn[2]][i % 4], v - (4 if i % 4 == 0 else 20)); sp.n(B + i * .25, .2, tn[0] - 12, v - (8 if i % 4 == 0 else 26))
        ce.n(B, 1.9, tn[0] - 24, v); ce.n(B + 2, 1.9, tn[0] - 24, v - 6); tb.chord(B, 3.8, [tn[0] - 12, tn[2] - 12], v - 22); st.chord(B, 3.95, [p + 12 for p in tn], v - 26)
        for x, w in ((0, 0), (1.5, 0), (2, 1), (3, 0), (3.5, 0)): ti.n(B + x, .5, s.deg(r if not w else r + 4, -3) + 12, v + (6 if x == 0 else -14)); dr.n(B + x, .4, KICK, v - (0 if x == 0 else 18))
        for x in range(4): dr.n(B + x, .1, SNARE, 58 if x % 2 == 0 else 92); [dr.n(B + x + y, .08, SNARE, 40) for y in (.5, .75)]
        if melody: [(hn.n(B + x, l * .95, s.deg(g, 0), v + 4), tp.n(B + x, l * .9, s.deg(g, 1), v - 14)) for x, l, g in H[k % 4]]
    for k in range(N):
        B = k * 4
        if k < D: waddle(B, k, 84); [dr.n(B + i * .25, .1, SNARE, 26 + 3 * (i + 16 * max(0, k - D + 1))) for i in range(16) if k == D - 1]; [st.chord(B, 3.9, [s.deg(0, 0), s.deg(4, 0)], 48 + 14 * k)]
        elif k < over: full(B, k - D, 100)
        elif k < fall: st.chord(B, 3.9, [p + 12 for p in s.triad(P[(k - over) % 4], 0)], 74); ch.chord(B, 3.9, s.triad(P[(k - over) % 4], 0), 70); [gl.n(B + i * .5, .45, s.triad(P[(k - over) % 4], 1)[[0, 1, 2, 1, 0, 2, 1, 2][i]], 60) for i in range(8)]; ce.n(B, 3.8, s.deg(P[(k - over) % 4], -2), 84)
        elif k < flip: full(B, k - fall, 88, False); [tb.n(B + x, .4, s.deg(g, -1), 96) for x, g in ((0, 0), (1, 1), (2, 2), (3, 3))]
        elif k < land:
            if k == flip: st.chord(B, 1.6, [s.deg(6, 0), s.deg(6, 0) + 3, s.deg(6, 0) + 6], 84); ti.n(B, .5, s.deg(0, -2), 80); [full(B + 0, 0, 0, False) for _ in ()]
            for i in range(16): st.n(B + i * .25, .2, s.deg(0 + (i // 2) + 7 * 0, 0), 70 + 2 * i + 10 * (k - flip)); ti.n(B + i * .25, .2, s.deg(4, -2), 54 + 3 * i)
            hn.chord(B, 3.8, s.triad(4, 0), 84 + 8 * (k - flip)); ce.n(B, 3.8, s.deg(4, -2), 92)
        elif k < four: M = [0, 4, 7, 12, 16]; hn.chord(B, 3.6, [60, 64, 67], 108); tp.chord(B, 3.4, [72, 76, 79], 96); tb.chord(B, 3.6, [48, 55], 104); ti.n(B, 1, 48, 118); dr.n(B, 2, CRASH, 112); [gl.n(B + i * .25, .3, 84 + M[i % 5], 74) for i in range(8)]; st.chord(B, 3.6, [60, 67, 76], 92)
        elif k < c17: full(B, k - four, 104, True)
        elif k < end:
            waddle(B, k, 92); tu.n(B, .5, s.deg(0, -2), 96); tu.n(B + 2, .5, s.deg(4, -3), 92); dr.n(B, .3, KICK, 90); dr.n(B + 2, .3, KICK, 80)
    e = end * 4; [bn.n(e + i * .5, .4, s.deg(4 - i, -1), 96) for i in range(5)]; tu.n(e + 2.5, 1.2, s.deg(0, -3) + 12, 112); pz.chord(e + 2.5, .4, s.triad(0, 0), 100); dr.n(e + 2.5, .4, KICK, 100)
    for k in (D, four): dr.n(k * 4, 2, CRASH, 114)
    s.cue(D * 4, 'riser', beats=4, amp=.06); s.cue(D * 4, 'impact', amp=.17); s.cue(land * 4, 'riser', beats=6, amp=.07); s.cue(land * 4, 'impact', amp=.15); s.cue(four * 4, 'impact', amp=.13)
    a = np.asarray(s.render(dur, fade_out=.7)); T = lambda k: s.t(k * 4)
    return a * np.interp(np.arange(len(a)) / 48000, [0, T(D) - .1, T(D), T(over), T(over) + .3, T(fall), T(flip) - .1, T(flip), T(land) - .1, T(land), T(c17) - .05, T(c17) + .1, T(end), dur], [1.0, 1.0, 1.05, 1.0, .75, .95, 1.0, .6, 1.1, 1.05, 1.05, .9, .95, .9])[:, None]
