"""Alpine speed polka: a lonely horn on the summit, an accordion that winds up while the wind is explained, then punk polka for the laps. The speed camera stops the band dead, a tuba reads out the fine, and it all comes back louder."""
from music import *
def song(dur, c):
    hit = c['lapa']; s = Song.fit(hit, 6, 164, key='D', minor=False, lo=140, hi=184); b = s.beat_at; N = int(np.ceil(b(dur) / 4)) + 1
    ho = s.part('horn', 60, 96, 50, 50); ac = s.part('accordion', 21, 92, 44, 26); ac2 = s.part('accordion lead', 21, 104, 76, 22); tu = s.part('tuba', 58, 112, 62, 12); gt = s.part('guitar', 30, 76, 90, 14); st = s.part('strings', 48, 60, 64, 46); ti = s.part('timpani', 47, 100, 60, 30); dr = s.drums(KIT_POWER, 106, 14)
    CH = [(38, [62, 66, 69]), (43, [62, 67, 71]), (45, [61, 64, 69]), (38, [62, 66, 69])]; ME = [[74, 78, 81, 78, 86, 81, 78, 81], [79, 83, 86, 83, 91, 86, 83, 86], [81, 85, 88, 85, 93, 91, 88, 85], [86, 85, 86, 88, 86, 81, 78, 0]]
    how, lapa, cam, photo, gees, end = [b(c[k]) for k in ('how', 'lapa', 'cam', 'photo', 'gees', 'end')]; stop = b(c['cam'] + 1.7); E2 = b(dur - .75)
    [ho.n(b(0) + x, l, n, v) for x, l, n, v in ((.2, 1.3, 62, 88), (1.6, .8, 69, 92), (2.5, 1.7, 74, 104), (4.4, .7, 78, 100), (5.2, 2.6, 74, 100))]
    for k in range(int(np.floor(b(0) / 4)), N):
        r, ch = CH[k % 4]
        for x in range(8):
            y = k * 4 + x * .5
            if y < how - .01 or y > E2: continue
            full = lapa - .01 <= y < stop or y >= gees - .01
            if full:
                if x % 2 == 0: tu.n(y, .4, r if x % 4 == 0 else r - 5 if r > 40 else r + 7, 116); dr.n(y, .2, KICK, 116); gt.chord(y, .12, [r + 12, r + 19], 70)
                else: ac.chord(y, .2, ch, 100); dr.n(y, .2, SNARE, 108); gt.chord(y, .16, [r + 12, r + 19, r + 24], 96)
                dr.n(y, .1, HHC, 74); dr.n(y + .25, .1, HHC, 46); m = ME[k % 4][x]
                if m: ac2.n(y, .42, m, 112); (y >= gees) and ac2.n(y, .42, m - 12, 84)
            elif y < lapa:
                f = (y - how) / max(1, lapa - how); 
                if x % 2: ac.chord(y, .16, ch, int(56 + 40 * f))
                elif x % 4 == 0 or f > .45: tu.n(y, .32, r, int(70 + 36 * f))
                if f > .55: dr.n(y, .12, HHC, int(50 + 40 * f))
        if how <= k * 4 < lapa - 1: st.chord(k * 4, 3.9, ch, 66)
        if gees <= k * 4 < E2 - 2 or lapa <= k * 4 < stop - 2: st.chord(k * 4, 3.9, [n + 12 for n in ch], 78)
    [dr.n(lapa - 2 + i * .25, .12, SNARE, 60 + 7 * i) for i in range(8)]; [ti.n(lapa - 2 + i * .25, .2, 38, 60 + 6 * i) for i in range(8)]
    for z in (lapa, b(c['lapb']), b(c['lapc']), cam, gees, end): dr.n(z, 2, CRASH, 118)
    q = b(c['photo'] + .45); [tu.n(q + x, l, n, 104) for x, l, n in ((0, .4, 50), (.75, .4, 49), (1.5, .4, 48), (2.25, 1.6, 47))]
    [dr.n(gees - 1 + i * .25, .12, SNARE, 80 + 9 * i) for i in range(4)]; s.cue(lapa - .1, 'reverse', beats=4, amp=.06); s.cue(gees - .05, 'reverse', beats=2, amp=.05)
    ac2.chord(E2, 1, [74, 78, 81, 86], 118); tu.n(E2, 1, 38, 118); gt.chord(E2, 1, [50, 57, 62], 100); dr.n(E2, 2, CRASH, 124); dr.n(E2, .3, KICK, 124)
    a = np.asarray(s.render(dur, fade_out=.5)).copy()
    return a * np.interp(np.arange(len(a)) / 48000, [0, c['how'], c['lapa'] - .4, c['lapa'], c['cam'] + 1.68, c['photo'], c['gees'] - .2, c['gees'], dur], [.75, .55, .9, 1.15, 1.2, .8, .9, 1.25, 1.15])[:, None]
