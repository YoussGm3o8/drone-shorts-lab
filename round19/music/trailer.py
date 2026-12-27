"""Farmyard bluegrass that grows with the train: every trailer brings one more player. Bassoon and a lonely banjo for the first try, a fold and a squashed accordion, then banjo, bass, fiddle, squeezebox and at five the whole barn dance with a key change. The sixth trailer trips all of them over."""
from music import *
def song(dur, c):
    s = Song.fit(c['five'], 9, 124, key='G', minor=False); b = s.beat_at; D = s.drop_bar * 4; q = {k: b(v) for k, v in c.items()}; E = b(dur); R2 = lambda x: np.round(x * 2) / 2
    bj = s.part('banjo', 105, 114, 84, 24); bs = s.part('bass', 32, 120, 62, 14); fd = s.part('fiddle', 110, 104, 46, 48); ac = s.part('squeezebox', 21, 88, 74, 40); gt = s.part('guitar', 25, 92, 96, 26); bn = s.part('bassoon', 70, 116, 58, 40); wh = s.part('whistle', 78, 78, 40, 54); hm = s.part('harmonica', 22, 92, 88, 44); tb = s.part('tuba', 58, 112, 64, 36); dr = s.drums(KIT_ROOM, 112, 20)
    PR = [0, 3, 0, 4, 0, 3, 4, 0]
    def banjo(B, r, v, n=4, up=0):
        t = [p + up for p in s.triad(r, 0)]; pt = [t[0], t[2], t[0] + 12, t[1] + 12, t[2], t[0] + 12, t[1], t[2]]
        for i in range(int(n * 4)): bj.n(B + i * .25, .22, pt[i % 8], v - (0 if i % 4 == 0 else 14 if i % 2 else 8))
    def boom(B, r, v, n=4, up=0):
        a = s.deg(r, -2) + up; t = [p + up for p in s.triad(r, 0)]
        for x in range(int(n)): bs.n(B + x, .8, a if x % 2 == 0 else a - 5, v); gt.chord(B + x + .5, .2, [p + 12 for p in t], v - 18)
    def brush(B, v, n=4, full=0):
        for x in range(int(n)):
            dr.n(B + x, .1, KICK, v); dr.n(B + x + .5, .1, SNARE if full else TAMB, v - 14); [dr.n(B + x + y, .1, SHAKER, v - 40 + (12 if y == .5 else 0)) for y in (0, .25, .5, .75)]
            if full: dr.n(B + x + .5, .1, CLAP, v - 18)
    TH = [[(0, .5, 4), (.5, .5, 5), (1, .5, 7), (1.5, .5, 7), (2, .5, 8), (2.5, .5, 7), (3, .5, 5), (3.5, .5, 4)], [(0, .75, 5), (.75, .25, 5), (1, .5, 7), (1.5, .5, 5), (2, .5, 4), (2.5, .5, 2), (3, 1, 0)], [(0, .5, 4), (.5, .5, 5), (1, .5, 7), (1.5, .5, 7), (2, .5, 9), (2.5, .5, 8), (3, .5, 7), (3.5, .5, 8)], [(0, .5, 9), (.5, .5, 8), (1, .5, 7), (1.5, .5, 5), (2, 1.5, 7), (3.5, .5, 7)]]
    def tune(p, B, k, v, oc=0, up=0, z=1e9, db=0):
        for x, l, d in TH[k % 4]:
            if B + x < z - .05:
                m = s.deg(d, oc) + up; p.n(B + x, l * .95, m, v)
                if db: p.n(B + x, l * .95, s.deg(d - 2, oc) + up, v - 14)
    # hook: the farmer sets off full of himself, then the fold
    cr = b(c['hook'] + 2.42); k = 0
    for i, d in enumerate([0, 2, 4, 2, 0, 4, 5, 4, 2, 4, 0, 2]):
        x = i * .5
        if x < cr - .3: bn.n(x, .4, s.deg(d, -1), 106); banjo(x, 0, 84, .5); [tb.n(x, .4, s.deg(0 if i % 4 == 0 else 4, -2), 100)] if i % 2 == 0 else 0; dr.n(x, .1, TAMB if i % 2 else KICK, 84)
    x = R2(cr); ac.chord(x, .9, [s.deg(0, 0), s.deg(0, 0) + 1, s.deg(4, 0), s.deg(4, 0) + 1, s.deg(6, 0)], 118); dr.n(x, .8, CRASH, 96); tb.n(x, .8, s.deg(0, -2) - 1, 116)
    # why: low sneaking steps that get closer together as the angle grows
    a, z = R2(q['why']), R2(b(c['why'] + 3.28)); x = a; i = 0; g = 1.0
    while x < z - .1: u = (x - a) / (z - a); bs.n(x, .3, s.deg(0, -2) + int(9 * u), 104); bj.n(x, .2, s.deg(0, 0) + int(9 * u), 92); fd.n(x, .28, s.deg(4, 0) + int(9 * u), int(60 + 40 * u)); dr.n(x, .1, RIM, 90); x += [1, .5, .25][min(2, int(u * 3))]; i += 1
    ac.chord(z, .5, [s.deg(0, 0), s.deg(0, 0) + 1, s.deg(4, 0) + 1], 112); dr.n(z, .5, KICK, 112)
    # fix: harmonica over a soft pulse, a good idea
    a, m = np.ceil(q['fix']), R2(b(c['fix'] + 2.0)); z = R2(q['one'])
    for i in range(int((m - a) * 2)): bj.n(a + i * .5, .3, s.deg([0, 4, 2, 4][i % 4], 1), 78); dr.n(a + i * .5, .1, SHAKER, 60)
    hm.n(a, 1.4, s.deg(4, 1), 92); hm.n(a + 1.5, .4, s.deg(5, 1), 92); hm.n(a + 2, 1.8, s.deg(7, 1), 98); x = m; k = 0
    while x < z - .1: n = min(4, z - x); banjo(x, [3, 4, 0][k % 3], 90, n); [hm.n(x + y, l * .95, s.deg(d, 1), 90) for y, l, d in ((0, 1, 5), (1, .5, 7), (1.5, .5, 8), (2, 1, 9), (3, 1, 8)) if x + y < z - .1]; [dr.n(x + y, .1, TAMB, 70) for y in np.arange(.5, n, 1)]; x += 4; k += 1
    # one more trailer, one more player
    marks = [R2(q[n]) for n in ('one', 'two', 'three', 'four')] + [D]
    for j in range(4):
        x, z = marks[j], marks[j + 1]; k = 0; up = j
        dr.n(x, .3, KICK, 112); dr.n(x, .3, CLAP, 104)
        while x < z - .1:
            n = min(4, z - x); banjo(x, 0 if k % 2 == 0 else 4, 100, n, up); brush(x, 86 + j * 5, n, j >= 2)
            if j >= 1: boom(x, 0 if k % 2 == 0 else 4, 100, n, up)
            if j >= 2: tune(fd, x, k + j, 106, 0, up, z)
            else: tune(bn if j == 0 else hm, x, k + j, 104, -1 if j == 0 else 1, up, z)
            if j >= 3: tune(ac, x, k + j, 92, 0, up, z, 1)
            x += 4; k += 1
    # five: barn dance, a fourth up
    U = 5; z = R2(q['six']); x = D; k = 0; dr.n(D, 1.5, CRASH, 112)
    while x < z - .1:
        n = min(4, z - x); r = PR[k % 8]; banjo(x, r, 110, n, U); boom(x, r, 112, n, U); brush(x, 104, n, 1); tune(fd, x, k, 118, 0, U, z, 1); tune(ac, x, k, 96, 0, U, z, 1); tune(wh, x, k, 90, 1, U, z); [tb.n(x + y, .5, s.deg(r, -2) + U, 98) for y in np.arange(0, n, 2)]
        x += 4; k += 1
    # six: trying too hard, faster and higher, then the pile
    cr = R2(b(c['six'] + 2.62)); n = int((cr - z) * 4)
    for i in range(n):
        u = i / n; x = z + i * .25; p = s.deg([0, 2, 4, 2][i % 4], 0) + U + int(8 * u); bj.n(x, .2, p + 12, 100); fd.n(x, .24, p + 12, int(84 + 30 * u)); dr.n(x, .1, SNARE, int(56 + 50 * u))
        if i % 2 == 0: bs.n(x, .4, s.deg(0, -2) + U + int(8 * u), 104); dr.n(x, .1, KICK, 96)
        if i % 4 == 2: ac.chord(x, .2, [p, p + 4, p + 7], 92)
    ac.chord(cr, 1.0, [60, 61, 64, 65, 68], 122); dr.n(cr, 1.5, CRASH, 116); tb.n(cr, 1, 36, 120); bj.chord(cr, .5, [62, 63, 69, 70], 116)
    for i in range(5): dr.n(cr + .5 + i * .25, .2, [TOMH, TOMM, TOML, SNARE, KICK][i], 96 - i * 8)
    # the farmer turns round and looks at it
    e = np.ceil(q['end'])
    for x, l, d in ((0, .4, 4), (.5, .4, 2), (1, .4, 4), (1.5, .8, 0), (2.5, .4, 1), (3, .4, 2)): bn.n(e + x, l, s.deg(d, -1), 112)
    for i in range(4): bs.n(e + i, .5, s.deg(0 if i % 2 == 0 else 4, -2), 96); bj.n(e + i + .5, .2, s.deg(2, 0), 80); bj.n(e + i + .5, .2, s.deg(4, 0), 80)
    f = R2(b(c['end'] + 1.9)); f = max(f, e + 4); [p.n(f, .2, s.deg(4, o), 108) for p, o in ((bj, 0), (fd, 0))]; [p.n(f + .5, .4, s.deg(0, o), 114) for p, o in ((bj, 1), (fd, 1), (tb, -2), (bs, -2))]; dr.n(f + .5, .2, CLAP, 104); dr.n(f + .5, .3, KICK, 110)
    for p in s.parts: p.notes = [y for y in p.notes if 0 <= y[0] < E]
    a = np.asarray(s.render(dur, fade_out=.45))
    return a * np.interp(np.arange(len(a)) / 48000, [0, c['why'], c['why'] + .1, c['fix'], c['fix'] + .1, c['one'], c['one'] + .1, c['two'], c['three'], c['four'], c['five'], c['six'], c['end'], c['end'] + .1, dur], [1.2, 1.2, 1.5, 1.5, 1.7, 1.7, 1.5, 1.3, 1.15, 1.05, 1.1, 1.1, 1.1, 1.6, 1.6])[:, None]
