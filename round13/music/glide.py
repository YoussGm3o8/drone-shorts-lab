"""Sneaky pizzicato and a bassoon for the sharks, wind only at every splash, and a ukulele and whistle beach tune when a plane makes it to the sand."""
from music import *
def song(dur, c):
    s = Song.fit(c['beach'] + 1.7, 16, 138, key='D', minor=True); b = s.beat_at; N = int(np.ceil(b(dur) / 4)) + 1; X = lambda k, o=0: b(c[k] + o)
    pz = s.part('pizz', 45, 104, 44, 50); bn = s.part('bassoon', 70, 104, 78, 40); ba = s.part('bass', 32, 108, 64, 10); uk = s.part('uke', 24, 96, 38, 30); wh = s.part('whistle', 78, 78, 70, 60); br = s.part('brass', 61, 84, 58, 35); st = s.part('strings', 48, 66, 64, 70); mb = s.part('marimba', 12, 84, 92, 40); dr = s.drums(KIT_ROOM, 104, 24)
    dead = X('hook', .9); w1, w2, w3 = X('splash1', 1.3), X('splash2', 1.5), X('splash3', 1.2); fast, best, beach, land, wind, sp3, win, dry, end = X('fast'), X('best'), X('beach'), X('beach', 1.7), X('wind'), X('splash3'), X('win'), X('win', 2.6), X('end'); stall = X('slow', 2.3)
    # minor, for the sea: a creeping line. major, for the beach
    BM = [38, 38, 43, 38, 46, 45, 38, 45]; CM = [[62, 65, 69], [62, 65, 69], [62, 67, 70], [62, 65, 69], [62, 65, 70], [61, 64, 69], [62, 65, 69], [61, 64, 67]]
    LM = [[62, None, 65, 69, None, 68, 69, None], [62, None, 65, 69, 74, None, 69, None], [67, None, 70, 74, None, 73, 74, None], [69, None, 65, 62, None, 61, 62, None], [70, None, 74, 77, None, 76, 74, None], [69, None, 73, 76, None, 75, 76, None], [74, None, 69, 65, None, 64, 65, None], [69, 67, 64, 61, 64, 67, 69, 73]]
    BJ = [38, 43, 45, 38, 47, 43, 45, 38]; CJ = [[62, 66, 69, 74], [62, 67, 71, 74], [61, 64, 69, 73], [62, 66, 69, 74], [62, 66, 71, 74], [62, 67, 71, 74], [61, 64, 69, 73], [62, 66, 69, 74]]
    LJ = [[78, None, 76, 74, None, 69, 74, 76], [79, None, 78, 76, None, 74, 71, None], [76, None, 81, 79, None, 76, 73, 76], [78, None, 74, None, 81, None, None, None], [78, 79, 81, None, 78, None, 74, None], [79, None, 83, 81, None, 79, 76, None], [81, None, 79, 76, None, 73, 76, None], [74, None, 78, None, 74, None, None, None]]
    for k in range(-1, N):
        q = k * 4; i = k % 8
        for x in range(8):
            y = q + x * .5
            if y < 0 or w1 - .3 <= y < w1 + 1.6 or w2 - .3 <= y < w2 + 1.6 or w3 - .3 <= y < w3 + 1.6 or dead <= y < dead + 1.5 or stall <= y < stall + 2 or land - .5 <= y < land or dry - .5 <= y < dry: continue
            happy = land <= y < wind or y >= dry; tense = wind <= y < sp3 + 9; full = y >= dry; push = fast <= y < w2
            if not happy:
                v = 92 if push else 86 if tense else 78; u = clampf((y - best) / (land - best)) if best <= y < land else 0
                if x % 2 == 0: ba.n(y, .4, BM[i] + (0 if x % 4 == 0 else 7), v + 8)
                n = LM[i][x]
                if n: pz.n(y, .3, n, v + 10 + 10 * u); 
                if n and best <= y < land: mb.n(y, .3, n + 12, 60 + 40 * u)
                if push or tense: [pz.n(y + j, .15, BM[i] + 24, 58) for j in (0, .25)]
                if x == 3: pz.chord(y, .3, CM[i], v - 10)
                dr.n(y, .1, HHC, 46 + 14 * (x % 2)); 
                if x in (0, 4): dr.n(y, .2, KICK, v - 4 + 12 * u)
                if x in (2, 6) and (push or tense or u > .3): dr.n(y, .1, RIM, 74)
                # the sharks' own little growl
                if k % 2 == 1 and x in (0, 1, 3) and not push: bn.n(y, .4, [38, 41, 36][(0, 1, 3).index(x)], 96)
                if tense: bn.n(y, .4, [38, 41, 44, 41][x % 4], 70 + 4 * x)
            else:
                v = 100 if full else 90
                if x % 2 == 0: ba.n(y, .45, BJ[i] + (0 if x % 4 == 0 else 7), v + 6)
                if x != 4: uk.chord(y, .3 if x % 2 else .45, CJ[i], v - 6 + 10 * (x in (2, 6)), strum=.03 if x % 2 == 0 else .015)
                n = LJ[i][x]
                if n: wh.n(y, .5, n, v - 4); mb.n(y, .3, n - 12, 70)
                if n and full: br.n(y, .4, n - 12, 82)
                if full and x == 0: st.chord(y, 3.8, CJ[i], 70)
                dr.n(y, .1, 82, 56 + 16 * (x % 2)); 
                if x in (0, 3, 4): dr.n(y, .2, KICK, v)
                if x in (2, 6): dr.n(y, .2, SNARE if full else RIM, v)
    # engine cuts: one falling line and a held low note
    [pz.n(dead + j * .25, .3, n, 90 - 6 * j) for j, n in enumerate([74, 70, 68, 65, 62])]; ba.n(dead + 1.25, 2, 38, 90)
    st.chord(stall, 2.4, [62, 65, 68, 71], 74); [pz.n(stall + .8 + j * .25, .25, 74 - j, 84) for j in range(5)]
    for h in (w1, w2, w3): bn.n(h + .7, .8, 41, 104); bn.n(h + 1.2, 1.4, 38, 108)
    for h, a in ((land, .06), (dry, .08)): s.cue(h, 'riser', beats=3.5, amp=a); dr.n(h, 2, CRASH, 106); s.cue(h, 'impact', amp=.08)
    dr.n(end, 2, CRASH, 90)
    a = np.asarray(s.render(dur, fade_out=1.0)).copy(); T = lambda k, o=0: c[k] + o
    return a * np.interp(np.arange(len(a)) / 48000, [0, T('pick'), T('slow'), T('fast'), T('splash2'), T('best'), T('beach', 1.6), T('beach', 1.8), T('wind'), T('splash3'), T('win', 2.4), T('win', 2.7), dur], [1.1, 1.0, 1.0, 1.2, 1.2, .95, 1.1, 1.2, 1.1, 1.15, 1.1, 1.25, 1.15])[:, None]
def clampf(x): return max(0., min(1., x))
