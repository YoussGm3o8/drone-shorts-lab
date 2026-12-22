"""Music box fairy tale that turns into a bouncy candy march once the trail comes back to life. RTL's part is a pompous brass bit that stops dead on the tower."""
from music import *
def song(dur, c):
    s = Song.fit(c['eat'], 12, 116, key='D', minor=False); bar = lambda x: int(round(s.beat_at(x) / 4)); N = int(np.ceil(s.beat_at(dur) / 4)) + 1; B = {k: bar(v) for k, v in c.items()}; bonk = s.beat_at(c['bonk'] + 1.9)
    mb = s.part('musicbox', 10, 104, 54, 50); ce = s.part('celesta', 8, 88, 80, 44); hp = s.part('harp', 46, 82, 40, 44); st = s.part('strings', 48, 62, 64, 54); bs = s.part('bass', 32, 104, 64, 8); tb = s.part('tuba', 58, 108, 64, 16); br = s.part('horns', 60, 96, 70, 40); pz = s.part('pizz', 45, 96, 36, 28); mr = s.part('marimba', 12, 96, 84, 26); fl = s.part('flute', 73, 92, 50, 40); dr = s.drums(8, 92, 18)
    prog = [0, 5, 3, 4, 0, 5, 1, 4]
    tune = [[(0, 1, 4), (1, .5, 7), (1.5, .5, 6), (2, 1, 4), (3, 1, 2)], [(0, 1, 5), (1, .5, 4), (1.5, .5, 2), (2, 2, 0)], [(0, 1, 3), (1, .5, 5), (1.5, .5, 7), (2, 1, 9), (3, 1, 7)], [(0, .5, 8), (.5, .5, 7), (1, .5, 6), (1.5, .5, 4), (2, 2, 1)], [(0, 1, 4), (1, .5, 7), (1.5, .5, 6), (2, 1, 7), (3, 1, 9)], [(0, 1, 7), (1, .5, 5), (1.5, .5, 4), (2, 2, 2)], [(0, .5, 1), (.5, .5, 2), (1, .5, 3), (1.5, .5, 5), (2, 1, 8), (3, 1, 7)], [(0, .5, 6), (.5, .5, 7), (1, .5, 8), (1.5, .5, 6), (2, 2, 7)]]
    for k in range(N - 1):
        q = k * 4; d = prog[k % 8]
        if k >= B['up'] and k < B['eat']:                                                     # RTL: pompous march, cut by the tower
            for x in (0, 1, 2, 3):
                if q + x < bonk - .1: tb.n(q + x, .6, s.deg((0, 4)[x % 2], -2), 116); br.chord(q + x + .5, .3, s.voice(0 if k % 2 == 0 else 4, 62), 92); dr.n(q + x, .2, 38, 74); dr.n(q + x + .5, .1, 38, 50)
            for x, l, g in ((0, .75, 0), (.75, .25, 0), (1, .9, 4), (2, .75, 7), (2.75, .25, 6), (3, .9, 7)):
                if q + x < bonk - .1: br.n(q + x, l * .85, s.deg(g + (k % 2), 0), 112)
            continue
        if k < B['eat']:                                                                      # fairy tale: music box over harp
            for i, g in enumerate((0, 2, 4, 7, 4, 2, 4, 7)): hp.n(q + i * .5, .6, s.deg(d + g, -1), 72)
            for x, l, g in tune[k % 8]: mb.n(q + x, l, s.deg(g, 1), 108)
            st.chord(q, 3.95, s.voice(d, 62), 60); bs.n(q, 3.6, s.deg(d, -2), 84)
            if k >= B['drop']: dr.pattern([k], 16, {42: '..x...x...x...x.', 36: 'x.......x.......'}, 62); pz.n(q + 1, .3, s.deg(d + 2, 0), 78); pz.n(q + 3, .3, s.deg(d + 4, 0), 78)
            continue
        for x, g in ((0, 0), (1, 4), (2, 0), (3, 4)): bs.n(q + x, .7, s.deg(d + g, -2 if g == 0 else -3), 112)          # candy march
        for x in range(4): pz.chord(q + x + .5, .25, s.voice(d, 66), 92, .004)
        for i, g in enumerate((0, 2, 4, 2, 7, 4, 2, 4)): mr.n(q + i * .5, .35, s.deg(d + g, 0), 84)
        for x, l, g in tune[k % 8]: fl.n(q + x, l * .92, s.deg(g, 0), 104); ce.n(q + x, l, s.deg(g, 1), 96); (mb.n(q + x, l, s.deg(g + 2, 1), 82) if k >= B['nom'] else None)
        st.chord(q, 3.95, s.voice(d, 69), 74); dr.pattern([k], 16, {36: 'x.......x..x....', 39: '....x.......x...', 42: 'x.xxx.xxx.xxx.xx', 54: '..x...x...x...x.'}, 84, humanize=4)
        if k >= B['home']: br.chord(q, 3.9, s.voice(d, 62), 72)
    s.cue(B['eat'] * 4, 'riser', beats=3, amp=.09); s.cue(bonk, 'impact', amp=.25)
    for i, g in enumerate((7, 6, 5, 4, 3, 2, 1, 0)): mb.n(bonk + 1.2 + i * .33, .5, s.deg(g, 1), 84)
    e = (N - 1) * 4; ce.chord(e, 1.5, s.voice(0, 74), 98); bs.n(e, 1, s.deg(0, -2), 108); mb.n(e, 1.5, s.deg(7, 1), 104)
    return s.render(dur, fade_out=.6)
