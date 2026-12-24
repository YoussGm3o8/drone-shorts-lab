"""Drum and bass: a held breath over the hook, the break drops when the dash starts, half time while it thinks, full speed again for the dive and the ten saves."""
from music import *
def song(dur, c):
    s = Song.fit(c['save'], 5, 164, key='F', minor=True); b = s.beat_at; D = s.drop_bar; N = int(np.ceil(b(dur) / 4)) + 1; H0, H1 = int(round(b(c['how']) / 4)), int(round(b(c['dive']) / 4)); E = int(round(b(c['end']) / 4))
    rb = s.part('reese', 38, 112, 64, 6); sb = s.part('sub', 39, 104, 64, 4); pd = s.part('pad', 89, 74, 64, 70, 40); ld = s.part('lead', 81, 80, 58, 44, 20); st = s.part('stab', 62, 84, 82, 40); pl = s.part('pluck', 11, 72, 44, 60); dr = s.drums(KIT_ELECTRONIC, 114, 18); d2 = None
    P = [0, 5, 3, 4]; hook = [[(0, .5, 7), (.75, .5, 7), (1.5, .5, 9), (2.5, .5, 8), (3, .75, 7)], [(0, .5, 9), (.75, .5, 9), (1.5, 1, 11), (2.75, 1, 9)], [(0, .5, 7), (.75, .5, 7), (1.5, .5, 9), (2.5, .5, 8), (3, .75, 5)], [(0, 1.4, 6), (1.5, 1, 8), (2.75, 1, 4)]]
    for k in range(N):
        q = k * 4; r = P[k % 4]; pd.chord(q, 3.95, s.voice(r, 60), 66 if k < D else 72)
        if k < D:   # intro: heartbeat and clicks, more each bar
            dr.n(q, .2, KICK, 92); k and dr.n(q + 2.5, .2, KICK, 78); [dr.n(q + i * .5, .1, HHC, 44 + 8 * k) for i in range(1 if k < 1 else 0, 8)]; sb.n(q, 3.6, s.deg(r, -2), 88)
            for x, l, n in hook[k % 4]: pl.n(q + x, l, s.deg(n, 0), 78)
            k >= 2 and dr.n(q + 2, .2, SNARE, 84); continue
        if H0 <= k < H1:   # half time, thinking
            dr.n(q, .2, KICK, 104); dr.n(q + 2, .3, SNARE, 104); [dr.n(q + i * .5, .1, HHC, 58) for i in range(8)]; dr.n(q + 3.25, .2, KICK, 80); rb.n(q, 1.8, s.deg(r, -2), 98); rb.n(q + 2.5, 1.3, s.deg(r + 4, -3), 92); [pl.n(q + i * .5, .3, s.deg(r + (0, 4, 7, 9)[i % 4], 1), 72) for i in range(8)]; continue
        dr.pattern([k], None, {KICK: 'X.........X.....' if k % 2 == 0 else 'X..x......X.....', SNARE: '....X..o.o..X..o', HHC: 'x.x.x.x.x.x.x.x.', RIDE: '..x...x...x...x.'}, vel=98, humanize=3, seed=k)
        for x, l, n in ((0, .8, 0), (1, .4, 0), (1.5, .9, 0), (2.5, .4, 2), (3, .9, -1 if k % 2 else 4)): rb.n(q + x, l, s.deg(r + n, -2), 106)
        sb.n(q, 3.8, s.deg(r, -2), 84)
        for x, l, n in hook[(k - D) % 4]: ld.n(q + x, l, s.deg(n, 0), 92); (k >= H1) and ld.n(q + x, l, s.deg(n, 1), 74)
        for x in ((.75, 2.25) if k % 2 else (.75,)): st.chord(q + x, .22, s.voice(r, 66), 86)
    [dr.n(D * 4 - 2 + i * .25, .1, SNARE, 60 + 8 * i) for i in range(8)]; [dr.n(H1 * 4 - 1 + i * .25, .1, SNARE, 78 + 8 * i) for i in range(4)]
    for k in (D, H1): dr.n(k * 4, 1.5, CRASH, 112); s.cue(k * 4, 'riser', beats=6, amp=.1); s.cue(k * 4, 'impact', amp=.24)
    dr.n(E * 4, 1, CRASH, 92); return s.render(dur, fade_out=1.0)
