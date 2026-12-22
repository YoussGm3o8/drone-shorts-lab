"""Stadium samba: batucada drums, whistle, brass riffs and a chant. A new percussion layer each time a fan is switched on; everything stops when the ball goes."""
from music import *
def song(dur, c):
    s = Song.fit(c['a'], 1, 104, key='G', minor=False); D = s.drop_bar; bar = lambda x: int(round(s.beat_at(x) / 4)); N = int(np.ceil(s.beat_at(dur) / 4)) + 1
    br = s.part('brass', 61, 100, 60, 45); tb = s.part('trombone', 57, 88, 40, 45); cav = s.part('cavaquinho', 24, 86, 92, 30); pn = s.part('piano', 0, 80, 36, 35); bs = s.part('bass', 33, 108, 64, 8); ch = s.part('choir', 52, 66, 64, 70); wh = s.part('whistle', 78, 60, 84, 50); dr = s.drums(KIT_STANDARD, 108, 24)
    dp = bar(c['drop'] + 1.0); en = bar(c['end']); L = [bar(c[k]) for k in ('d', 'e', 'g', 'h')]; prog = [0, 5, 1, 4, 0, 5, 1, 4]
    bat = {54: 'x.xxx.xxx.xxx.xx', 70: 'xoxoxoxoxoxoxoxo'}                                   # tambourine, shaker
    def groove(k, lv, v=1):
        dr.pattern([k], 16, {36: '..x...x...x...x.', 41: 'x.......x.......', 45: '....x.......x.x.', **bat}, int(84 * v), humanize=4)      # surdo answers on 2 and 4
        if lv >= 0: dr.pattern([k], 16, {38: 'x..xx.x.x..xx.x.' if k % 2 else 'xo.xo.x.xo.xo.xo'}, int(66 * v), humanize=5)
        if lv >= 1: dr.pattern([k], 16, {67: 'x.x..x.x.x..x.x.' if k % 2 else '.x.x.xx.x.x..x..', 68: '...x....x...x...'}, int(72 * v))        # agogo
        if lv >= 2: dr.pattern([k], 16, {63: 'x..x..x.x..x..xx', 64: '..x..x...x..x...'}, int(80 * v))
        if lv >= 3: dr.pattern([k], 16, {49: 'x...............' if k % 2 == 0 else '................', 39: '....x.......x...'}, int(76 * v))
    def harm(k, i, lv):
        d = prog[i % 8]; q = k * 4
        for x, l, g in ((0, .6, 0), (1.5, .4, 4), (2, .6, 4), (3.5, .4, 0)): bs.n(q + x, l, s.deg(d + g, -2 if g else -1), 104)
        for x in (0, .75, 1.5, 2, 2.75, 3.25): cav.chord(q + x, .16, s.voice(d, 71), 78, .008)
        if lv >= 1: [pn.chord(q + x, .2, s.voice(d, 66), 80) for x in (.5, 1.25, 2.5, 3.25)]
    A = [[(0, .4, 4), (.75, .4, 4), (1.5, .4, 5), (2, .7, 4), (3, .7, 2)], [(0, .4, 5), (.75, .4, 5), (1.5, .4, 7), (2, 1.4, 5)], [(0, .4, 3), (.75, .4, 3), (1.5, .4, 5), (2, .7, 3), (3, .7, 1)], [(0, .4, 1), (.5, .4, 2), (1, .4, 3), (1.5, .4, 4), (2.25, 1.2, 6)]]
    # intro: whistle and drum call
    for x in (0, .5, 1, 1.25, 1.5, 2, 2.5): wh.n(x, .16, 91, 96)
    dr.pattern([0], 16, {38: 'x..x..x.x.x.xxxx', 41: 'x...x...x...x.x.'}, 88); s.cue(D * 4, 'impact', amp=.25)
    for k in range(D, dp):
        lv = sum(k >= x for x in L); i = k - D; groove(k, lv); harm(k, i, lv)
        if i % 8 < 4 or lv >= 1:
            for x, l, g in A[i % 4]: br.n(k * 4 + x, l, s.deg(g, 0) + 12 * (lv >= 3) * 0, 98); tb.n(k * 4 + x, l, s.deg(g - 2, 0), 78)
        if lv >= 2: ch.chord(k * 4, 3.6, s.voice(prog[i % 8], 69), 72)
        if i % 4 == 3: [wh.n(k * 4 + 3 + x, .12, 91, 88) for x in (0, .25, .5)]
    for k in L: dr.n(k * 4, 1, 49, 106); s.cue(k * 4, 'riser', beats=3, amp=.07)
    # the drop: silence, a sad trombone, one lonely surdo
    q = dp * 4; dr.n(q, .4, 55, 84)
    for i, p in enumerate((4, 3, 2)): tb.n(q + 1.5 + i * .75, .65, s.deg(p, 0) - 1, 92)
    tb.n(q + 3.75, 2.0, s.deg(0, 0) - 1, 100)
    e0 = c['end']; k0 = int(np.floor(s.beat_at(e0) / 4 + .5)); s.cue(k0 * 4, 'impact', amp=.3); dr.n(k0 * 4, 1, 49, 112)
    for k in range(k0, N):
        i = k - k0; groove(k, 3); harm(k, i, 2); ch.chord(k * 4, 3.6, s.voice(prog[i % 8], 69), 74)
        for x, l, g in A[i % 4]: br.n(k * 4 + x, l, s.deg(g, 0), 104); tb.n(k * 4 + x, l, s.deg(g - 2, 0), 84)
    return s.render(dur, fade_out=.5)
