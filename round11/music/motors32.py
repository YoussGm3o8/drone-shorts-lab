"""Sneaky pizzicato and upright bass that keeps going while motors drop out, then low strings for the bad corner, and the band is back for the punchline."""
from music import *
def song(dur, c):
    s = Song.fit(c['corner'], 11, 120, key='D', minor=True); b = lambda t: s.beat_at(t); D = s.drop_bar; N = int(np.ceil(b(dur) / 4)) + 1; hit = b(c['end']); hb = int(np.floor(hit / 4 + .01))
    pz = s.part('pizz', 45, 100, 50, 35); bs = s.part('upright', 32, 114, 64, 8); mr = s.part('marimba', 12, 84, 86, 35); cl = s.part('clar', 71, 80, 40, 35); br = s.part('low', 60, 78, 74, 40); st = s.part('strings', 48, 84, 60, 50); dr = s.drums(KIT_STANDARD, 104, 20)
    P = [0, 0, 3, 4, 0, 5, 3, 4]; line = [(0, 0), (.5, 4), (1, 7), (1.5, 4), (2, 2), (2.5, 4), (3, 5), (3.5, 4)]
    def groove(k, d, lv):
        q = k * 4; r = s.deg(d, -2)
        for x, g in ((0, 0), (1.5, 0), (2, 4), (3, 2), (3.5, 1)): bs.n(q + x, .42, s.deg(d + g, -2), 104 if x == 0 else 90)
        for x, g in line: pz.n(q + x, .3, s.deg(d + g, 0), 92 if x % 1 == 0 else 72)
        for x in (1, 3): dr.n(q + x, .2, RIM if lv < 2 else SNARE, 82 if lv < 2 else 90)
        if lv >= 1: [dr.n(q + x, .2, KICK, 96) for x in (0, 1.5, 2.5)]; [dr.n(q + i * .5, .1, SHAKER, 60 + 14 * (i % 2)) for i in range(8)]
        if lv >= 2: [dr.n(q + x, .1, HHC, 58) for x in np.arange(0, 4, .5)]; [mr.n(q + x, .3, s.deg(d + g, 1), 84) for x, g in ((0, 4), (.75, 2), (1.5, 4), (2.5, 7), (3.25, 6))]
        if lv >= 3: [cl.n(q + x, l, s.deg(d + g, 1), 92) for x, l, g in (((0, .4, 0), (.5, .4, 2), (1, .9, 4), (2, .4, 5), (2.5, .4, 4), (3, .8, 2)) if k % 2 == 0 else ((0, .4, 4), (.5, .4, 5), (1, .9, 7), (2.5, .4, 4), (3, .8, 1)))]
    la = int(np.ceil(b(c['land']) / 4 - .25))
    for k in range(D): groove(k, P[k % 8], min(3, k // 2) if k < la else 0)      # the band thins out for the landing
    [dr.n(D * 4 - 1 + i * .25, .12, SNARE, 74 + 8 * i) for i in range(4)]
    s.cue(D * 4, 'impact', amp=.26)
    for k in range(D, hb + 1):
        q = k * 4; d = [0, 0, 1, 1, 4, 4][min(k - D, 5)]
        for i in range(8):
            if q + i * .5 < hit - .3: st.n(q + i * .5, .3, s.deg(d, -1), 84 + 4 * (k - D)); st.n(q + i * .5, .3, s.deg(d + 2, -1), 78 + 4 * (k - D)); bs.n(q + i * .5, .3, s.deg(d, -2), 100)
        if q < hit - .3: br.chord(q, 1.6, [s.deg(d, -2), s.deg(d + 4, -2), s.deg(d, -1)], 88); dr.n(q, .4, KICK, 110)
        [dr.n(q + x, .2, TOML, 82 + 5 * (k - D)) for x in (1.5, 2.5, 3, 3.5) if q + x < hit - .3]
    for k in range(0, N - hb + 1):
        q = hit + k * 4; j = 0 if k == 0 else k
        for x, g in ((0, 0), (1.5, 0), (2, 4), (3, 2), (3.5, 1)): bs.n(q + x, .42, s.deg([0, 3][k % 2] + g, -2), 100)
        for x, g in line: pz.n(q + x, .3, s.deg([0, 3][k % 2] + g, 0), 88)
        for x in (1, 3): dr.n(q + x, .2, SNARE, 86)
        for x in (0, 1.5, 2.5): dr.n(q + x, .2, KICK, 96)
        [mr.n(q + x, .3, s.deg([0, 3][k % 2] + g, 1), 84) for x, g in ((0, 4), (.75, 2), (1.5, 4), (2.5, 7), (3.25, 6))]
    # quiet start, full band at half dead, a hush when only one corner is hit, growing until it flips, a breath, then the punchline
    a = np.asarray(s.render(dur, fade_out=.8)); g = np.interp(np.arange(len(a)) / 48000, [0, c['one'], c['half'], c['land'] - .3, c['land'] + .6, c['corner'] - .2, c['corner'] + .1, c['flip'], c['flip'] + .5, c['end'] - .5, c['end'] - .05, c['end']], [.75, .6, 1.05, 1.1, .7, .6, .3, 1.25, .8, .35, .3, 1.15])
    return a * g[:, None]
