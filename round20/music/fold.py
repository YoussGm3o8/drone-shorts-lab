"""Greensleeves (England, about 1580) as a castle dance: recorder, shawm and lute over a hurdy-gurdy drone with tabor and tambourine. One bar of silence for the fall, tiptoe plucking while it gets thin, and the whole band for the slit."""
from music import *
def song(dur, c):
    s = Song.fit(c['g1'], 2, 132, key='A', minor=True); b = s.beat_at; g1, why, fail, dash, end = (b(c[k]) for k in ('g1', 'why', 'fail', 'dash', 'end')); E = b(dur); slit = b(c['dash'] + 1.3)
    rc = s.part('recorder', 74, 112, 50, 38); pc = s.part('piccolo', 72, 78, 40, 38); sh = s.part('shawm', 68, 100, 82, 30); lt = s.part('lute', 24, 108, 30, 26); hp = s.part('harpsi', 6, 84, 96, 24); hg = s.part('gurdy', 109, 58, 64, 26); fd = s.part('fiddle', 110, 88, 92, 30); bs = s.part('bass', 32, 112, 64, 12); hn = s.part('horn', 60, 98, 44, 40); dr = s.drums(KIT_STANDARD, 118, 24)
    # 6/8 written as two dotted beats: one eighth = 1/3 beat. A bar = 2 beats
    e = 1/3; A = [(2,60),(1,62),(1.5,64),(.5,65),(1,64),(2,62),(1,59),(1.5,55),(.5,57),(1,59),(2,60),(1,57),(1.5,57),(.5,56),(1,57)]; A1 = A + [(2,59),(1,56),(2,52),(1,57)]; A2 = A[:8] + [(.5,57),(1,59),(1.5,60),(.5,59),(1,57),(1.5,56),(.5,54),(1,56),(3,57),(3,57)]
    B0 = [(3,67),(1.5,67),(.5,66),(1,64),(2,62),(1,59),(1.5,55),(.5,57),(1,59)]; B1 = B0 + [(2,60),(1,57),(1.5,57),(.5,56),(1,57),(2,59),(1,56),(3,52)]; B2 = B0 + [(1.5,60),(.5,59),(1,57),(1.5,56),(.5,54),(1,56),(3,57),(3,57)]
    HA = ['Am','Am','G','G','Am','Am','E','E']; HA2 = ['Am','Am','G','G','Am','E','Am','Am']; HB = ['C','C','G','G','Am','Am','E','E']; HB2 = ['C','C','G','G','Am','E','Am','Am']
    CH = {'Am': (45, [57, 60, 64]), 'G': (43, [55, 59, 62]), 'E': (40, [56, 59, 64]), 'C': (48, [55, 60, 64])}
    def tune(x, L, v, parts, stop):
        for d, p in L:
            if x < stop - .12: [f.n(x, min(d*e*.94, stop - x), p + o, int(v*k)) for f, o, k in parts]
            x += d*e
        return x
    def comp(x, h, full):
        r, ch = CH[h]; bs.n(x, .55, r - 12 + (12 if r < 42 else 0), 104); bs.n(x + 2*e, .28, r, 82); lt.chord(x, .3, ch, 92); [lt.n(x + k*e, .3, ch[k] + 12, 82) for k in (1, 2)]
        dr.n(x, .2, KICK, 112); dr.n(x, .2, TOML, 96); dr.n(x + 2*e, .15, TOMM, 74); dr.n(x + e, .1, TAMB, 58); dr.n(x + 2*e, .1, TAMB, 84); dr.n(x, .1, TAMB, 70)
        if full: hp.chord(x, .28, [q + 12 for q in ch], 82); hp.chord(x + 2*e, .2, [q + 12 for q in ch], 64); dr.n(x + e*2.5, .1, SNARE, 44); dr.n(x + 2*e, .1, SNARE, 74); hn.chord(x, .8, [r + 12, ch[1], ch[2]], 66)
    # hook: horn call and drum on the wall, the pickup leads in
    for x, p in ((0, 57), (e*2, 57), (1, 64), (1 + e*2, 64), (2, 69)): hn.n(x, .3 if x < 2 else 1.4, p, 112); hn.n(x, .3 if x < 2 else 1.4, p - 12, 100); sh.n(x, .3 if x < 2 else 1.4, p + 12, 78)
    dr.n(0, 2, CRASH, 90); [dr.n(x, .2, k, v) for x, k, v in ((0, KICK, 116), (0, TOML, 110), (1, TOML, 104), (2, KICK, 116), (2, TOML, 112))]; [dr.n(2 + k*e/2 + e, .1, SNARE, 40 + 6*k) for k in range(9)]; hg.n(0, why, 45, 74); hg.n(0, why, 52, 60)
    tune(g1 - e, [(1, 57)], 104, [(rc, 24, 1), (sh, 12, .8)], why); y = tune(g1, A1, 108, [(rc, 24, 1), (sh, 12, .82), (lt, 12, .7)], why); tune(y, A2, 112, [(rc, 24, 1), (pc, 24, .7), (sh, 12, .9), (fd, 12, .9)], why); dr.n(g1, 2, CRASH, 100)
    n = int(np.floor(why - g1 + .02)); [comp(g1 + i, (HA + HA2)[i % 16], i >= 8) for i in range(n)]
    # getting thin: tiptoe, one note at a time, chromatic
    k = 0; x = why
    while x < fail + b(c['fail'] + .7) - b(c['fail']) - .1:
        p = [69, 72, 76, 72, 68, 71, 76, 71, 67, 70, 76, 70, 66, 69, 75, 69][k % 16]; lt.n(x, .28, p, 100); hp.n(x, .2, p + 12, 74); (bs.n(x, .3, 45 - (k//4) % 4, 90), dr.n(x, .1, RIM, 80)) if k % 4 == 0 else None; dr.n(x, .1, SHAKER, 46) if k % 2 else None; x += .5; k += 1
    # fall: slide down on the shawm, then nothing
    f0 = b(c['fail'] + .75); f1 = b(c['fail'] + 3.3); m = int((f1 - f0)*3); [(sh.n(f0 + i*e, .3, 84 - i, 100 - i), fd.n(f0 + i*e, .3, 77 - i, 92), dr.n(f0 + i*e, .1, SNARE, 50 + i)) for i in range(m)]
    # the plan: pickup and a held drone, roll into the slit
    hg.n(dash, E - dash, 45, 82); hg.n(dash, E - dash, 57, 60); [(lt.n(dash + i*e, .3, p, 100), rc.n(dash + i*e, .3, p + 12, 92)) for i, p in enumerate([69, 71, 72, 74, 76, 77, 76, 74, 76][:max(1, int((slit - dash)*3))])]; [dr.n(dash + i*e/2, .1, SNARE, 44 + 4*i) for i in range(int((slit - dash)*6))]
    st = slit; dr.n(st, 2, CRASH, 114); y = tune(st, B1, 114, [(rc, 24, 1), (pc, 24, .8), (sh, 12, 1), (fd, 12, 1), (hn, 0, .9)], end + 9); last = E - 1.3
    for i in range(int(last - st + .02)): comp(st + i, (HB + HB2)[i % 16], True); dr.n(st + i + .5, .1, SNARE, 70)
    tune(y, B2, 116, [(rc, 24, 1), (pc, 24, .8), (sh, 12, 1), (fd, 12, 1), (hn, 0, .9)], last); f = np.floor(last - st) + st; [(q.chord(f, 1.2, [57, 64, 69, 73], 114), 0) for q in (hn, sh, hp)]; bs.n(f, 1.2, 33, 118); dr.n(f, .3, KICK, 120); dr.n(f, 2, CRASH, 116); dr.n(f, .3, TOML, 116)
    a = s.render(dur, fade_out=.35); t = np.arange(len(a))/SR; return a*(10**(np.interp(t, [c['why'] + .2, c['why'] + .2 + .5, c['fail'] + .7, c['fail'] + .7 + .3], [0, 7, 7, 0])/20))[:, None]   # the quiet part a bit louder
