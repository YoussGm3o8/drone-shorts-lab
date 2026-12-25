"""Surf rock by the pool. Tom rolls into every fall, silence at the thuds, the whole band when it finally lands in the water."""
from music import *
def song(dur, c):
    s = Song.fit(c['fix'], 14, 164, key='E', minor=True); b = s.beat_at; N = int(np.ceil(b(dur) / 4)) + 1; X = lambda k: b(c[k])
    g1 = s.part('surf', 27, 98, 74, 62); g2 = s.part('crunch', 29, 66, 40, 30); ba = s.part('bass', 34, 108, 62, 8); og = s.part('organ', 16, 62, 96, 45); br = s.part('brass', 61, 88, 58, 35); st = s.part('strings', 48, 60, 64, 70); dr = s.drums(KIT_ROOM, 106, 26)
    R = [40, 40, 45, 40, 43, 41, 40, 47]; CH = [[52, 59, 64], [52, 59, 64], [57, 60, 64], [52, 59, 64], [55, 59, 62], [53, 57, 60], [52, 59, 64], [59, 63, 66]]
    T = [[0, 0, 3, 5, 7, 5, 3, 0], [0, 0, 3, 5, 7, 8, 7, 5], [5, 5, 8, 10, 12, 10, 8, 5], [7, 7, 5, 3, 0, 3, 5, 7], [3, 3, 7, 10, 12, 10, 7, 3], [1, 1, 5, 8, 12, 8, 5, 1], [0, 3, 5, 7, 12, 7, 5, 3], [11, 11, 8, 11, 14, 11, 8, 7]]
    goal, stall, fall, t1, why, t2, fix, t3, slow, end = [X(k) for k in ('goal', 'stall', 'fall', 'try1', 'why', 'try2', 'fix', 'try3', 'slow', 'end')]; h1, h2, h3 = b(c['try1'] + 3.5), b(c['try2'] + 1.6), b(c['try3'] + 1.62)
    drop = b(c['stall'] + 1.25)
    for k in range(-1, N):
        q = k * 4; i = k % 8
        for x in range(8):
            y = q + x * .5
            if y < 0: continue
            hushed = drop <= y < fall or h1 <= y < why or h2 - .25 <= y < fix - .4 or h3 - .3 <= y < h3 + .8
            if hushed: continue
            soft = y < goal or goal <= y < stall; roll = t1 <= y < h1 or t2 <= y < h2 or t3 <= y < h3; full = fix - .4 <= y < t3 or y >= h3 + .8; mid = why <= y < t2
            v = 104 if full else 84 if mid else 72 if soft else 88
            if roll:
                hit = h1 if y < h1 else h2 if y < h2 else h3; st0 = t1 if y < h1 else t2 if y < h2 else t3; u = (y - st0) / (hit - st0); [dr.n(y + j * .25, .12, TOMM if (x + j) % 4 else TOMH, 50 + 55 * u) for j in (0, 1)]; ba.n(y, .45, 40, 70 + 30 * u); g2.n(y, .4, 52 + int(12 * u), 40 + 40 * u); continue
            ba.n(y, .45, R[i] + (7 if x in (5, 6) else 0), v)
            if x in (2, 5) or full and x == 7: g2.chord(y, .3, CH[i], v * .85, strum=.015)
            if not mid:
                for j in (0, .25): g1.n(y + j, .24, 64 + T[i][x] + (0 if not full else 0), v + (6 if j == 0 else -8))
            elif x % 4 == 0: og.chord(y, 1.8, [n + 12 for n in CH[i]], 66)
            if full: br.n(y, .4, 64 + T[i][x] - (0 if x % 2 else 12), 80); 
            if full and x == 0: og.chord(y, 3.8, [n + 12 for n in CH[i]], 70)
            dr.n(y, .1, HHC if not full else 51, 58 + 14 * (x % 2 == 0)); 
            if x in (0, 5): dr.n(y, .2, KICK, v + 4)
            if x in (2, 6): dr.n(y, .2, SNARE, v)
            if x == 3: dr.n(y, .2, SNARE, v - 14)
    # the plane hangs: one held chord sliding down
    for j in range(int((fall - drop) * 2)): dr.n(drop + j * .5, .1, RIM, 40)
    st.chord(drop, max(1, fall - drop), [64, 67, 70, 73], 66); g1.n(drop, 3, 40, 100); s.cue(drop, 'impact', amp=.12)
    for h, e in ((h1, why), (h2, fix)): g1.n(h + .5, 2.5, 40, 86); g1.n(h + .5, 2.5, 46, 70); [dr.n(h + 1.5 + j, .1, RIM, 46) for j in range(int(max(0, e - h - 2.5)))]
    s.cue(h3 + .8, 'riser', beats=2.5, amp=.05); [dr.n(h3 + .8, 2, CRASH, 112), dr.n(fix - .02, 2, CRASH, 104), dr.n(end, 2, CRASH, 100)]
    a = np.asarray(s.render(dur, fade_out=1.0)).copy()
    return a * np.interp(np.arange(len(a)) / 48000, [0, c['goal'], c['stall'], c['fall'], c['try1'], c['why'], c['try2'], c['fix'], c['try3'], c['try3'] + 1.8, c['end'], dur], [1.0, .85, .95, .95, .9, .85, .9, 1.1, 1.0, 1.2, 1.1, 1.05])[:, None]
