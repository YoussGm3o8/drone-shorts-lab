"""Bluegrass hoedown. Banjo rolls and boom-chick guitar, fiddle on the tune; every step of wind adds a player, and the band falls apart when a drone lets go. The cow gets a harmonica."""
from music import *
def song(dur, c):
    s = Song.fit(c['w3'], 3, 132, key='A', minor=False); bar = lambda x: int(round(s.beat_at(x) / 4)); N = int(np.ceil(s.beat_at(dur) / 4)) + 1
    bj = s.part('banjo', 105, 96, 40, 22); gt = s.part('guitar', 25, 84, 88, 22); fd = s.part('fiddle', 110, 92, 74, 40); f2 = s.part('fiddle2', 110, 66, 100, 40); md = s.part('mandolin', 25, 74, 24, 30); bs = s.part('upright', 32, 112, 64, 10); hm = s.part('harmonica', 22, 98, 60, 45); dr = s.drums(0, 96, 18)
    B = {k: bar(v) for k, v in c.items()}; prog = [0, 0, 3, 0, 0, 0, 4, 0]; lv = lambda k: sum(k >= B[x] for x in ('w3', 'w6', 'w9', 'w15', 'w18'))
    tune = [[(0, .5, 4), (.5, .5, 5), (1, .5, 4), (1.5, .5, 2), (2, 1, 0), (3, .5, 0), (3.5, .5, 1)], [(0, .5, 2), (.5, .5, 2), (1, .5, 1), (1.5, .5, 0), (2, 1.6, 2)], [(0, .5, 5), (.5, .5, 7), (1, .5, 5), (1.5, .5, 4), (2, 1, 3), (3, 1, 5)], [(0, .5, 4), (.5, .5, 5), (1, .5, 4), (1.5, .5, 2), (2, 1.6, 0)], [(0, .5, 4), (.5, .5, 5), (1, .5, 4), (1.5, .5, 2), (2, 1, 0), (3, .5, 0), (3.5, .5, 1)], [(0, .5, 2), (.5, .5, 4), (1, .5, 5), (1.5, .5, 7), (2, 1.6, 7)], [(0, .5, 8), (.5, .5, 7), (1, .5, 5), (1.5, .5, 4), (2, .5, 3), (2.5, .5, 2), (3, 1, 1)], [(0, .5, 0), (.5, .5, 0), (1, .5, 1), (1.5, .5, 2), (2, 1.6, 0)]]
    cows = [(B['cow1'], B['w15']), (B['cow2'], B['end'])]
    for k in range(N - 1):
        i = k % 8; d = prog[i]; q = k * 4; L = lv(k); cow = any(a <= k < b for a, b in cows); fin = k >= B['end']; v = .8 if k < B['w3'] else 1
        if cow:                                                                                   # everybody stops, except one harmonica and an unbothered bass
            for x, l, g in ((0, .9, 0), (1, .45, 2), (1.5, .45, 4), (2, 1.8, 2)) if k % 2 == 0 else ((0, .9, 1), (1, .9, 2), (2, 1.8, 0)): hm.n(q + x, l, s.deg(g, 0), 96); hm.n(q + x, l, s.deg(g + 2, 0), 80)
            for x in (0, 2): bs.n(q + x, .8, s.deg(0 if x == 0 else 4, -2 if x == 0 else -3), 100)
            dr.pattern([k], 16, {37: '....x.......x...'}, 70); continue
        for x, g in ((0, 0), (2, 4)): bs.n(q + x, .8, s.deg(d + g, -2 if g == 0 else -3), 112)
        for x in (1, 3): gt.chord(q + x, .3, s.voice(d, 64), int(84 * v), .012)
        roll = [0, 4, 2, 7, 4, 2, 7, 4] if k % 2 == 0 else [2, 4, 7, 2, 4, 7, 4, 2]; [bj.n(q + j * .5, .45, s.deg(d + g, 0), int((98 if j % 3 == 0 else 80) * v)) for j, g in enumerate(roll)]
        dr.pattern([k], 16, {36: 'x.......x.......', 39: '....x.......x...'}, int(86 * v), humanize=5)
        if L >= 1:
            for x, l, g in tune[i]: fd.n(q + x, l * .95, s.deg(g, 0), 96)
        if L >= 2: dr.pattern([k], 16, {42: '..x...x...x...x.', 54: '....x.......x...'}, 70)
        if L >= 3: [md.chord(q + x, .18, s.voice(d, 74), 82) for x in (.5, 1, 1.5, 2.5, 3, 3.5)]
        if L >= 4: dr.pattern([k], 16, {38: 'xo.xxo.xxo.xxo.x', 36: 'x...x...x...x...'}, 72, humanize=5); [f2.n(q + x, l * .95, s.deg(g + 2, 0), 84) for x, l, g in tune[i]]
        if L >= 5: [bj.n(q + j * .25, .22, s.deg(d + g, 1), 76) for j, g in enumerate([0, 2, 4, 2] * 4)]
    for key in ('w6', 'w9', 'w12', 'w15', 'w18'): dr.n(B[key] * 4, 1, 49, 100); s.cue(B[key] * 4, 'riser', beats=2, amp=.06)
    s.cue(B['w21'] * 4, 'impact', amp=.3)
    e = (N - 1) * 4; [p.chord(e, 1.2, s.voice(0, 66), 96, .02) for p in (gt, bj)]; bs.n(e, 1.2, s.deg(0, -2), 110); dr.n(e, 1, 49, 96)
    return s.render(dur, fade_out=.6)
