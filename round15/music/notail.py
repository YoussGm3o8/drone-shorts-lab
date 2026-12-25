"""A fairground organ that spins faster than it should: oom-pah and clarinet while the engine runs, a brass dive and dead stop at the crash, then a floating music box that lands as a small happy band."""
from music import *
def song(dur, c):
    s = Song.fit(c['ted'], 4, 152, key='F', minor=False); b = s.beat_at; D = s.drop_bar; N = int(np.ceil(b(dur) / 4)) + 1
    near = lambda x: round(b(c[x]) / 4); why, quiz, on, crash, off, fall, flare, low, end = [near(k) for k in ('why', 'quiz', 'on', 'crash', 'off', 'fall', 'flare', 'low', 'end')]
    og = s.part('organ', 19, 82, 84, 40); ca = s.part('calliope', 82, 46, 46, 44); cl = s.part('clarinet', 71, 104, 50, 44); pc = s.part('piccolo', 72, 86, 88, 50); tu = s.part('tuba', 58, 112, 62, 30); tb = s.part('trombones', 57, 98, 80, 44); tp = s.part('trumpets', 56, 96, 50, 46); xy = s.part('xylo', 13, 92, 92, 40); mb = s.part('music box', 10, 100, 58, 66); st = s.part('strings', 48, 92, 70, 66); hp = s.part('harp', 46, 92, 40, 60); bs = s.part('bass', 32, 108, 62, 24); pz = s.part('pizz', 45, 96, 84, 50); dr = s.drums(KIT_STANDARD, 104, 34)
    P = [0, 4, 0, 4, 3, 0, 4, 0]
    A = [[(0, .5, 4), (.5, .5, 5), (1, .5, 4), (1.5, .5, 2), (2, 1, 4), (3, 1, 7)], [(0, .5, 6), (.5, .5, 7), (1, .5, 6), (1.5, .5, 4), (2, 2, 8)], [(0, .5, 7), (.5, .5, 8), (1, .5, 7), (1.5, .5, 4), (2, 1, 2), (3, 1, 4)], [(0, .5, 6), (.5, .5, 5), (1, .5, 4), (1.5, .5, 3), (2, 2, 1)]]
    def oom(B, k, v, up=0):
        r = P[k % 8]; t = [p + up for p in s.triad(r, 0)]
        for x in (0, 2): tu.n(B + x, .5, s.deg(r if x == 0 else r + 4, -3 if r + (4 if x else 0) > 3 else -2) + up, v)
        for x in (1, 3): og.chord(B + x, .32, t, v - 24); tb.chord(B + x, .28, [t[0], t[2]], v - 32); dr.n(B + x, .1, SNARE, v - 34)
        for x in (0, 2): dr.n(B + x, .2, KICK, v - 14)
        for x in range(8): dr.n(B + x * .5, .1, HHC, 40 + 14 * (x % 2 == 0))
    def tune(B, k, v, who, up=0):
        for x, l, g in A[k % 4]: [w.n(B + x, l * .9, s.deg(g, o) + up, v - d) for w, o, d in who]
    for k in range(N):
        B = k * 4
        if k < why: pz.n(B, .4, s.deg(0, -1), 84); pz.n(B + 2, .4, s.deg(4, -2), 78); tune(B, k, 74, [(xy, 1, 0)])
        elif k < quiz: oom(B, k, 88); tune(B, k, 84, [(cl, 0, 0), (ca, 1, 26)])
        elif k < D: [pz.n(B + x, .3, s.deg([0, 1, 0, 1][x], -1), 70 + 5 * x) for x in range(4)]; [dr.n(B + i * .25, .1, SNARE, 24 + 3 * i) for i in range(16) if k == D - 1]; st.chord(B, 3.8, [s.deg(4, 0), s.deg(6, 0), s.deg(8, 0), s.deg(10, 0)], 58)
        elif k < on: oom(B, k - D, 100); tune(B, k - D, 100, [(cl, 1, 0), (pc, 2, 16), (ca, 1, 24), (xy, 1, 20)])
        elif k < crash:
            up = (k - on) * 2; oom(B, k - on, 104, up); tune(B, k - on, 104, [(tp, 0, 4), (pc, 2, 14), (cl, 1, 6), (xy, 1, 16)], up); [cl.n(B + i * .25, .2, s.deg(7 + (i % 4), 1) + up, 74) for i in range(16)]
        elif k < off:
            e = b(c['crash'] + 1.68)
            if k == crash: [st.n(B + i * .25, .3, 86 - i, 92) for i in range(int((e - B) * 4))]; [tb.n(B + i * .5, .5, 62 - i, 100) for i in range(int((e - B) * 2))]; [dr.n(B + i * .25, .1, SNARE, 60 + 3 * i) for i in range(int((e - B) * 4))]; tb.chord(e, 1.0, [41, 47, 53], 116); tu.n(e, 1.2, 29, 120); dr.n(e, 2, CRASH, 118); dr.n(e, .5, KICK, 120); [tb.n(e + 2 + i, .9, 58 - i, 78) for i in range(3)]
        elif k < flare:
            r = [0, 5, 3, 4, 0, 5, 3, 4][(k - off) % 8]; t = s.triad(r, 1); [mb.n(B + i * .5, .8, t[[0, 2, 1, 2, 0, 2, 1, 2][i]] + (12 if i in (3, 7) else 0), 78 - 2 * (i % 2)) for i in range(8)]; st.chord(B, 3.9, s.triad(r, 0), 62 + 3 * (k - off)); hp.n(B, 2, s.deg(r, -1), 80); hp.n(B + 2, 1.6, s.deg(r + 4, -1), 70); [cl.n(B + x, l, s.deg(g, 0), 78) for x, l, g in ([(0, 2, 4), (2, 2, 7)], [(0, 3, 9), (3, 1, 8)], [(0, 2, 7), (2, 2, 5)], [(0, 4, 6)])[(k - off) % 4]]
            if k >= fall: [dr.n(B + i * .5, .1, SHAKER, 36 + 12 * (i % 2)) for i in range(8)]; bs.n(B, 1.8, s.deg(r, -2), 88); bs.n(B + 2, 1.6, s.deg(r, -2), 78)
        elif k < low:
            r = [3, 4, 0, 0][(k - flare) % 4]; st.chord(B, 3.9, s.triad(r, 0), 84); tb.chord(B, 3.8, s.triad(r, -1), 80); tune(B, k - flare, 92, [(tp, 0, 6), (mb, 1, 10)]); bs.n(B, 1.8, s.deg(r, -2), 96); bs.n(B + 2, 1.8, s.deg(r, -2), 90); [dr.n(B + x, .2, KICK, 88) for x in (0, 2)]; [dr.n(B + x, .1, CLAP, 70) for x in (1, 3)]
        elif k < end: oom(B, k - low, 100); tune(B, k - low, 100, [(tp, 0, 6), (cl, 1, 8), (xy, 1, 14), (pc, 2, 22)])
    e = end * 4; [(cl.n(e + i * .5, .4, s.deg(g, 0), 92), xy.n(e + i * .5, .3, s.deg(g, 1), 76)) for i, g in enumerate((4, 5, 4, 2))]
    f = round(b(c['end'] + 1.4) * 2) / 2 + 1; tu.n(f, .5, s.deg(4, -3), 100); tu.n(f + 1, .8, s.deg(0, -2), 110); og.chord(f + 1, .7, s.triad(0, 0), 96); tb.chord(f + 1, .6, s.triad(0, -1), 90); dr.n(f + 1, .4, KICK, 100); dr.n(f + 1, .6, SPLASH, 80)
    dr.n(D * 4, 2, CRASH, 100); dr.n(low * 4, 2, CRASH, 92); s.cue(D * 4, 'riser', beats=5, amp=.05); s.cue(D * 4, 'impact', amp=.10); s.cue(off * 4, 'reverse', beats=3, amp=.06)
    a = np.asarray(s.render(dur, fade_out=.6)); T = lambda k: s.t(k * 4); X = c['crash'] + 1.68
    return a * np.interp(np.arange(len(a)) / 48000, [0, T(why) - .1, T(why), T(quiz) - .05, T(quiz), T(D) - .1, T(D), X, X + 1.0, T(off), T(flare), T(low), dur], [.9, .95, .95, .95, .8, .95, 1.05, 1.15, .7, .95, 1.05, 1.05, 1.0])[:, None]
