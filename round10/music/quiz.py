"""Seventies TV quiz funk: slap bass, clavinet, wah guitar, organ and a tight horn section. The band shuts up whenever the drone plays a tune, then ticks through the think time and blasts every answer."""
from music import *
def song(dur, c):
    s = Song(126, key='Eb', minor=False); at = s.beat_at; spb = 60 / 126
    bs = s.part('slap', 36, 112, 64, 8); cv = s.part('clav', 7, 92, 38, 16); gt = s.part('gtr', 28, 84, 92, 18); og = s.part('organ', 17, 66, 60, 30); tp = s.part('trumpet', 56, 104, 76, 34); tr = s.part('trombone', 57, 100, 50, 30); sx = s.part('sax', 66, 98, 62, 32); mr = s.part('marimba', 12, 108, 58, 30); pz = s.part('pizz', 45, 98, 70, 34); vb = s.part('vibes', 11, 90, 84, 44); dr = s.drums(0, 108, 20); st = s.part('strings', 48, 74, 64, 50)
    S = lambda d, o=0: s.deg(d, o)
    def horns(q, l, d, v=112, o=0): [p.n(q, l, S(d + g, o), v) for p, g in ((tp, 4), (sx, 2), (tr, 0))]
    prog = [0, 3, 0, 4]
    lick = [[(0, .4, 4), (.5, .25, 5), (.75, .5, 7), (1.75, .25, 5), (2, .4, 4), (2.75, .25, 2), (3, .8, 4)], [(0, .4, 5), (.5, .25, 5), (.75, .5, 8), (1.75, .25, 7), (2, .4, 5), (3, .4, 4), (3.5, .4, 5)],
            [(0, .4, 4), (.5, .25, 5), (.75, .5, 7), (1.75, .25, 9), (2, .4, 7), (2.75, .25, 5), (3, .8, 7)], [(0, .4, 6), (.5, .25, 6), (.75, .5, 8), (1.75, .25, 8), (2.5, 1.2, 4)]]
    def groove(t0, t1, k0=0, v=1.0, lead=True, tag=True):
        q0 = at(t0); L = at(t1) - q0; stop = L - (.55 if tag else .05)
        for i in range(int(np.ceil(L * 4))):
            x = i / 4
            if x >= stop: break
            k = int(x // 4); d = prog[(k + k0) % 4]; m = i % 16; q = q0 + x
            if m in (0, 3, 6, 10, 11, 14): bs.n(q, .22 if m % 2 else .4, S(d, -2) + {0: 0, 3: 12, 6: 0, 10: 10, 11: 12, 14: 7}[m], (118 if m == 0 else 102) * v)
            if m in (2, 3, 5, 7, 10, 13, 15): cv.chord(q, .12, s.voice(d, 62), (88 if m in (2, 10) else 68) * v, .002)
            if m in (4, 12, 6, 14): gt.chord(q, .1, s.voice(d, 69), (92 if m in (4, 12) else 62) * v, .006)
            if m == 0: og.chord(q, min(3.6, stop - x), s.voice(d, 65), 74 * v); dr.n(q, .2, 49, 92 * v) if k % 2 == 0 else None
            if m in (0, 6, 10): dr.n(q, .1, 36, 112 * v)
            if m in (4, 12): dr.n(q, .1, 38, 110 * v); dr.n(q, .1, 39, 78 * v)
            if m in (7, 9, 15): dr.n(q, .1, 38, 34 * v)
            dr.n(q, .1, 46 if m == 14 else 42, (74 if m % 4 == 2 else 52) * v)
            if m % 2 == 0: dr.n(q, .1, 54, 46 * v)
            if lead:
                for a, l, g in lick[(k + k0) % 4]:
                    if abs(a - (x % 4)) < .01: tp.n(q, l, S(g, 1), 108 * v); sx.n(q, l, S(g - 2, 1), 92 * v); tr.n(q, l, S(g, 0), 88 * v)
        if tag:                                                                    # two stabs close every burst
            for a, d in ((-.5, 4), (0, 0)): horns(q0 + L - .5 + a, .22, d, 118); bs.n(q0 + L - .5 + a, .22, S(d, -2), 116); dr.n(q0 + L - .5 + a, .1, 38, 104); dr.n(q0 + L - .5 + a, .1, 36, 112)
    def think(t0, t1, i):                                                          # pizzicato and marimba over a clock
        q0 = at(t0); L = at(t1) - q0; pat = [0, 2, 4, 2, 5, 4, 2, 1]
        for n in range(int(L * 2)):
            x = n / 2
            if x > L - .3: break
            d = pat[(n + i) % 8]; mr.n(q0 + x, .3, S(d, 1) + (i % 2 and n % 8 == 4), 100); mr.n(q0 + x, .3, S(d - 2, 1), 70)
            if n % 2 == 0: pz.n(q0 + x, .4, S((0, 4, 3, 4)[n // 2 % 4], -1), 106); dr.n(q0 + x, .1, 36, 72)
            else: dr.n(q0 + x, .1, 76, 58)
            dr.n(q0 + x, .1, 42, 46); dr.n(q0 + x + .25, .1, 42, 30)
        for n in range(8): dr.n(q0 + L - 1 + n / 8, .08, 38, 34 + n * 8)
    groove(c['hook'] + 1.95, c['q1'], 0)
    for i, (q, r) in enumerate((('q1', 'r1'), ('q2', 'r2'), ('q3', 'r3'), ('q4', 'r4'))): think(c[r] - 3.25 + (.02 * i), c[r], i)
    groove(c['r1'] + .1, c['q2'], 0); groove(c['r2'] + .1, c['thr'], 2)
    # the throw: drum roll, stop, falling line while it tumbles, band when it catches itself
    q = at(c['thr'])
    for n in range(8): dr.n(q + n / 8 * (1.0 / spb), .1, 38, 40 + n * 8)
    a = at(c['thr'] + 1.05); s.cue(a, 'impact', amp=.18)
    for n in range(11): mr.n(a + n * .5, .3, S(9 - n if n < 9 else 0, 1), 96); st.chord(a, 5.2, s.voice(1, 66), 78) if n == 0 else None; dr.n(a + n * .5, .1, 51, 66); bs.n(a + n * .5, .3, S(0 if n % 4 < 2 else 1, -2), 96)
    groove(c['thr'] + 3.75, c['q3'], 0); groove(c['r3'] + .1, c['los'], 2)
    # lost in the tree: almost nothing under the alarm, then found
    q = at(c['los']); st.chord(q, 5.6, s.voice(5, 60), 58)
    for n in range(6): pz.n(q + n, .3, S((5, 4, 3, 2, 3, 4)[n], -1), 82)
    groove(c['los'] + 3.0, c['q4'], 0); groove(c['r4'] + .1, c['bat'], 2)
    # flat battery: nervous pulse, then the landing
    q = at(c['bat']); L = at(c['bat'] + 3.1) - q
    for n in range(int(L * 2)): bs.n(q + n / 2, .2, S(5, -2) + (n // 4), 100 + n); (dr.n(q + n / 2, .1, 36, 86) if n % 2 == 0 else dr.n(q + n / 2, .1, 42, 60)); pz.n(q + n / 2, .2, S(5, 0) + (n // 4), 74)
    s.cue(q + L, 'impact', amp=.2); groove(c['bat'] + 3.15, c['end'], 0); groove(c['end'] + .05, dur - .35, 0)
    return s.render(dur, fade_out=.3)
