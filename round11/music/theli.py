"""Two clavinets argue left and right like the two rotors, a round funk bass keeps them together; the brass joins when it first flies past."""
from music import *
def song(dur, c):
    s = Song.fit(c['pass'], 11, 112, key='E', minor=True); b = s.beat_at; D = s.drop_bar; N = int(np.ceil(b(dur) / 4)) + 1; T = int(round(b(c['turn']) / 4)); H = int(round(b(c['tune']) / 4))
    L = s.part('clavL', 7, 100, 22, 22); R = s.part('clavR', 7, 100, 106, 22); bs = s.part('bass', 33, 118, 64, 8); ep = s.part('rhodes', 4, 78, 64, 50, 30); br = s.part('brass', 61, 92, 64, 40); fl = s.part('flute', 73, 84, 74, 55); dr = s.drums(KIT_ROOM, 112, 20)
    DR = [0, 2, 3, 5, 7, 9, 10]; dg = lambda n, o=0: s.deg(n, o, DR); P = [0, 0, 3, 0]
    a = [(0, .3, 0), (.75, .2, 0), (1, .2, 3), (1.25, .3, 4)]; z = [(2, .3, 7), (2.75, .2, 6), (3, .2, 4), (3.25, .2, 3), (3.5, .3, 2)]
    for k in range(N):
        q = k * 4; r = P[k % 4]; full = k >= D or T <= k < H
        for x, l, n in a: L.n(q + x, l, dg(r + n, 0), 100); full and L.n(q + x, l, dg(r + n + 2, 0), 80)
        if k > 0 or True:
            for x, l, n in z: R.n(q + x, l, dg(r + n, 0), 98); full and R.n(q + x, l, dg(r + n - 2, 0), 76)
        for x, l, n in ((0, .7, 0), (.75, .2, 0), (1.5, .4, 4), (2, .3, 6), (2.5, .3, 7), (3, .3, 4), (3.5, .4, 2 if k % 4 != 3 else 6)): (k > 0 or x < 2) and bs.n(q + x, l, dg(r + n, -2), 108 if x in (0, 2) else 92)
        if H <= k < D:   # tune shot: lighter, keys and a flute hook
            ep.chord(q, 1.6, s.voice(r, 64, True, DR), 64); ep.chord(q + 2.5, 1, s.voice(r, 64, True, DR), 56); [dr.n(q + i * .5, .1, HHC, 60 + 14 * (i % 2)) for i in range(8)]; dr.n(q, .2, KICK, 92); dr.n(q + 2, .2, RIM, 84); dr.n(q + 2.5, .2, KICK, 78)
        else:
            dr.pattern([k], None, {KICK: 'X..x..x...x.....', SNARE: '....X..o.o..X..o', HHC: 'x.xxx.xxx.xxx.x.'}, vel=90, humanize=4, seed=k); full and dr.n(q + 3.5, .3, HHO, 72)
        if k >= D:
            for x, l, n in (((0, .3, 4), (.5, .3, 4), (1.5, .8, 6)) if (k - D) % 2 == 0 else ((0, .3, 7), (.75, .3, 6), (1.5, .4, 4), (2.5, 1.2, 2))): br.chord(q + x, l, [dg(r + n, 0), dg(r + n + 2, 0), dg(r + n + 4, 0)], 96); fl.n(q + x, l, dg(r + n + 4, 1), 84)
    dr.n(0, 1, CRASH, 90); dr.n(T * 4, 1, CRASH, 92); [dr.n(D * 4 - 1 + i * .25, .1, (TOMH, TOMH, TOMM, TOML)[i], 92 + 6 * i) for i in range(4)]; dr.n(D * 4, 1.5, CRASH, 112); s.cue(D * 4, 'riser', beats=4, amp=.08); s.cue(D * 4, 'impact', amp=.18)
    a = np.asarray(s.render(dur, fade_out=1.0)); return a * np.interp(np.arange(len(a)) / 48000, [0, 2.7, 2.9, c['turn'], c['fwd'], c['tune'] - .2, c['tune'] + .2, c['pass'] - .3, c['pass'], dur], [.85, .8, .6, .72, .85, .85, .55, .7, 1.15, 1.05])[:, None]      # the arc: quiet where it explains, full where it flies
