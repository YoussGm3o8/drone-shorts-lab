"""The Entertainer (Scott Joplin, 1902) on a saloon piano. The famous introduction asks the question, the tune starts when the sticks go forward, a banjo and a train beat push it along, and when the bathtub won't stop the band slides after it."""
from music import *
def song(dur, c):
    go = c['go'] + 1.0; s = Song.fit(go, 4, 118, key='C', minor=False); b = s.beat_at; E = b(dur); G = b(go); why, stop, end, meet = (b(c[k]) for k in ('why', 'stop', 'end', 'meet'))
    pn = s.part('saloon', 3, 112, 58, 34); lh = s.part('left', 3, 96, 48, 30); bj = s.part('banjo', 105, 88, 88, 24); tu = s.part('tuba', 58, 104, 60, 20); cl = s.part('clarinet', 71, 92, 38, 36); tb = s.part('trombone', 57, 106, 76, 30); tp = s.part('trumpet', 56, 90, 44, 34); dr = s.drums(KIT_STANDARD, 114, 20)
    def run(x, L, v, f=None):   # sixteenths, None = rest
        for d, p in L:
            if p is not None and x < E - .3: (f or (lambda x, l, p, v: (pn.n(x, l, p, v), pn.n(x, l, p - 12, v - 16))))(x, d*.25*.92, p, v)
            x += d*.25
        return x
    I = [(1, 86), (1, 88), (1, 84), (2, 81), (1, 83), (2, 79)]
    x0 = G - 14 if G >= 14 else 0
    x = run(0, I, 104); x = run(x, [(d, p-12) for d, p in I], 104); x = run(x, [(1, 62), (1, 64), (1, 60), (2, 57), (1, 59), (1, 57), (1, 56)], 106); pn.chord(x, .4, [55, 43], 112); pn.chord(x + 1, .3, [67, 71, 77, 79], 104); x += 2
    # vamp under the introductions, one hit for each guest
    while x < G - .6:
        k = int(round(x*2)); lh.n(x, .3, 36 if k % 2 == 0 else 43, 84) if k % 2 == 0 else lh.chord(x, .25, [60, 64, 67], 74); dr.n(x, .1, HHC, 66); x += .5
    dr.roll(G - 1.0, .9, SNARE, 50, 112) if hasattr(dr, 'roll') else [dr.n(G - 1 + k*.125, .1, SNARE, 46 + 8*k) for k in range(8)]
    A = [(1,76),(2,84),(1,76),(2,84),(1,76),(6,84),(1,84),(1,86),(1,87)], [(1,88),(1,84),(1,86),(2,88),(1,83),(2,86),(6,84),(1,74),(1,75)], [(1,76),(2,84),(1,76),(2,84),(1,76),(7,84),(1,81),(1,79)], [(1,78),(1,81),(1,84),(2,88),(1,86),(1,84),(1,81),(6,86),(1,74),(1,75)]
    B = [(1,88),(1,84),(1,86),(2,88),(1,84),(1,86),(1,84)]*2, [(1,88),(1,84),(1,86),(2,88),(1,83),(2,86),(4,84),(4,None)]
    H = 'C C F C C G C C C C F C D D G G C C F C C G C C C C7 F Fm C G C C'.split(); CH = {'C': (36, [55, 60, 64]), 'C7': (40, [58, 60, 64]), 'F': (41, [57, 60, 65]), 'Fm': (41, [56, 60, 65]), 'G': (43, [55, 59, 65]), 'D': (38, [54, 60, 62])}
    both = lambda x, l, p, v: (pn.n(x, l, p, v), pn.n(x, l, p - 12, v - 14), cl.n(x, l, p - 0, v - 22))
    def comp(x, h, v=1.0, drums=True):
        r, ch = CH[h]; lh.n(x, .4, r, int(92*v)); tu.n(x, .4, r, int(100*v)); lh.chord(x + .5, .3, ch, int(86*v)); [bj.n(x + k*.25, .2, ch[(0, 2, 1, 2)[k]] + 12, int((92 if k % 2 == 0 else 72)*v)) for k in range(4)]
        if drums: dr.n(x, .2, KICK, int(108*v)); dr.n(x + .5, .2, SNARE, int(94*v)); [dr.n(x + k*.25, .1, SNARE, int((52 if k % 2 else 40)*v)) for k in (1, 3)]; dr.n(x + .5, .1, HHO if v > .95 else HHC, int(70*v)); dr.n(x, .1, HHC, int(76*v))
    run(G - .5, [(1, 74), (1, 75)], 104, both); x = G
    for ph in (A[0], A[1], A[2], A[3]): x = run(x, ph, 110, both)
    x = run(x, A[0], 108, both); x = run(x, A[1][:-2] + [(2, None)], 108, both); x = run(x, B[0], 110, both); x = run(x, B[1], 112, both)
    n = int(round((x - G)));
    for i in range(n):
        if G + i < stop - .6: comp(G + i, H[i % 32], .82 if why - .3 <= G + i < stop else 1.0)
    dr.n(0, 2, CRASH, 90); dr.n(G, 2, CRASH, 114); w = b(c['fin'] + (9.41 - 8.35)/.82); dr.n(w, 2, CRASH, 116); tp.chord(w, .5, [72, 76, 79, 84], 112); tp.chord(w + .75, .25, [72, 76, 79, 84], 104); tp.chord(w + 1, .8, [72, 77, 81, 84], 112)
    # it won't stop: the band keeps sliding down after it
    y = max(np.ceil(stop), np.ceil(x)) if x < stop + 2 else np.ceil(stop); L = b(c['end']) - .5; k = 0
    while y + k*.5 < L:
        p = 79 - k; tb.n(y + k*.5, .5, p - 24, 104); pn.chord(y + k*.5, .2, [p, p - 4, p - 9], 88 + (k % 2)*6); dr.n(y + k*.5, .1, SNARE if k % 2 else KICK, 88); tu.n(y + k*.5, .4, p - 36 if k % 2 == 0 else p - 43, 92); k += 1
    e = np.ceil(end - .3); run(e, B[1][:-2] + [(3, 84)], 114, both); [comp(e + i, h) for i, h in enumerate(('C', 'G'))]
    f = e + 2; [(pn.chord(f + d, .3, [60, 64, 67, 72, 76, 84], 118), tu.n(f + d, .3, q, 112), tp.chord(f + d, .3, [72, 76, 79], 108), dr.n(f + d, .3, KICK, 116), dr.n(f + d, 1, CRASH, 104)) for d, q in ((0, 36), (1, 43), (1.5, 36))]
    return s.render(dur, fade_out=.3)
