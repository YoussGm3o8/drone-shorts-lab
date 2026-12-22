"""Arcade kart music at full speed: slap bass, synth brass, breakbeat. Every power-up adds a layer and goes up a step. Then lift music while everybody waits for the stock drone."""
from music import *
def song(dur, c):
    s = Song.fit(c['go'], 2, 146, key='A', minor=False); D = s.drop_bar; bar = lambda k: int(round(s.beat_at(c[k]) / 4)); N = int(np.ceil(s.beat_at(dur) / 4)) + 1
    ld = s.part('lead', 81, 82, 74, 45, 30); l2 = s.part('lead2', 80, 62, 40, 50, 30); br = s.part('brass', 62, 92, 50, 40); bs = s.part('slap', 36, 112, 64, 8); gt = s.part('gtr', 27, 78, 96, 30); og = s.part('organ', 17, 62, 24, 40); st = s.part('strings', 50, 58, 64, 60); dr = s.drums(KIT_ELECTRONIC if 'KIT_ELECTRONIC' in globals() else KIT_STANDARD, 108, 18)
    ep = s.part('ep', 4, 84, 50, 45, 40); fl = s.part('flute', 73, 78, 80, 60); ab = s.part('upright', 32, 96, 64, 20)
    ks = ['p1', 'p2', 'p3', 'p4', 'race']; B = {k: bar(k) for k in ('go', *ks, 'fin', 'wait', 'end')}; back = int(np.floor(s.beat_at(c['wait'] + 5.0) / 4))
    lvl = lambda k: sum(k >= B[x] for x in ks); up = lambda k: [0, 0, 1, 2, 3, 3][lvl(k)] if k < B['wait'] else 3
    prog = [0, 0, 3, 4]; M = [[(0, .5, 4), (.75, .25, 4), (1, .5, 7), (1.75, .5, 6), (2.5, .5, 4), (3, .75, 5)], [(0, .5, 4), (.75, .5, 2), (1.5, .5, 4), (2.25, 1.4, 2)], [(0, .5, 5), (.75, .25, 5), (1, .5, 8), (1.75, .5, 7), (2.5, .5, 5), (3, .75, 7)], [(0, .5, 6), (.75, .5, 7), (1.5, .5, 8), (2.25, .5, 6), (3, .75, 4)]]
    # grid: engines ready, toms and a held organ, one hit per count
    for k in range(0, D):
        for i in range(8): bs.n(k * 4 + i * .5, .3, s.deg(0, -1), 88 + 3 * i)
        dr.pattern([k], 16, {KICK: 'x...x...x...x...', HHC: 'x.x.x.x.x.x.xxxx'}, 80)
    og.chord(0, D * 4 - .3, s.voice(4, 64), 80); [dr.n(D * 4 - 2 + i * .25, .1, SNARE, 62 + 7 * i) for i in range(8)]; s.cue(D * 4, 'riser', beats=6, amp=.1); s.cue(D * 4, 'impact', amp=.3)
    def full(a, z):
        for k in range(a, z):
            L = lvl(k); o = up(k); d = prog[(k - D) % 4]; q = k * 4
            for x, l, g, v in ((0, .4, 0, 116), (.75, .2, 0, 90), (1.5, .3, 7, 108), (2, .4, 0, 110), (2.75, .2, 4, 92), (3.25, .2, 6, 96), (3.5, .3, 7, 106)): bs.n(q + x, l, s.deg(d + (g if g < 7 else 7), -2) + o + (12 if g == 7 else 0) * 0, v)
            for x in (.5, 1.5, 2.5, 3.5): gt.chord(q + x, .14, [p + o for p in s.voice(d, 66)], 82, .008)
            if L >= 1: [og.chord(q + x, .2, [p + o for p in s.voice(d, 70, n=3)], 70) for x in (0, .75, 2.25, 3)]
            if L >= 2: br.chord(q, .3, [p + o for p in s.voice(d, 67)], 96); br.chord(q + 1.5, .25, [p + o for p in s.voice(d, 67)], 88)
            if L >= 4: st.chord(q, 3.9, [p + o for p in s.voice(d, 74)], 74)
            for x, l, g in M[(k - D) % 4]:
                ld.n(q + x, l, s.deg(g, 1) + o, 100)
                if L >= 3: l2.n(q + x, l, s.deg(g - 2, 1) + o, 84)
            dr.pattern([k], 16, {KICK: 'x..x..x...x.....' if L < 3 else 'x...x...x...x...', SNARE: '....x..o.o..x..o', HHC: 'x.xxx.xxx.xxx.xx', HHO: '..............x.'}, 100, humanize=4)
            if L >= 2: dr.pattern([k], 16, {TAMB: '....x.......x...', SHAKER: 'xoxoxoxoxoxoxoxo'}, 62)
    full(D, B['wait'])
    for k in ks: b = B[k]; dr.n(b * 4, 1, CRASH, 108); [dr.n(b * 4 - 1 + i * .25, .1, TOMH if i < 2 else TOML, 96) for i in range(4)]
    s.cue(B['fin'] * 4 + 4, 'riser', beats=4, amp=.1); w = B['wait']; dr.n(w * 4, .4, CRASH, 80)
    # lift music
    for k in range(w, back):
        d = [0, 5, 1, 4][(k - w) % 4]; q = k * 4; ab.n(q, 1.3, s.deg(d, -1) + 3, 90); ab.n(q + 1.5, .4, s.deg(d + 4, -1) + 3, 78); ab.n(q + 2, 1.3, s.deg(d + 4, -1) + 3, 84)
        for x in (0, 1.5, 2.5, 3.5): ep.chord(q + x, .35, [p + 3 for p in s.voice(d, 65, n=4)], 66, .01)
        for x, l, g in [[(0, 1.4, 6), (1.5, .4, 4), (2, 1.8, 2)], [(0, .9, 4), (1, .4, 2), (1.5, 2.2, 4)], [(0, 1.4, 5), (1.5, .4, 3), (2, 1.8, 1)], [(0, 3, 4)]][(k - w) % 4]: fl.n(q + x, l, s.deg(g, 1) + 3, 82)
        dr.pattern([k], 16, {RIM: 'x..x..x...x..x..', SHAKER: 'xoxoxoxoxoxoxoxo', KICK: 'x.....x.x.....x.'}, 58)
    s.cue(back * 4, 'impact', amp=.2); dr.n(back * 4, 1, CRASH, 100); full(back, N)
    return s.render(dur, fade_out=.5)
