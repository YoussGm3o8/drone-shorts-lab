"""Beach calypso: steel drums, marimba offbeats, congas. Breaks down for the crash, snare tension for the last bar, full band for the win."""
from music import *
def song(dur, c):
    s = Song.fit(c['r3'] + 1.25, 7, 118, key='F', minor=False); b = lambda t: s.beat_at(t); D = s.drop_bar
    lead = s.part('steel', 114, 112, 70, 55); ld2 = s.part('steel2', 114, 78, 40, 60); mar = s.part('marimba', 12, 96, 84, 35); bs = s.part('bass', 33, 104, 64, 10); gt = s.part('guitar', 24, 70, 30, 30); br = s.part('brass', 61, 92, 74, 45); dr = s.drums(KIT_STANDARD, 104, 20); fl = s.part('flute', 73, 70, 90, 60)
    N = int(np.ceil(s.beat_at(dur) / 4)) + 1; prog = [0, 3, 4, 0, 0, 3, 4, 0]; bar = lambda k: int(round(b(c[k]) / 4)); why, r4, f0, f1, win, end = (bar(k) for k in ('why', 'r4', 'f0', 'f1', 'win', 'end'))
    A = [(0, .5, 4), (.75, .5, 4), (1.5, .5, 5), (2.25, .75, 4), (3.25, .5, 2), (4, .5, 3), (4.75, .5, 5), (5.5, .5, 7), (6.25, 1.2, 5), (8, .5, 6), (8.75, .5, 6), (9.5, .5, 7), (10.25, .75, 6), (11.25, .5, 4), (12, .5, 7), (12.5, .5, 5), (13, .5, 4), (13.5, .5, 2), (14, 1.5, 0)]
    B = [(0, .75, 7), (1, .5, 7), (1.75, .5, 9), (2.5, 1, 7), (4, .75, 7), (5, .5, 5), (5.75, .5, 7), (6.5, 1, 5), (8, .75, 8), (9, .5, 6), (9.75, .5, 8), (10.5, 1, 6), (12, .5, 7), (12.75, .5, 5), (13.5, .5, 4), (14, 1.5, 2)]
    def band(a, z, mel, full=1):
        for k in range(a, z):
            d = prog[(k - a) % 8]; q = k * 4
            for x, l, o in ((0, .9, 0), (1.5, .45, 4), (2, .9, 2), (3.5, .4, 4)): bs.n(q + x, l, s.deg(d + o, -1), 98)
            for x in (.5, 1.5, 2.5, 3.5): gt.chord(q + x, .22, s.voice(d, 62), 74, .01); mar.chord(q + x, .2, s.voice(d, 74, n=3), 66)
            if full: mar.n(q + .0, .2, s.deg(d, 1), 60); mar.n(q + 2.75, .2, s.deg(d + 2, 1), 60)
        dr.pattern(range(a, z), 16, {CONGA_H: 'x..x..x.x..x..xo', CONGA_L: '..x...xx..x...x.', SHAKER: 'xoxoxoxoxoxoxoxo'}, 74, humanize=4)
        if full: dr.pattern(range(a, z), 16, {KICK: 'x.......x.x.....', RIM: '...x..x...x..x..', HHO: '..o...o...o...o.'}, 88)
        for k in range(a, z, 4):
            m = mel[((k - a) // 4) % len(mel)]
            for x, l, g in m:
                if k * 4 + x < z * 4 - .2: lead.n(k * 4 + x, l, s.deg(g, 1), 104); ld2.n(k * 4 + x + .02, l, s.deg(g - 2, 1), 74)
    band(0, D - 2, [A]); band(D - 2, D, [B]); dr.n((D) * 4 - 2, .2, SNARE, 80); [dr.n(D * 4 - 1 + i * .25, .1, SNARE, 70 + 12 * i) for i in range(4)]
    # crash: everything stops, a sad little trombone fall, then plucky explaining music
    s.cue(D * 4, 'impact', amp=.35); q = D * 4
    for i, p in enumerate((3, 2, 1)): br.n(q + 1 + i * .5, .45, s.deg(p, 0) - 1, 84)
    br.n(q + 2.5, 1.2, s.deg(0, 0) - 1, 90)
    for k in range(why, r4):
        d = [5, 3, 1, 4][(k - why) % 4]; q = k * 4
        for x in (0, 2): bs.n(q + x, .4, s.deg(d, -1), 84)
        for i, x in enumerate((0, .75, 1.5, 2.25, 3)): mar.n(q + x, .3, s.deg(d + [0, 2, 4, 2, 7][i], 1), 78)
    dr.pattern(range(why, r4), 16, {SHAKER: 'x.o.x.o.x.o.x.o.', RIM: '....x.......x...'}, 62)
    band(r4, f0, [B, A])
    # last round: tremolo and heartbeat
    for k in range(f0, win):
        q = k * 4; d = [5, 5, 3, 4][(k - f0) % 4] if k < win - 1 else 4; u = (k - f0) / max(1, win - f0)
        for i in range(16): mar.n(q + i * .25, .2, s.voice(d, 66 + 6 * u, n=3)[i % 3], 48 + 40 * u)
        for x in (0, .5): dr.n(q + x, .2, TOML, 88); 
        for x in (2, 2.5): dr.n(q + x, .2, TOML, 80)
        bs.n(q, 3.8, s.deg(d, -1), 78)
    s.cue(win * 4, 'riser', beats=8, amp=.12); s.cue(win * 4, 'impact', amp=.3); dr.n(win * 4, 1, CRASH, 112); band(win, N, [B]); 
    for k in range(win, N, 2): br.chord(k * 4, .4, s.voice(0, 67), 98); br.chord(k * 4 + .75, .4, s.voice(0, 67), 92); br.chord(k * 4 + 1.5, 1.2, s.voice(3, 69), 98)
    s.offset += c['win'] - s.t(win * 4) if abs(c['win'] - s.t(win * 4)) < .02 else 0
    return s.render(dur, fade_out=1.0)
