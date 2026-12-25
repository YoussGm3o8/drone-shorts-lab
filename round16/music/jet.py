"""A circus march for a jet with good manners: pizzicato and tuba while it hovers and spins, a little fanfare for the bow, a drum roll before the blast, then a full brass gallop once it flies, and a soft landing."""
from music import *
def song(dur, c):
    s = Song.fit(c['go'] + .4, 17, 138, key='Bb', minor=False); b = s.beat_at; D = s.drop_bar; N = int(np.ceil(b(dur) / 4)) + 1; hs = b(c['stop']); hl = b(c['land']); he = b(c['end']); hb = b(c['blast'])
    pz = s.part('pizz', 45, 96, 80, 34); tb = s.part('tuba', 58, 104, 60, 16); cl = s.part('clarinet', 71, 82, 44, 36); tp = s.part('trumpet', 56, 98, 70, 40); hn = s.part('horns', 60, 88, 40, 46); st = s.part('strings', 48, 80, 52, 48); gl = s.part('glock', 9, 62, 88, 44); dr = s.drums(KIT_ORCH, 112, 26); dk = s.drums(KIT_ROOM, 104, 18) if False else dr
    P = [0, 3, 4, 0, 5, 3, 4, 4]
    T = [[(0, .5, 4), (.5, .5, 5), (1, .5, 4), (1.5, .5, 2), (2, 1, 0), (3, 1, 2)], [(0, .5, 5), (.5, .5, 6), (1, .5, 5), (1.5, .5, 3), (2, 2, 0)], [(0, .5, 6), (.5, .5, 7), (1, .5, 6), (1.5, .5, 4), (2, 1, 1), (3, 1, 4)], [(0, 1, 7), (1, .5, 4), (1.5, .5, 5), (2, 2, 4)]]
    for k in range(N):
        q = k * 4; r = P[k % 8]; fly = q >= D * 4 - .1 and q < hs - .5; quiet = q >= hb - 2.5 and q < D * 4 - .1; land = q >= hs - .5 and q < he - .5
        if q >= he - .5: fly = True
        if quiet:
            [st.chord(q + i * .25, .2, [s.deg(4, 0), s.deg(6, 0), s.deg(8, 0)], 54 + min(50, int((q + i * .25 - hb + 2.5) * 4))) for i in range(16)]; [dr.n(q + i * .25, .12, SNARE, min(112, 44 + int((q + i * .25 - hb + 2.5) * 5))) for i in range(16)]; tb.n(q, 3.6, s.deg(4, -2), 90); continue
        for x, d in ((0, 0), (2, 4)): tb.n(q + x, .5, s.deg(r + d - (7 if r + d > 5 else 0), -2 if r + d <= 5 else -1), 108 if fly else 92)
        for x in (1, 3): (hn if fly else pz).chord(q + x, .3, [s.deg(r + d, 0) for d in (0, 2, 4)], 92 if fly else 84)
        if fly:
            [hn.chord(q + x, .22, [s.deg(r + d, 0) for d in (0, 2, 4)], 78) for x in (.5, 1.5, 2.5, 3.5)]; [tp.n(q + x, l * .85, s.deg(d, 1), 104) for x, l, d in T[k % 4]]; [cl.n(q + i * .25, .2, s.deg(r + (0, 2, 4, 7)[i % 4], 1), 66) for i in range(16)]
            [dr.n(q + x, .2, KICK, 112) for x in (0, 2)]; [dr.n(q + x, .2, SNARE, 104) for x in (1, 3)]; [dr.n(q + x, .1, SNARE, 62) for x in (.5, .75, 1.5, 2.5, 2.75, 3.5)]
        elif land:
            st.chord(q, 3.8, [s.deg(r + d, 0) for d in (0, 2, 4)], 72); [cl.n(q + x, l * .9, s.deg(d, 0), 78) for x, l, d in T[k % 4]]; [gl.n(q + x, .4, s.deg(r + d, 1), 58) for x, d in ((0, 0), (1.5, 2), (3, 4))]
        else:
            [cl.n(q + x, l * .55, s.deg(d, 0), 88) for x, l, d in T[k % 4]]; [gl.n(q + x, .3, s.deg(d, 1), 50) for x, l, d in T[k % 4][:3]]; [dr.n(q + x, .1, TAMB, 58) for x in (1, 3)]; dr.n(q, .2, KICK, 70)
    f = round(b(c['bow'] + .9)); [tp.chord(f + x, l, [s.deg(d + e, 0) for e in (0, 2, 4)], 96) for x, l, d in ((0, .3, 0), (.5, .3, 0), (1, 1.4, 4))]
    dr.n(D * 4, 3, CRASH, 118); dr.n(round(he / 4) * 4, 3, CRASH, 110); s.cue(D * 4, 'riser', beats=5, amp=.07); s.cue(D * 4, 'impact', amp=.2); a = np.asarray(s.render(dur, fade_out=.6)); g = c['go'] + .4
    return a * np.interp(np.arange(len(a)) / 48000, [0, c['blast'], c['blast'] + .4, g - .05, g, c['stop'] - .1, c['stop'] + .3, c['end'] - .1, c['end'], dur], [1.6, 1.5, .8, .95, 1.12, 1.12, .95, .95, 1.12, 1.1])[:, None]
