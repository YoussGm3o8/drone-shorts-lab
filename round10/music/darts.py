"""Funfair swing: calliope and accordion oom-pah in the first half, then the same tune with a fat funk band once the drone can see."""
from music import *
def song(dur, c):
    s = Song.fit(c['p1'], 14, 132, key='C', minor=False); b = lambda t: s.beat_at(t); D = s.drop_bar; N = int(np.ceil(b(dur) / 4)) + 1; bar = lambda k: int(round(b(c[k]) / 4))
    ca = s.part('calliope', 82, 74, 74, 45); ac = s.part('accordion', 21, 82, 44, 30); tu = s.part('tuba', 58, 108, 60, 15); pz = s.part('pizz', 45, 88, 90, 30); gl = s.part('glock', 9, 78, 84, 45); bs = s.part('bass', 36, 108, 64, 8); cl = s.part('clav', 7, 92, 40, 15); br = s.part('brass', 61, 100, 74, 35); org = s.part('organ', 16, 72, 50, 25); dr = s.drums(KIT_STANDARD, 104, 18)
    prog = [0, 0, 4, 4, 4, 4, 0, 0]; prog2 = [0, 0, 3, 3, 4, 3, 0, 4]
    A = [(0, .4, 7), (.67, .3, 6), (1, .4, 7), (1.67, .3, 9), (2, .4, 8), (2.67, .3, 7), (3, .8, 4), (4, .4, 5), (4.67, .3, 4), (5, .4, 5), (5.67, .3, 7), (6, 1.6, 4), (8, .4, 8), (8.67, .3, 7), (9, .4, 8), (9.67, .3, 10), (10, .4, 9), (10.67, .3, 8), (11, .8, 6), (12, .4, 6), (12.67, .3, 7), (13, .4, 8), (13.67, .3, 6), (14, 1.6, 7)]
    def fair(a, z, tune=1, v=1):
        for k in range(a, z):
            d = prog[(k - a) % 8]; q = k * 4
            for x, g in ((0, 0), (2, 4)): tu.n(q + x, .6, s.deg(d + g, -2 if d + g > 2 else -1), 100 * v)
            for x in (1, 3): ac.chord(q + x, .28, s.voice(d, 64), 88 * v); pz.chord(q + x, .2, s.voice(d, 72), 70 * v)
            dr.n(q, .2, KICK, 88 * v); dr.n(q + 2, .2, KICK, 80 * v)
            for x in (1, 3): dr.n(q + x, .2, SNARE, 58 * v)
            for x in (0, .67, 1, 1.67, 2, 2.67, 3, 3.67): dr.n(q + x, .1, HHC, 48 * v)
        if tune:
            for k in range(a, z, 4):
                for x, l, g in A:
                    if k * 4 + x < z * 4 - .1: ca.n(k * 4 + x, l, s.deg(g, 1), 96); gl.n(k * 4 + x, l, s.deg(g, 2), 54)
    why, eye, p2, end = bar('why'), bar('eye'), bar('p2'), bar('end'); fair(0, why); 
    # the score: a slow, slightly drunk version
    for k in range(why, eye):
        q = k * 4; d = [5, 3][(k - why) % 2]; tu.n(q, 1.2, s.deg(d, -2), 88); [pz.n(q + x, .2, s.deg(d + g, 0), 78) for x, g in ((1, 2), (1.67, 4), (2, 2), (3, 4))]; dr.n(q + 2, .2, RIM, 60)
    for k in range(eye, D):
        q = k * 4; u = (k - eye + 1) / max(1, D - eye)
        for i in range(8): cl.n(q + i * .5, .2, s.deg(0, 0) if i % 2 == 0 else s.deg([4, 6, 7, 6][i // 2], 0), 58 + 34 * u); dr.n(q + i * .5, .1, HHC, 50 + 30 * u)
        org.chord(q, 3.8, s.voice([3, 4][(k - eye) % 2], 60), 50 + 20 * u); dr.n(q, .2, KICK, 90); 
        if k == D - 1: [dr.n(q + 2 + i * .25, .1, SNARE, 58 + 7 * i) for i in range(8)]
    s.cue(D * 4, 'riser', beats=8, amp=.1); s.cue(D * 4, 'impact', amp=.25); dr.n(D * 4, 1, CRASH, 100)
    for k in range(D, N):
        d = prog2[(k - D) % 8]; q = k * 4
        for x, g, l in ((0, 0, .3), (.67, 0, .2), (1.67, 6, .2), (2, 7, .3), (2.67, 4, .2), (3.33, 6, .3)): bs.n(q + x, l, s.deg(d + g, -2) if g < 7 else s.deg(d, -1), 104)
        for x in (.67, 1, 1.67, 2.67, 3, 3.67): cl.chord(q + x, .14, s.voice(d, 62, n=3), 84)
        for x in (0, 1.67, 2.33): dr.n(q + x, .2, KICK, 104)
        for x in (1, 3): dr.n(q + x, .2, SNARE, 102); dr.n(q + x, .2, CLAP, 70)
        for x in (0, .67, 1, 1.67, 2, 2.67, 3, 3.67): dr.n(q + x, .1, HHC, 66)
        if k % 2 == D % 2: br.chord(q + 3, .25, s.voice(d, 69), 96); br.chord(q + 3.67, .3, s.voice(d, 69), 102)
    for k in range(D, N, 4):
        for x, l, g in A: ca.n(k * 4 + x, l, s.deg(g, 1), 90); org.n(k * 4 + x, l, s.deg(g, 0), 72)
    for k in range(end, N, 2): br.chord(k * 4, 1.4, s.voice(0, 70, n=4), 100)
    return s.render(dur, fade_out=.8)
