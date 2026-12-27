"""A seventies chase tune for a helicopter that will not stop falling: clavinet, wah guitar and congas over strings that keep sliding down, a brass dive into a dead stop at the ground, a ticking quiz, then the whole horn section when the stick goes sideways, and a bassoon for the bear."""
from music import *
def song(dur, c):
    s = Song.fit(c['out'], 8, 110, key='E', minor=True); b = s.beat_at; D = s.drop_bar * 4; q = {k: b(v) for k, v in c.items()}; hit = b(c['crash'] + 2.27); st_ = b(c['side'] + 1.13); fw, end = q['fwd'], q['end']; E = b(dur)
    cv = s.part('clav', 7, 92, 40, 24); gt = s.part('wah', 28, 96, 86, 24); bs = s.part('bass', 33, 118, 62, 8); br = s.part('horns', 61, 112, 70, 44); tp = s.part('trumpets', 56, 102, 54, 48); sr = s.part('strings', 48, 88, 64, 62); fl = s.part('flute', 73, 92, 46, 54); bn = s.part('bassoon', 70, 116, 60, 40); pz = s.part('pizz', 45, 98, 58, 40); vb = s.part('vibes', 11, 84, 78, 50); tm = s.part('timpani', 47, 110, 64, 40); dr = s.drums(KIT_ROOM, 116, 20)
    CLO, CHI, CMU = 64, 63, 62; R = [0, 0, 3, 3, 0, 0, 5, 6]
    def groove(B, r, v, full=1, up=0):
        a = s.deg(r, -2) + up; o = a + 12
        for x, l, p in ((0, .45, a), (.75, .2, a), (1.5, .3, o), (2, .4, a), (2.75, .2, a + 7), (3.25, .2, a + 10), (3.5, .4, o)): bs.n(B + x, l, p, v)
        ch = [p + up for p in (s.deg(r, 0), s.deg(r + 2, 0), s.deg(r + 4, 0), s.deg(r + 6, 0))]
        for x in (0, .75, 1.25, 1.75, 2.5, 3, 3.75): cv.chord(B + x, .16, ch[:3], v - 22)
        for i in range(16): gt.n(B + i * .25, .1, ch[(i * 3) % 4] + (12 if i % 4 == 2 else 0), v - (34 if i % 4 else 22))
        for x in range(4):
            for y, k, w in ((0, CLO, 84), (.25, CMU, 52), (.5, CHI, 78), (.75, CHI, 60)): dr.n(B + x + y, .1, k, w + v - 106)
        for x in (0, .75, 2, 2.5): dr.n(B + x, .3, KICK, v + 6)
        if full: [dr.n(B + x, .2, SNARE, v) for x in (1, 3)]
        for x in range(8): dr.n(B + x * .5, .1, HHC, 72 if x % 2 == 0 else 54)
    # falling: the band is at full power and the strings slide down all the way
    for k in range(int(q['crash'] // 4) + 1):
        B = k * 4
        if B + 4 <= q['crash'] + .8: groove(B, 0, 98)
        for i in range(8):
            x = B + i * .5
            if x < q['crash']: sr.chord(x, .52, [s.deg(4, 1) + 5 - (x * .5) // 1 % 12, s.deg(4, 0) + 5 - (x * .5) // 1 % 12], 88)
    [br.chord(x, .22, [s.deg(0, 0), s.deg(2, 0), s.deg(4, 0), s.deg(6, 0)], 108) for x in (0, .75, 1.5, 4, 4.75)]
    w = q['why']; w0 = np.ceil(w * 2) / 2; loop = [0, 2, 4, 6, 7, 6, 4, 2]
    for i in range(int((q['crash'] - w0) * 4)): fl.n(w0 + i * .25, .24, s.deg(loop[i % 8], 1), 78 + (i % 8 == 0) * 14); vb.n(w0 + i * .25 + .02, .3, s.deg(loop[(i + 4) % 8], 1), 52)
    # the dive
    j0 = np.ceil(q['crash'] * 2) / 2; n = int((hit - j0) * 4)
    for i in range(n):
        x = hit - (n - i) * .25; g = 28 * (i / n) ** 1.25; br.n(x, .27, int(76 - g), 96 + i); tp.n(x, .27, int(83 - g), 90 + i); sr.n(x, .27, int(88 - g), 90); dr.n(x, .1, SNARE, 52 + int(60 * i / n)); bs.n(x, .24, int(45 - g * .5), 104)
        if i % 2 == 0: dr.n(x, .2, KICK, 100); tm.n(x, .3, 40, 80 + i)
    tm.n(hit, 1.5, 40, 120); dr.n(hit, .5, KICK, 118); dr.n(hit, 1.4, CRASH, 100); bs.n(hit, .8, s.deg(0, -2), 110); bn.n(hit + 1.0, .4, s.deg(4, -1), 92); bn.n(hit + 1.5, .6, s.deg(0, -1), 96)
    # quiz
    a = np.ceil(q['quiz'])
    for i in range(int((q['side'] - a) * 2)):
        x = a + i * .5; pz.n(x, .3, s.deg([0, 4, 2, 4, 1, 5, 3, 5][i % 8], 0), 88); dr.n(x, .1, CHI if i % 2 else CLO, 82); bs.n(x, .3, s.deg(0, -2) + (0 if i % 4 < 2 else 1), 84) if i % 2 == 0 else None; cv.n(x + .25, .1, s.deg(4, 1), 58)
    sr.chord(a, q['side'] - a, [s.deg(4, 1), s.deg(5, 1)], 54)
    # same fall, then sideways
    a = np.ceil(q['side']); m = np.round(st_ * 2) / 2
    for i in range(int((m - a) * 2)): x = a + i * .5; bs.n(x, .3, s.deg(0, -2), 100); cv.chord(x, .2, s.triad(0, 0), 86); dr.n(x, .2, KICK, 96); sr.n(x, .55, s.deg(4, 1) + 3 - i, 92)
    for i in range(int((D - m) * 4)):
        x = m + i * .25; u = i / ((D - m) * 4); tp.n(x, .24, s.deg(int(12 * u), 0), 74 + int(36 * u)); br.n(x, .24, s.deg(int(12 * u), -1), 74 + int(36 * u)); dr.n(x, .1, SNARE, 48 + int(62 * u)); sr.n(x, .27, s.deg(int(12 * u) + 2, 1), 80)
        if i % 4 == 0: dr.n(x, .2, KICK, 104); bs.n(x, .8, s.deg(4, -2), 100)
    # out: horns in the relative major
    TH = [[(0, .7, 4), (.75, .2, 4), (1, .9, 7), (2, .45, 6), (2.5, .45, 7), (3, .9, 9)], [(0, 1.4, 8), (1.5, .45, 7), (2, .45, 6), (2.5, .45, 5), (3, .9, 6)], [(0, .7, 7), (.75, .2, 7), (1, .9, 9), (2, .45, 8), (2.5, .45, 9), (3, .9, 11)], [(0, 1.9, 9), (2, .4, 7), (2.5, .4, 6), (3, .8, 4)]]
    r2 = [2, 5, 3, 6]; k = 0; last = np.round(end)
    while D + k * 4 < last - .1:
        B = D + k * 4; groove(B, r2[k % 4], 106); f = B >= fw - 1; [sr.chord(B, 3.9, [p + 12 for p in s.triad(r2[k % 4], 0)], 84)]
        for x, l, g in TH[k % 4]:
            if B + x >= last - .1: continue
            if not f: tp.n(B + x, l, s.deg(g, 0), 108); br.chord(B + x, l, [s.deg(g, 0), s.deg(g - 2, 0), s.deg(g - 5, 0)], 104)
            else: fl.n(B + x, l, s.deg(g, 1), 104); tp.n(B + x, l, s.deg(g, 0), 70); vb.n(B + x, l, s.deg(g, 1), 70)
        if f: [br.chord(B + x, .2, [p + 12 for p in s.triad(r2[k % 4], -1)], 90) for x in (1.75, 3.75)]
        k += 1
    for p in s.parts: p.notes = [z for z in p.notes if not (z[0] >= last - .02)]
    dr.n(D, 2, CRASH, 108); e = last
    bn.n(e, .4, s.deg(4, -1), 100); bn.n(e + .5, .4, s.deg(5, -1), 100); bn.n(e + 1, .4, s.deg(4, -1), 100); bn.n(e + 1.5, .4, s.deg(2, -1), 98); pz.n(e, .3, s.deg(0, 0), 80); pz.n(e + 1, .3, s.deg(4, 0), 76)
    f = np.round(b(c['end'] + 1.5) * 2) / 2; f = max(f, e + 2.5); bn.n(f, .3, s.deg(4, -2), 108); bn.n(f + .5, 1.0, s.deg(0, -2), 114); br.chord(f + .5, .5, s.triad(0, 0), 96); cv.chord(f + .5, .3, s.triad(0, 0), 90); dr.n(f + .5, .3, KICK, 110); dr.n(f + .5, .5, SPLASH, 80)
    s.cue(D, 'impact', amp=.12); s.cue(D, 'riser', beats=4, amp=.05)
    a = np.asarray(s.render(dur, fade_out=.6)); H = c['crash'] + 2.27
    return a * np.interp(np.arange(len(a)) / 48000, [0, c['why'], c['why'] + .1, c['crash'], H, H + .3, c['quiz'], c['side'], c['out'] - .05, c['out'], c['end'], c['end'] + .1, dur], [1, 1, .85, .95, 1.15, .9, .9, .95, 1.1, 1.15, 1.1, 1.7, 1.7])[:, None]
