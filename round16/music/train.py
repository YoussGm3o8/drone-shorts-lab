"""Bluegrass on a train beat: a sleepy banjo while everything stands still, brushes and bass that speed up as the train pulls away (straight-eight chugging like wheels), a full fiddle-and-banjo run at 40 km/h, a dead stop when the GPS comes on, and one lonely harmonica at the end."""
from music import *
def song(dur, c):
    s = Song.fit(c['go'] + .5, 9, 126, key='G', minor=False); b = s.beat_at; D = s.drop_bar; N = int(np.ceil(b(dur) / 4)) + 1; hg = b(c['gps'] + 1.11); he = b(c['end'])
    bj = s.part('banjo', 105, 102, 84, 24); bj2 = s.part('banjo2', 105, 84, 36, 24); fd = s.part('fiddle', 110, 86, 48, 40); bs = s.part('bass', 32, 112, 64, 10); hm = s.part('harmonica', 22, 92, 64, 56); gt = s.part('guitar', 25, 82, 100, 22); dr = s.drums(KIT_BRUSH, 112, 18)
    P = [0, 0, 3, 0, 0, 5, 4, 0]; ROLL = [0, 2, 4, 7, 2, 4, 7, 4, 0, 2, 4, 7, 4, 2, 7, 4]
    T = [[(0, .5, 4), (.5, .5, 5), (1, .5, 7), (1.5, .5, 5), (2, .5, 4), (2.5, .5, 2), (3, 1, 0)], [(0, .5, 2), (.5, .5, 4), (1, 1, 5), (2, .5, 4), (2.5, .5, 2), (3, 1, 4)], [(0, .5, 7), (.5, .5, 9), (1, .5, 7), (1.5, .5, 5), (2, 1, 4), (3, .5, 5), (3.5, .5, 4)], [(0, .5, 2), (.5, .5, 1), (1, .5, 0), (1.5, .5, 1), (2, 2, 0)]]
    first = c['hook']; hu = b(c['up'])
    for k in range(N):
        q = k * 4; r = P[k % 8]; full = (q >= D * 4 - .1 and q < hg - 2) or q < hu - 1; dead = q >= hg - 2
        if dead:
            for i in range(16):
                x = q + i * .25
                if x < hg - .05: bj.n(x, .2, s.deg(r + ROLL[i], 0), 96)
                if x < hg - .05 and i % 2 == 0: dr.n(x, .1, SNARE, 84)
            continue
        if full:
            for i in range(16): bj.n(q + i * .25, .22, s.deg(r + ROLL[i], 0), 100 if i % 4 == 0 else 82); dr.n(q + i * .25, .1, SNARE, (104 if i % 8 == 4 else 58 if i % 2 else 72))
            for x, d in ((0, 0), (1, 4), (2, 0), (3, 4)): bs.n(q + x, .8, s.deg(r + d - (7 if r + d > 5 else 0), -2 if r + d <= 5 else -1), 112)
            [gt.chord(q + x, .2, [s.deg(r + d, 0) for d in (0, 2, 4)], 84) for x in (.5, 1.5, 2.5, 3.5)]; [fd.n(q + x, l * .95, s.deg(d, 1), 84) for x, l, d in T[k % 4]]; [dr.n(q + x, .2, KICK, 104) for x in (0, 2)]
        else:
            grow = clampf((q - b(c['eye'] + 2.6)) / 8)
            for i in range(0, 16, 1 if grow > .3 else 2): bj.n(q + i * .25, .4, s.deg(r + ROLL[i], 0), 66 + 24 * grow)
            bs.n(q, 1.8, s.deg(r, -2) if r <= 5 else s.deg(r - 7, -1), 88); bs.n(q + 2, 1.8, s.deg(r + 4 - 7, -1), 80)
            if grow > 0: [dr.n(q + i * .5, .1, SNARE, 40 + 50 * grow) for i in range(8)]
    for x, l, d in ((0, 1.5, 4), (1.5, .5, 5), (2, 2.4, 4), (4.6, 1, 2), (5.6, 3.6, 0)): hm.n(hg + 5.0 + x, l, s.deg(d, 0), 92)
    dr.n(D * 4, 2, CRASH, 100); a = np.asarray(s.render(dur, fade_out=.8)); t = np.arange(len(a)) / 48000; g = c['go'] + .5
    return a * np.interp(t, [0, c['up'] - .15, c['up'], g - .1, g, c['gps'] + 1.05, c['gps'] + 1.14, c['gps'] + 2, dur], [1.05, 1.0, .72, .85, 1.1, 1.1, .35, 1.9, 1.9])[:, None]
def clampf(x): return max(0., min(1., x))
