"""Honky-tonk dog show: ragtime piano, tuba and clarinet with a banjo. The band stops for the 60 kg ball, then plays the turtle home with a fanfare."""
from music import *
def song(dur, c):
    s = Song.fit(c['rub'], 8, 124, key='F', minor=False); bar = lambda x: int(round(s.beat_at(x) / 4)); N = int(np.ceil(s.beat_at(dur) / 4)) + 1; B = {k: bar(v) for k, v in c.items()}; hit = s.beat_at(c['big'] + 2.4)
    pn = s.part('honky', 3, 104, 56, 26); tb = s.part('tuba', 58, 116, 64, 14); cl = s.part('clarinet', 71, 108, 78, 34); bj = s.part('banjo', 105, 88, 40, 20); tr = s.part('trombone', 57, 104, 50, 30); tp = s.part('trumpet', 56, 100, 74, 34); st = s.part('strings', 48, 60, 64, 54); xy = s.part('xylo', 13, 92, 84, 34); bn = s.part('bassoon', 70, 108, 58, 30); dr = s.drums(0, 104, 24)
    prog = [0, 0, 3, 0, 5, 1, 4, 0]
    # syncopated rag tune in scale degrees, two four bar phrases
    tune = [[(0, .5, 4), (.5, .5, 5), (1, .5, 7), (1.5, 1, 9), (2.5, .5, 7), (3, .5, 5), (3.5, .5, 4)], [(0, .75, 2), (.75, .75, 4), (1.5, 1, 2), (3, .5, 0), (3.5, .5, 2)],
            [(0, .5, 3), (.5, .5, 5), (1, .5, 7), (1.5, 1, 10), (2.5, .5, 9), (3, .5, 7), (3.5, .5, 5)], [(0, .75, 4), (.75, .75, 2), (1.5, 1.5, 0), (3.5, .5, 4)],
            [(0, .5, 5), (.5, .5, 7), (1, .5, 9), (1.5, 1, 11), (2.5, .5, 9), (3, .5, 7), (3.5, .5, 5)], [(0, .75, 8), (.75, .75, 6), (1.5, 1, 5), (3, .5, 3), (3.5, .5, 5)],
            [(0, .5, 6), (.5, .5, 4), (1, .5, 6), (1.5, .5, 8), (2, 1, 7), (3, .5, 5), (3.5, .5, 4)], [(0, .5, 7), (.5, .5, 4), (1, .5, 2), (1.5, 1.5, 0)]]
    def oom(k, d, v=1.0, stop=1e9):
        for x, g in ((0, 0), (1, None), (2, 4), (3, None)):
            q = k * 4 + x
            if q > stop: return
            if g is not None: tb.n(q, .7, s.deg(d + g, -2 if g == 0 else -3), 112 * v)
            else: pn.chord(q, .3, s.voice(d, 64), 88 * v, .004)
            bj.chord(q + .5, .2, s.voice(d, 67), 78 * v, .012)
    for k in range(N - 1):
        q = k * 4; d = prog[k % 8]; j = k % 8
        if B['hook'] <= k < B['wake']:                                            # straight in with the tune
            oom(k, d)
            for x, l, g in tune[j]: cl.n(q + x, l * .9, s.deg(g, 1), 108); pn.n(q + x, l * .8, s.deg(g, 0), 92)
            dr.pattern([k], 16, {36: 'x.......x.......', 38: '....x.......x...', 42: 'x.x.x.x.x.x.x.x.'}, 80, humanize=4)
        elif k < B['how']:                                                         # asleep: lazy bassoon, then it wakes
            for x, l, g in ((0, 1.4, 0), (1.5, .5, 2), (2, 1.9, 4 if k % 2 else 1)): bn.n(q + x, l, s.deg(g, -1), 100)
            pn.chord(q + 1, .4, s.voice(d, 62), 66); pn.chord(q + 3, .4, s.voice(d, 62), 66); st.chord(q, 3.9, s.voice(d, 62), 50); tb.n(q, 1.2, s.deg(d, -2), 78)
        elif k < B['rub']:                                                         # light sneaky walk
            for i, g in enumerate((0, 2, 4, 5, 4, 2, 1, 4)): xy.n(q + i * .5, .3, s.deg(d + g, 0), 92); bn.n(q + i * .5, .3, s.deg(d + (g if i % 2 == 0 else 0), -1), 84)
            for x in (1, 3): pn.chord(q + x, .3, s.voice(d, 64), 80)
            tb.n(q, .6, s.deg(d, -2), 104); tb.n(q + 2, .6, s.deg(d + 4, -3), 104); dr.pattern([k], 16, {42: '..x...x...x...x.', 37: '....x.......x...', 36: 'x.......x.......'}, 76, humanize=4)
        elif B['big'] <= k and q < hit + 1.5:                                      # the big ball: drum roll, low notes
            if q < hit:
                for i in range(16): (dr.n(q + i / 4, .1, 38, 34 + 3.2 * i + (20 if q + 4 >= hit else 0)) if q + i / 4 < hit - .1 else None)
                for x, g in ((0, 0), (1, 1), (2, 0), (3, 1)): (tb.n(q + x, .5, s.deg(g, -2), 104) if q + x < hit - .1 else None); (bn.n(q + x + .5, .3, s.deg(g + 2, -1), 92) if q + x + .5 < hit - .1 else None)
        elif k < B['fin'] or k < B['jud']:                                         # full band
            fin = k >= B['fin']; oom(k, d, 1.0)
            for x, l, g in tune[j]: cl.n(q + x, l * .9, s.deg(g, 1), 110); (tp.n(q + x, l * .85, s.deg(g, 0), 100) if fin or k >= B['dod'] else None); (xy.n(q + x, .3, s.deg(g, 1), 86) if k >= B['sla'] else None)
            if k % 2: tr.n(q + 2.5, .4, s.deg(d + 2, -1), 100); tr.n(q + 3, .9, s.deg(d + 4, -1), 104)
            else: tr.n(q, .9, s.deg(d, -1), 100)
            dr.pattern([k], 16, {36: 'x.....x.x.......', 38: '....x.......x..x', 42: 'x.xxx.xxx.xxx.xx', 49: 'x...............' if k in (B['rub'], B['sla'], B['dod'], B['fin']) else '................', 56: '..x.......x.....' if k >= B['sla'] else '................'}, 86, humanize=4)
        elif k < B['end']:                                                         # judges: polite, then the cat
            t0 = s.beat_at(c['jud'] + 2.3)
            for x in range(4):
                if q + x < t0 - .2: xy.n(q + x, .3, s.deg((0, 2, 4, 7)[x], 1), 98); pn.chord(q + x, .25, s.voice(d, 66), 80); tb.n(q + x, .4, s.deg((0, 4)[x % 2], -2), 96)
        else:
            oom(k, d, .92)
            for x, l, g in tune[j]: cl.n(q + x, l * .9, s.deg(g, 1), 104); xy.n(q + x, .3, s.deg(g, 1), 84)
            dr.pattern([k], 16, {36: 'x.......x.......', 38: '....x.......x...', 42: 'x.x.x.x.x.x.x.x.'}, 80, humanize=4)
    s.cue(hit, 'impact', amp=.3); s.cue(hit, 'sub', amp=.22); s.cue(B['rub'] * 4, 'riser', beats=2, amp=.06)
    t0 = s.beat_at(c['jud'] + 2.5)
    for i, g in enumerate((4, 3, 2)): tr.n(t0 + i * .62, .55, s.deg(g, -1) - (i % 2), 116); bn.n(t0 + i * .62, .55, s.deg(g, -1) - (i % 2), 90)
    tr.n(t0 + 1.86, 1.7, s.deg(1, -1), 118); tb.n(t0 + 1.86, 1.7, s.deg(1, -2), 110)
    e = (N - 1) * 4; pn.chord(e, 1.2, s.voice(0, 66), 104); tb.n(e, 1, s.deg(0, -2), 114); cl.n(e, 1.2, s.deg(7, 1), 106)
    return s.render(dur, fade_out=.6)
