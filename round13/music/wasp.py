"""Buzzing chromatic strings and pizzicato, a bug that is up to no good, then a proper drop when the sensor is switched off."""
from music import *
def song(dur, c):
    s = Song.fit(c['again'], 20, 132, key='D', minor=True); b = s.beat_at; X = lambda k: b(c[k]); N = int(np.ceil(b(dur) / 4)) + 1
    tr = s.part('trem', 44, 74, 40, 55); pz = s.part('pizz', 45, 104, 78, 45); ba = s.part('bass', 33, 104, 60, 10); cl = s.part('clar', 71, 92, 56, 45); bn = s.part('bassoon', 70, 90, 70, 40); st = s.part('strings', 48, 84, 64, 65); br = s.part('brass', 61, 88, 52, 35); mr = s.part('marimba', 12, 84, 90, 45); dr = s.drums(KIT_ROOM, 104, 24); do = s.drums(KIT_ORCH, 92, 45)
    why, nest, up, cut, hang, race, fix, again, end = [X(k) for k in ('why', 'nest', 'up', 'cut', 'hang', 'race', 'fix', 'again', 'end')]
    R = [38, 38, 34, 33]; C = [[62, 65, 69], [62, 65, 69], [62, 65, 70], [61, 64, 69]]; buzz = [74, 73, 74, 75, 74, 73, 72, 73]
    lick = [(0, .5, 62), (.5, .5, 65), (1, .5, 64), (1.5, .5, 63), (2, .75, 62), (3, .5, 57), (3.5, .5, 61)]
    for k in range(-1, N):
        q = k * 4; i = k % 4; sneaky = q < up - 1; wide = why - 1 <= q < nest - 1; fly = up - 1 <= q < cut - .5; off = cut - .5 <= q < race - .5; rc = race - .5 <= q < fix - .5; quiet = fix - .5 <= q < again - .5; full = again - .5 <= q < end - .5; fin = q >= end - .5
        if wide:
            mr.n(q, .5, C[i][0] + 12, 74); mr.n(q + 1, .5, C[i][1] + 12, 66); mr.n(q + 2, .5, C[i][2] + 12, 70); mr.n(q + 3, .5, C[i][1] + 12, 62); st.chord(q, 4, C[i], 48); pz.n(q, .4, R[i], 78); pz.n(q + 2, .4, R[i] + 7, 70); continue
        if sneaky or fin:
            for x, l, n in lick: bn.n(q + x, l * .55, n, 86); pz.n(q + x, .3, n + 12, 74)
            [pz.n(q + x, .3, R[i], 92) for x in (0, 2)]; [dr.n(q + x, .1, RIM, 60) for x in (1, 3)]; [dr.n(q + x * .5, .1, HHC, 34 + 14 * (x % 2)) for x in range(8)]
            if fin: dr.n(q, .1, KICK, 92); dr.n(q + 2, .1, KICK, 86); [cl.n(q + x, l * .55, n + 12, 80) for x, l, n in lick]
            continue
        if off:
            u = clamp01((q - cut) / max(1, race - cut)); tr.chord(q, 4, [C[i][0] - 1 + (i > 1), C[i][1] - 1], 56 + 20 * u); [do.n(q + x, .3, TOMH if x % 2 else TOMM, 44 + 26 * u) for x in (0, 1, 2, 3)]; bn.n(q, 3.6, 38 - i, 74); [pz.n(q + x, .2, 74 + (i % 2), 48 + 26 * u) for x in (0, .5, 1, 1.5, 2, 2.5, 3, 3.5)]; continue
        if quiet: tr.chord(q, 4, [C[i][0], C[i][2]], 58); [dr.n(q + x, .1, RIM, 54) for x in (0, 2)]; mr.n(q, .5, 74, 66); mr.n(q + 2, .5, 81, 64); continue
        v = 104 if full else 88 if rc else 80
        for x in range(8): ba.n(q + x * .5, .4, R[i] - (12 if R[i] > 45 else 0) + (12 if x in (3, 6) else 0), v - 4 * (x % 2))
        for x in range(8): dr.n(q + x * .5, .1, HHC if x % 4 != 3 else HHO, 62 + 16 * (x % 2 == 0))
        [dr.n(q + x, .2, KICK, 106) for x in ((0, 1.5, 2) if not full else (0, 1, 2, 3))]; [dr.n(q + x, .2, SNARE, 98) for x in (1, 3)]
        st.chord(q, 4, [n + 12 for n in C[i]], v * .72)
        for x in range(16 if full else 8): tr.n(q + x * (.25 if full else .5), .2, buzz[x % 8] + (12 if full and x % 8 < 4 else 0) + (0 if i < 3 else -1), v * .72)
        if full or rc: [br.n(q + x, l * .8, n + 12, v * .9) for x, l, n in lick]; [br.n(q + x, l * .8, n, v * .86) for x, l, n in lick]
    for t0 in (up, race, again): s.cue(t0, 'impact', amp=.22); dr.n(t0, 2, CRASH, 106); [dr.n(t0 - 2 + j * .25, .1, SNARE, 50 + 7 * j) for j in range(8)]
    s.cue(again, 'riser', beats=5, amp=.07); s.cue(up, 'riser', beats=3, amp=.05)
    a = np.asarray(s.render(dur, fade_out=.9)).copy()
    return a * np.interp(np.arange(len(a)) / 48000, [0, c['why'], c['up'] - .1, c['up'] + .1, c['cut'], c['cut'] + .4, c['race'] - .1, c['race'] + .1, c['fix'] - .1, c['fix'] + .1, c['again'] - .1, c['again'] + .1, c['end'] - .1, c['end'] + .1, dur], [1.75, 1.55, 1.5, 1.05, 1.05, 1.0, 1.1, 1.05, 1.05, 1.0, 1.05, 1.2, 1.2, 1.3, 1.3])[:, None]
def clamp01(x): return max(0, min(1, x))
