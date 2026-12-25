"""An alpine oompah band: tuba and accordion march at the wall, the tune climbs with the red plane and falls off a cliff at each crash, then the round-and-round part goes up one key per lap until the green plane sails over on horns."""
from music import *
def song(dur, c):
    s = Song.fit(c['over'], 14, 132, key='F', minor=False); b = s.beat_at; D = s.drop_bar; N = int(np.ceil(b(dur) / 4)) + 1; h1, h2 = b(c['rhit'] + 1.9), b(c['bhit'] + 1.2); ci, ov = b(c['circ']), b(c['over'])
    tu = s.part('tuba', 58, 114, 60, 12); ac = s.part('accordion', 21, 88, 44, 26); ac2 = s.part('accordion2', 21, 80, 84, 26); cl = s.part('clarinet', 71, 94, 74, 32); hn = s.part('horns', 60, 98, 52, 44); st = s.part('strings', 48, 74, 64, 48); tb = s.part('trombone', 57, 100, 60, 28); gl = s.part('bells', 9, 78, 80, 44); dr = s.drums(KIT_STANDARD, 104, 18)
    P = [0, 0, 4, 0, 3, 0, 4, 0]; T = [[(0, .5, 4), (.5, .5, 5), (1, .5, 4), (1.5, .5, 2), (2, 1, 0), (3, 1, 2)], [(0, .5, 4), (.5, .5, 7), (1, 1, 9), (2, .5, 7), (2.5, .5, 5), (3, 1, 4)], [(0, .5, 1), (.5, .5, 3), (1, .5, 4), (1.5, .5, 6), (2, 1, 8), (3, .5, 6), (3.5, .5, 4)], [(0, .5, 7), (.5, .5, 4), (1, .5, 2), (1.5, .5, 4), (2, 1.6, 0)]]
    quiet = lambda x: (h1 - .02 < x < b(c['blue'])) or (h2 - .02 < x < b(c['plot']))
    for k in range(N):
        q = k * 4; r = P[k % 8]; circ = ci - .1 <= q < ov - .1; big = q >= ov - .1; plot = b(c['plot']) - .1 <= q < ci - .1
        up = min(5, int((q - ci) / 4)) if circ else 0
        for i, x in enumerate((0, 1, 2, 3)):
            X = q + x
            if quiet(X): continue
            if x in (0, 2): tu.n(X, .7, s.deg(r + (0 if x == 0 else 4 - 7 if r + 4 > 6 else 4), -2) + up, 116); dr.n(X, .2, KICK, 92)
            else:
                [ac.chord(X + d, .3, [s.deg(r + e, 0) + up for e in (0, 2, 4)], v) for d, v in ((0, 90), (.5, 66))]; dr.n(X, .1, SNARE, 70); dr.n(X + .5, .1, HHC, 50)
        for x, l, d in T[k % 4]:
            X = q + x
            if quiet(X): continue
            if big: hn.n(X, l * .95, s.deg(d, 0), 100); tb.n(X, l * .9, s.deg(d - 7, 0), 88); cl.n(X, l * .9, s.deg(d, 1), 84)
            elif circ:
                for j in range(4):
                    if abs(x - int(x)) < .01 and x == int(x): cl.n(X + j * .25, .24, s.deg([0, 2, 4, 7][j] + (int(x) % 2) * 2, 0) + up, 80 + 3 * up)
            elif not plot: cl.n(X, l * .9, s.deg(d, 0), 92); ac2.n(X, l * .9, s.deg(d + 2, 0), 70)
        if big and not quiet(q): st.chord(q, 3.9, [s.deg(r + e, 0) for e in (0, 2, 4, 7)], 80); gl.n(q, 1, s.deg(r, 2), 74)
        if circ: st.chord(q, 3.9, [s.deg(e, 0) + up for e in (0, 2, 4)], 60 + up * 6)
    for h in (h1, h2): [tb.n(h + .25 + i * .5, .48, s.deg(3, -1) - i, 96) for i in range(4)]; dr.n(h, 1, CRASH, 90)
    dr.n(ov, 2, CRASH, 104); a = np.asarray(s.render(dur, fade_out=.9)); t = np.arange(len(a)) / 48000
    return a * np.interp(t, [0, c['meet'] - .1, c['meet'], c['red'], c['rhit'] + 1.8, c['blue'], c['plot'] - .1, c['plot'], c['circ'], c['over'] - .1, c['over'], dur], [1.05, 1.05, .74, .8, 1.05, .8, .9, .62, .72, 1.0, 1.18, 1.18])[:, None]
