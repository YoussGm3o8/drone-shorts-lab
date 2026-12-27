"""The alphabet song (Ah vous dirai-je maman, 1761) as a funk band with brass. The tune stops dead where the I falls, a bassoon explains why, the word comes in without its I note, and the whole song is only played through once every letter flies."""
from music import *
TW = [(0,1),(0,1),(4,1),(4,1),(5,1),(5,1),(4,2), (3,1),(3,1),(2,1),(2,1),(1,1),(1,1),(0,2)]
def song(dur, c):
    s = Song.fit(c['full'], 12, 112, key='F', minor=False); b = s.beat_at; q, fa, w, wo, fx, wv, dn, en = (b(c[k]) for k in ('quiz', 'fall', 'why', 'word', 'fix', 'full', 'full', 'end')); E = b(dur); W = s.drop_bar*4
    br = s.part('brass', 61, 108, 50, 34); sx = s.part('altosax', 65, 90, 80, 34); cl = s.part('clav', 7, 78, 92, 16); bs = s.part('bass', 36, 112, 64, 8); xy = s.part('xylophone', 13, 100, 40, 40); bn = s.part('bassoon', 70, 110, 70, 30); tp = s.part('trumpet', 56, 98, 74, 34); tb = s.part('trombone', 57, 104, 44, 30); org = s.part('organ', 16, 62, 30, 30); dr = s.drums(KIT_ROOM, 118, 18)
    P = [0, 3, 0, 4]
    on = lambda x: x < fa - .1 or wo - .05 <= x < wo + (fx-wo)*.45 or W - .05 <= x < E - .4
    for i in range(int(E*4)):
        x = i*.25; k = i % 16; r = P[(i//16) % 4]; g = 1 if x >= W else .86
        if on(x):
            if k in (0, 3, 7, 10): dr.n(x, .2, KICK, 116*g)
            if k in (4, 12): dr.n(x, .2, SNARE, 114*g); dr.n(x, .2, CLAP, 90*g)
            if k in (9, 15): dr.n(x, .1, SNARE, 48)
            dr.n(x, .1, HHO if k == 14 else HHC, (92 if k % 4 == 2 else 62)*g)
            if x >= W and k % 2 == 0: dr.n(x, .1, TAMB, 74)
            L = {0: (r, 112), 3: (r, 84), 6: (r+7, 96), 7: (r+4, 80), 10: (r, 100), 12: (r+4, 86), 14: (r+6 if r != 0 else 5, 88)}
            if k in L: bs.n(x, .22, s.deg(L[k][0], -2), L[k][1])
            if k in (2, 5, 8, 11, 13): cl.chord(x, .12, [s.deg(r+d, 0) for d in (0, 2, 4)], 88 if k in (2, 8) else 70)
    def tune(x0, x1, v, f, o=0, skip=()):
        x = x0; n = 0
        while True:
            for d, l in TW:
                if x >= x1 - .2: return
                if n not in skip: f(x, l*.8, d, v, o)
                x += l; n += 1
    band = lambda x, l, d, v, o: (tp.n(x, l, s.deg(d, 1), v), sx.n(x, l, s.deg(d, 0), v), br.chord(x, l*.7, [s.deg(d-2, 0), s.deg(d, 0)], v-14), xy.n(x, .3, s.deg(d, 2), v-6))
    lite = lambda x, l, d, v, o: (xy.n(x, .3, s.deg(d, 1), v), sx.n(x, l*.7, s.deg(d, 0), v-12))
    tune(0, q-.1, 108, band); tune(round(q), fa-.1, 98, lite); tune(W, E-1.2, 112, band)
    # the fall: a slide down on trombone, then nothing but a clock on the rim
    for k in range(9): tb.n(fa + 1.7 + k*.24, .3, s.root + 12 - k, 108 - 3*k)
    dr.n(fa + .9, .2, SPLASH, 78)
    for k in range(int((wo - fa)*1)): dr.n(np.ceil(fa) + k, .1, RIM, 64) if np.ceil(fa) + k < wo - .5 else None
    x = np.ceil(w)
    for k, d in enumerate([0, 4, 3, 2, 1, 0, -3, 0]*2):
        if x + k*.75 < wo - .6: bn.n(x + k*.75, .4, s.deg(d, -1), 96); org.chord(x + k*.75, .3, [s.deg(d+2, 0)], 50)
    x = np.ceil(wo); 
    for k, d in enumerate([0, 0, 4, None, 5, 5]):   # F L Y (nothing) N G
        if d is not None: band(x + k*.5, .35, d, 104, 0)
        else: dr.n(x + k*.5, .2, 58, 100)
    for k in range(8): tb.n(wo + (fx-wo)*.55 + k*.2, .22, s.root + 7 - k, 92) if k < 6 else None
    # the bars go on, then a run up into the last chorus
    for k, d in enumerate([0, 2, 4, 7]): xy.n(fx + .2 + k*.5, .3, s.deg(d, 1), 96); dr.n(fx + .2 + k*.5, .1, HHC, 70)
    n = int((W - fx - 2.4)*4)
    for k in range(n): x = W - (n-k)*.25; sx.n(x, .22, s.deg(k % 14 - 2, 0), 78 + 30*k/n); tp.n(x, .2, s.deg(k % 14, 0), 70 + 34*k/n); dr.n(x, .1, SNARE, 50 + 66*k/n)
    dr.n(0, 2, CRASH, 100); dr.n(W, 2, CRASH, 118); dr.n(dn, 2, CRASH, 100); dr.n(en, 2, CRASH, 104); f = E - 1.1
    for z in (f, f+.5): br.chord(z, .3, [s.deg(d, 0) for d in (0, 2, 4, 7)], 120); tp.n(z, .3, s.deg(7, 1), 118); dr.n(z, .3, KICK, 120); dr.n(z, 1, CRASH, 112); bs.n(z, .4, s.deg(0, -2), 118)
    a = np.asarray(s.render(dur, fade_out=.3)); t = np.arange(len(a))/48000
    return a*np.interp(t, [0, c['fall']-.05, c['fall'], c['word']-.05, c['word'], c['fix']-.05, c['fix'], c['full']-.1, c['full'], dur], [.95, .9, 1.25, 1.35, .95, 1., 1.2, 1.1, 1.0, 1.0])[:, None]
