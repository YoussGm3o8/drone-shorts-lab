"""Waiting room bossa for a plane that will not come down: nylon guitar, flute and shaker; the band picks up when the clock starts running."""
from music import *
def song(dur, c):
    s = Song.fit(c['hour'], 9, 132, key='D', minor=False); b = s.beat_at; D = s.drop_bar; N = int(np.ceil(b(dur) / 4)) + 1; A = int(round(b(c['ask']) / 4)); E = int(round(b(c['end']) / 4))
    gt = s.part('nylon', 24, 104, 46, 34); bs = s.part('bass', 32, 112, 64, 10); fl = s.part('flute', 73, 100, 80, 50); vb = s.part('vibes', 11, 78, 40, 50, 20); st = s.part('strings', 48, 62, 64, 60); tr = s.part('trombone', 57, 80, 92, 40); dr = s.drums(KIT_ROOM, 104, 24)
    P = [0, 5, 1, 4]; mel = [[(0, 1.4, 4), (1.5, .5, 6), (2, .9, 8), (3, .5, 7), (3.5, .5, 6)], [(0, 1.4, 7), (1.5, .5, 5), (2, 1.8, 4)], [(0, 1.4, 5), (1.5, .5, 7), (2, .9, 9), (3, .5, 8), (3.5, .5, 7)], [(0, .9, 8), (1, .5, 6), (1.5, 1.4, 4), (3, .5, 5), (3.5, .5, 6)]]
    for k in range(N):
        q = k * 4; r = P[k % 4]; v = s.voice(r, 62, True); on = k >= D
        for x, l in ((0, .4), (.5, .3), (1.5, .6), (2.5, .4), (3, .7)) if k % 2 == 0 else ((0, .4), (1, .4), (1.5, .3), (2.5, .8), (3.5, .4)): gt.chord(q + x, l, v, 82 if on else 74)
        bs.n(q, 1.3, s.deg(r, -2), 104); bs.n(q + 1.5, .5, s.deg(r + 4, -2), 88); bs.n(q + 2, 1.3, s.deg(r + 4, -2), 98); bs.n(q + 3.5, .5, s.deg(r, -2), 84)
        dr.pattern([k], None, {69: 'xxXxxxXxxxXxxxXx'}, vel=66, humanize=5, seed=k)      # shaker
        if k >= A or k < 0: dr.pattern([k], None, {KICK: 'X..xX..xX..xX..x', RIM: 'x..x..x...x..x..' if k % 2 == 0 else '..x..x..x..x....'}, vel=78, humanize=4, seed=k)
        if on: dr.pattern([k], None, {RIDE: 'x.x.x.x.x.x.x.x.', HHP: '....x.......x...'}, vel=62, humanize=5, seed=k); st.chord(q, 3.9, s.voice(r, 70, True), 60)
        m = mel[k % 4]
        if k < A or on:
            for x, l, n in m: fl.n(q + x, l, s.deg(n, 1), 92)
            if k >= D + 4:
                for x, l, n in m: tr.n(q + x, l, s.deg(n - 2, 0), 72)
        else:
            for x, n in ((.5, 4), (1, 6), (2, 8), (2.75, 7), (3.25, 4)): vb.n(q + x, .9, s.deg(r + n - 4, 1), 74)
    for i in range(4): dr.n(D * 4 - 1 + i * .25, .1, (TOMH, TOMM, TOMM, TOML)[i], 78 + 7 * i)
    dr.n(D * 4, 1.5, CRASH, 88); dr.n(E * 4, 1.5, CRASH, 80); a = np.asarray(s.render(dur, fade_out=1.0)); return a * np.interp(np.arange(len(a)) / 48000, [0, 2.7, 2.9, c['build'], c['take'] - .2, c['take'], c['hour'], c['hour'] + 1, c['land'] - .3, c['land'], dur], [.95, .9, .5, .62, .8, 1.1, 1.0, .7, .95, 1.15, 1.05])[:, None]      # the arc: quiet where it explains, full where it flies
