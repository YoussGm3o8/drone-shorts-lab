# D minor and big empty space, a sad stop, a clock while the code is changed, then it opens up in D major
from music import *
def song(dur, c):
    s = Song.fit(c['up'], 8, 96, key='D', minor=True)
    P = s.part('pad', 89, 84, 50, 95); H = s.part('strings', 48, 80, 76, 90); B = s.part('bass', 38, 100, 64, 10); A = s.part('arp', 88, 74, 92, 70); L = s.part('lead', 80, 58, 40, 60); K = s.part('bell', 11, 78, 84, 70); D = s.drums(KIT_ROOM, 112, 30)
    ub = s.beat_at(c['up']); sb = s.beat_at(c['small']); nb = s.beat_at(c['no']); fb = s.beat_at(c['fix']); s.cue(0, 'impact', amp=.5)
    prog = [0, 5, 3, 4, 0, 5, 3, 4]
    for b in range(8):
        x, r = b * 4, prog[b]
        if x >= ub - .1: break
        P.chord(x, 4, [s.deg(r + v, 0) for v in (0, 2, 4)], 70); B.n(x, 3.6, s.deg(r, -2), 92)
        for i, d in enumerate([0, 4, 7, 9]): K.n(x + i, .9, s.deg(r + d, 1), 60 + 8 * (i == 0))
        if x < nb: 
            for i in (0, 2.5): D.n(x + i, .2, 36, 96)
            D.n(x + 2, .2, 38, 74)
            for i in range(8): D.n(x + i * .5, .1, 42, 46 + 16 * (i % 2))
    x = fb
    while x < ub - .2: D.n(x, .1, 37, 60 + 45 * (x - fb) / (ub - fb)); D.n(x + .5, .1, 42, 58); x += 1
    s.cue(ub - 4, 'riser', beats=4, amp=.12); s.cue(ub, 'impact', amp=.7)
    M = [[50, 54, 57, 62], [55, 59, 62, 67], [59, 62, 66, 71], [57, 61, 64, 69]]; end = s.beat_at(dur); b = 0; mel = [[(0, 78, 1.5), (1.5, 81, .5), (2, 86, 2)], [(0, 83, 1.5), (1.5, 81, .5), (2, 78, 2)], [(0, 74, 1.5), (1.5, 78, .5), (2, 83, 2)], [(0, 81, 3.5)]]
    while ub + b * 4 < end:
        x = ub + b * 4; m = M[b % 4]; H.chord(x, 4, m, 82); P.chord(x, 4, [v + 12 for v in m[:3]], 66)
        for i in range(8): B.n(x + i * .5, .42, m[0] - 24, 108 if i % 4 == 0 else 88)
        for i, k in enumerate([0, 1, 2, 3, 2, 3, 1, 2]): A.n(x + i * .5, .5, m[k] + 12, 72)
        for q, v, d in mel[b % 4]: L.n(x + q, d, v, 88)
        for i in range(4): D.n(x + i, .2, 36, 106); D.n(x + i + .5, .1, 46, 62)
        D.n(x + 1, .2, 38, 98); D.n(x + 3, .2, 38, 100); b += 1
    a = np.asarray(s.render(dur, fade_out=1.0)); return a * np.interp(np.arange(len(a)) / 48000, [0, c['no'] - .2, c['no'] + .1, c['up'] - .1, c['up']], [.8, .8, .5, .62, 1])[:, None]
