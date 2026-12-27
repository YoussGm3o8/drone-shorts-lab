"""A barnyard breakdown: banjo and jug under a worried hen, everything stops at each broken egg, tiptoe pizzicato while the egg and the drone fall side by side, and the whole string band lets go for the dive."""
from music import *
def song(dur, c):
    s = Song.fit(c['dive'], 11, 142, key='D', minor=False); b = s.beat_at; D = s.drop_bar * 4; hov, late, go, cat, end = [b(c[k]) for k in ('hover', 'late', 'go', 'catch', 'end')]; x1, x2, x5 = b(c['hover'] + 1.52), b(c['late'] + 3.06), b(c['catch'] + 2.0)
    bj = s.part('banjo', 105, 104, 78, 26); fd = s.part('fiddle', 110, 96, 46, 40); fd2 = s.part('fiddle2', 40, 88, 88, 44); jug = s.part('jug', 58, 100, 60, 20); up = s.part('upright', 32, 108, 64, 16); gt = s.part('gtr', 25, 88, 100, 24); pz = s.part('pizz', 45, 100, 60, 44); hp = s.part('harp', 46, 84, 90, 60); st = s.part('strings', 48, 90, 64, 66); wh = s.part('whistle', 78, 80, 70, 56); dr = s.drums(KIT_ROOM, 98, 22)
    P = [0, 0, 3, 0, 0, 4, 3, 0]; R = [0, 2, 4, 7, 4, 2, 9, 4]
    def band(q0, q1, lv, full):
        q = q0
        while q < q1 - .1:
            r = P[int(q // 4) % 8]; o = -1
            for x in range(8):
                if q + x * .5 < q1 - .1: bj.n(q + x * .5, .4, s.deg(r + R[x], 0), (100 if x % 4 == 0 else 80) * lv)
            for x in range(4):
                if q + x < q1 - .1:
                    (up if full else jug).n(q + x, .7, s.deg(r + (0 if x % 2 == 0 else 4), -2 if x % 2 == 0 else -3), 104 * lv)
                    if full or x % 2: gt.chord(q + x + .5, .25, [s.deg(r + d, 0) for d in (0, 2, 4)], 78 * lv)
                    if full: dr.n(q + x, .2, KICK if x % 2 == 0 else SNARE, 98); dr.n(q + x + .5, .1, SNARE, 58); dr.n(q + x + .25, .1, HHC, 40)
            q += 4
    F = [[(0, .5, 7), (.5, .5, 9), (1, .5, 11), (1.5, .5, 9), (2, 1, 7), (3, .5, 8), (3.5, .5, 9)], [(0, .5, 11), (.5, .5, 12), (1, .5, 11), (1.5, .5, 9), (2, 1, 7), (3, 1, 4)], [(0, .5, 10), (.5, .5, 12), (1, .5, 14), (1.5, .5, 12), (2, 1, 10), (3, 1, 12)], [(0, .5, 11), (.5, .5, 9), (1, .5, 8), (1.5, .5, 6), (2, 2, 7)]]
    band(0, x1 - .3, .80, False); q = 0
    while q < hov:
        for x, l, n in F[int(q // 4) % 4]:
            if q + x < hov: wh.n(q + x, l * .8, s.deg(n, 0), 74)
        q += 4
    jug.n(x1, 1.2, s.deg(0, -2) - 1, 104); fd.n(x1 + 1.0, .6, s.deg(4, 0) + 1, 72); fd.n(x1 + 1.7, 1.2, s.deg(3, 0), 72)
    band(np.ceil(late), x2 - .3, .86, False); jug.n(x2, 1.2, s.deg(0, -2) - 1, 104); fd.n(x2 + .8, .5, s.deg(4, 0) + 1, 70); fd.n(x2 + 1.4, .9, s.deg(3, 0), 70)
    x = np.ceil(go); n = 0                                 # tiptoe
    while x < x5 - .2: pz.n(x, .3, s.deg([0, 2, 4, 5, 7, 5, 4, 2][n % 8], 0), 82); pz.n(x + .5, .2, s.deg([0, 2, 4, 5, 7, 5, 4, 2][n % 8] - 7, 0), 58); n += 1; x += 1
    st.chord(go, x5 - go, [s.deg(d, -1) for d in (0, 4)], 50); st.chord(x5, D - x5, [s.deg(4 + d, -1) for d in (0, 2, 4, 6)], 60); 
    for i in range(6): hp.n(x5 + i * .12, 1.5, s.deg([0, 2, 4, 7, 9, 11][i], 1), 84 - i * 4)
    k = int((D - x5 - 1) / .25)
    for i in range(max(0, k)): dr.n(D - (k - i) * .25, .1, SNARE, 26 + int(60 * i / max(1, k)))
    band(D, b(dur), 1.0, True); q = D
    while q < b(dur):
        for x, l, n in F[int((q - D) // 4) % 4]: fd.n(q + x, l * .92, s.deg(n, 1) if n < 12 else s.deg(n, 0), 108); fd2.n(q + x, l * .9, s.deg(n - 2, 0), 86); wh.n(q + x, l * .8, s.deg(n, 1) if n < 9 else s.deg(n, 0), 70)
        q += 4
    dr.n(D, 3, CRASH, 100); dr.n(np.round(end), 2, CRASH, 80); a = np.asarray(s.render(dur, fade_out=1.0))
    return a * np.interp(np.arange(len(a)) / 48000, [0, c['hover'], c['go'], c['catch'] + 2, c['dive'], c['end'], dur], [.95, .95, 1.1, 1.1, .92, .92, .86])[:, None]
