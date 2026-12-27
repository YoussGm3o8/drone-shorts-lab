"""Surf rock that loses players: every slice of wing takes an instrument out of the band. All out at 'too much', a hush, then the whole band again at double time when the plane goes twice as fast, and one long chord for the F-15."""
from music import *
def song(dur, c):
    s = Song.fit(c['fast'], 9, 150, key='E', minor=True, lo=120); b = s.beat_at; N = int(np.ceil(b(dur) / 4)) + 1
    ba = s.part('pickbass', 34, 112, 62, 8); gt = s.part('surf', 27, 100, 40, 40); g2 = s.part('dist', 29, 74, 92, 20); og = s.part('organ', 16, 60, 74, 24); br = s.part('brass', 61, 92, 54, 30); dr = s.drums(KIT_POWER, 106, 18)
    R = [40, 40, 45, 45, 40, 40, 47, 45]; LEAD = [64, 64, 67, 71, 70, 67, 64, 62, 64, 67, 69, 71, 74, 71, 69, 67]
    slow, why, roll, fall, fast, gone, w2, end = [b(c[k]) for k in ('slow', 'why', 'roll', 'fall', 'fast', 'gone', 'why2', 'end')]
    for k in range(int(np.floor(b(0) / 4)), N):
        for x in range(8):
            y = k * 4 + x * .5; r = R[k % 8]
            if y < b(0) or y > b(dur) - .4 or fall - 1 <= y < fast or (roll + 3.6) <= y < fast: continue
            f = y >= fast; lost = 0 if y < slow else min(5, int((y - slow) / (why - slow) * 5)) if y < why else 5
            if y >= end:
                if y - end < .5: br.chord(y, 5, [64, 67, 71, 76], 96); g2.chord(y, 5, [40, 47, 52], 96); ba.n(y, 5, 40, 100); dr.n(y, 2, CRASH, 118)
                if x % 2 == 0: dr.n(y, .2, KICK, 90)
                continue
            if f or lost < 5: ba.n(y, .42, r + (12 if x == 6 else 0), 104)
            elif x % 4 == 0: ba.n(y, 1.4, r, 78)
            if f or lost < 4: dr.n(y, .2, KICK if x in (0, 3, 4) else HHC, 104)
            if (f or lost < 3) and x in (2, 6): dr.n(y, .2, SNARE, 112); 
            if f: dr.n(y + .25, .1, HHC, 70)
            if f or lost < 2: g2.chord(y, .3, [r + 12, r + 19], 78 if x % 2 else 92)
            if f or lost < 1: og.chord(y, .4, [r + 24, r + 27, r + 31], 66) if x % 2 else None
            j = (k * 8 + x) % 16
            if y < why or f: [gt.n(y + d, .22, LEAD[j] + (12 if f and y >= gone else 0), 104) for d in ((0, .25) if f else (0,))]
            elif x in (0, 3, 5): gt.n(y, .7, LEAD[j], 66)
            if f and x in (0, 3): br.chord(y, .3, [r + 24, r + 28 if r == 47 else r + 27, r + 31], 88)
    for z, w in ((b(0) + .02, 96), (fast, 120), (gone, 112), (w2, 96)): dr.n(z, 2, CRASH, w)
    [dr.n(fast - 1 + i * .25, .12, (TOMH, TOMM, TOML, SNARE)[i], 80 + 9 * i) for i in range(4)]
    s.cue(fast - .5, 'reverse', beats=2.5, amp=.05); a = np.asarray(s.render(dur, fade_out=1.0)).copy()
    return a * np.interp(np.arange(len(a)) / 48000, [0, c['slow'], c['why'], c['why'] + .2, c['roll'], c['fall'], c['fast'] - .1, c['fast'], c['why2'], c['end'], dur], [1, 1, .8, .6, .7, .6, .7, 1.25, 1.2, 1.1, .9])[:, None]
