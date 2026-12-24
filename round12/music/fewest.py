"""The band loses a player each time a motor goes: full band, then no guitar, no organ, only bass and a hat. All back for the race, then nothing for the brick."""
from music import *
def song(dur, c):
    s = Song.fit(c['race'], 10, 124, key='G', minor=False); b = s.beat_at; D = s.drop_bar; N = int(np.ceil(b(dur) / 4)) + 1; h3, h2, h1, hr, hz = [b(c[k]) for k in ('three', 'two', 'one', 'race', 'zero')]
    gt = s.part('guitar', 28, 88, 90, 26); og = s.part('organ', 16, 78, 40, 36); bs = s.part('bass', 33, 108, 64, 8); wh = s.part('whistle', 78, 80, 72, 46); br = s.part('brass', 61, 92, 50, 36); dr = s.drums(KIT_ROOM, 112, 18); P = [0, 5, 3, 4]
    T = [[(0, .5, 4), (.5, .5, 4), (1, .5, 5), (1.5, 1, 4), (3, .5, 2), (3.5, .5, 1)], [(0, .5, 0), (1, .5, 2), (1.5, 1.5, 5)], [(0, .5, 5), (.5, .5, 5), (1, .5, 4), (1.5, 1, 3), (3, 1, 0)], [(0, .5, 1), (1, .5, 2), (1.5, 1.5, 4)]]
    for k in range(N):
        q = k * 4; r = P[k % 4]
        if q >= hz - .5: break
        n = 4 if q < h3 - 1 or q >= hr - .5 else 3 if q < h2 - 1 else 2 if q < h1 - 1 else 1; full = q >= hr - .5
        [bs.n(q + x, l, s.deg(r + d, -2), 104) for x, l, d in ((0, .7, 0), (1, .4, 4), (1.5, .4, 5), (2, .7, 4), (3, .4, 2), (3.5, .4, 1))]
        [wh.n(q + x, l * .85, s.deg(d, 1), 88) for x, l, d in T[k % 4]]
        if n >= 4: [gt.chord(q + x, .16, [s.deg(r + d, 0) for d in (0, 2, 4)], 84) for x in (.5, 1.5, 2.5, 3.5)]
        if n >= 3: og.chord(q, 3.7, [s.deg(r + d, 0) for d in (0, 2, 4)], 62)
        if n >= 2: [dr.n(q + x, .2, KICK, 106) for x in (0, 2, 2.5)]; [dr.n(q + x, .2, SNARE, 98) for x in (1, 3)]
        [dr.n(q + i * .5, .1, HHC if n > 1 else SHAKER, 74 if i % 2 == 0 else 56) for i in range(8)]
        if full: br.chord(q, .5, [s.deg(r + d, 0) for d in (0, 2, 4)], 92); br.chord(q + 1.5, .4, [s.deg(r + d, 0) for d in (0, 2, 4)], 84)
    for B in (0, round(hr / 4) * 4): dr.n(B, 2, CRASH, 108)
    h = b(c['zero'] + 2.9); [br.n(h + i * 1.0, .95, s.deg(d, 0), 96) for i, d in enumerate((4, 3, 2))]; br.n(h + 3, 2.2, s.deg(1, 0), 98); s.cue(hr, 'impact', amp=.16); s.cue(hr, 'riser', beats=6, amp=.07)
    a = np.asarray(s.render(dur, fade_out=.4)); z = c['zero']; return a * np.interp(np.arange(len(a)) / 48000, [0, c['three'], c['one'] - .1, c['one'], c['race'] - .1, c['race'], z - .05, z + .25, dur], [1, .95, .85, .85, .85, 1.12, 1.12, .75, .85])[:, None]
