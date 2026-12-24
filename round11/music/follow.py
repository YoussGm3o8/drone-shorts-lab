"""Big open 80s air show rock: a pulsing synth bass and one guitar theme, the band trips over itself while the planes are a mess, then all five parts lock in on the pass."""
from music import *
def song(dur, c):
    s = Song.fit(c['pass'], 9, 124, key='D', minor=False); b = s.beat_at; D = s.drop_bar; N = int(np.ceil(b(dur) / 4)) + 1; M0, M1 = b(c['mess']), b(c['join'])
    sb = s.part('synbass', 38, 108, 64, 8); pd = s.part('pad', 50, 70, 64, 60, 40); g = s.part('lead', 29, 92, 58, 46); g2 = s.part('lead2', 30, 80, 78, 46); pl = s.part('pluck', 28, 84, 98, 40, 30); ar = s.part('arp', 81, 58, 34, 50); hn = s.part('horns', 61, 82, 64, 50); dr = s.drums(KIT_POWER, 112, 34)
    P = [0, 4, 5, 3]; th = [[(0, 1.5, 4), (1.5, .5, 5), (2, 2, 7)], [(0, 1.5, 6), (1.5, .5, 5), (2, 1, 4), (3, 1, 1)], [(0, 1.5, 2), (1.5, .5, 4), (2, 2, 7)], [(0, 1, 5), (1, 1, 4), (2, 1, 2), (3, 1, 4)]]
    for k in range(N):
        q = k * 4; r = P[k % 4]; mess = M0 - .1 <= q + 1 < M1 - .1; big = k >= D
        if mess:   # tom stumbles, detuned stabs, everyone enters at a different moment
            m = k - int(np.ceil((M0 - 1) / 4)); [dr.n(q + x, .2, n, v) for x, n, v in ((0, KICK, 100), (.7, TOMH, 84), (1.2, SNARE, 90), (1.9, TOMM, 88), (2.4, KICK, 92), (2.9, TOML, 92), (3.3, SNARE, 84), (3.7, TOMH, 80))]
            for i, x in enumerate((0, .6, 1.3, 2.1, 2.7, 3.4)): pl.n(q + x, .4, s.deg((0, 5, 2, 8, 3, 6)[(i + m) % 6], 0), 88); ar.n(q + x + .22, .3, s.deg((4, 1, 7, 2, 9, 0)[(i * 2 + m) % 6], 1) + (i % 2), 76)
            sb.n(q, 1.2, s.deg(0, -2), 100); sb.n(q + 1.6, .7, s.deg(1, -2) - 1, 94); sb.n(q + 2.7, 1, s.deg(3, -2), 96); hn.n(q + 2.1, 1.4, s.deg(3, -1), 80); hn.n(q + 2.35, 1.1, s.deg(3, -1) + 1, 74); continue
        for i in range(8): sb.n(q + i * .5, .4, s.deg(r, -2) + (12 if i in (3, 6) else 0), 104 if i % 2 == 0 else 88)
        pd.chord(q, 3.9, s.voice(r, 62), 74 if big else 62)
        for i in range(16): (big or i % 2 == 0) and ar.n(q + i * .25, .2, s.deg(r + (0, 2, 4, 7)[i % 4], 1), 60 + 14 * (i % 4 == 0))
        if k >= 1 or True:
            [dr.n(q + x, .2, KICK, 106) for x in ((0, 1, 2, 3) if big else (0, 1.5, 2))]; [dr.n(q + x, .2, SNARE, 108) for x in (1, 3)]; [dr.n(q + i * .5, .1, HHC if not big else (HHO if i % 2 else HHC), 74) for i in range(8)]
        for x, l, n in th[k % 4]:
            g.n(q + x, l * .97, s.deg(n, 1), 100)
            if big: g2.n(q + x, l * .97, s.deg(n - 2, 1), 90); hn.n(q + x, l * .9, s.deg(n, 0), 88)
    dr.n(0, 1, CRASH, 96); J = int(np.ceil(M1 / 4 - .1)); dr.n(J * 4, 1, CRASH, 100); [dr.n(D * 4 - 2 + i * .25, .12, (SNARE, SNARE, TOMH, TOMH, TOMM, TOMM, TOML, TOML)[i], 84 + 5 * i) for i in range(8)]; dr.n(D * 4, 1.5, CRASH, 118); s.cue(D * 4, 'riser', beats=6, amp=.1); s.cue(D * 4, 'impact', amp=.24)
    a = np.asarray(s.render(dur, fade_out=1.0)); return a * np.interp(np.arange(len(a)) / 48000, [0, 2.7, 2.9, c['mess'], c['join'], c['pass'] - .4, c['pass'], c['turn'], dur], [.95, .9, .55, .7, .75, .8, 1.15, 1.05, 1.05])[:, None]      # the arc: quiet where it explains, full where it flies
