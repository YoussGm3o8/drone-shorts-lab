"""Gym disco: a four on the floor workout that only really starts when the plane does. Thin and dry in the car shot, a hush in the slow motion, a tape stop when the brakes go on, one bell at the end."""
from music import *
def song(dur, c):
    s = Song.fit(c['go'] + .7, 4, 128, key='A', minor=True); b = s.beat_at; N = int(np.ceil(b(dur) / 4)) + 1
    ba = s.part('synthbass', 38, 112, 62, 6); st = s.part('strings', 48, 84, 74, 44); gt = s.part('guitar', 28, 82, 40, 14); br = s.part('brass', 61, 92, 56, 34); cl = s.part('clav', 7, 66, 90, 12); pn = s.part('piano', 1, 78, 50, 40); dr = s.drums(KIT_ELECTRONIC, 108, 16)
    R = [45, 45, 41, 43, 45, 45, 50, 40]; CH = [[60, 64, 69], [60, 64, 67], [60, 65, 69], [59, 62, 67], [60, 64, 69], [60, 64, 67], [62, 65, 69], [59, 64, 68]]
    car, go, why, mark, brake, end = [b(c[k]) for k in ('car', 'go', 'why', 'mark', 'brake', 'end')]; run = go + b(.7) - b(0); off = b(c['brake'] + 3.4)
    for k in range(int(np.floor(b(0) / 4)), N):
        q = k * 4; i = k % 8
        for x in range(8):
            y = q + x * .5
            if y < b(0) or y >= off - 1.2 or y >= b(dur) - .3: continue
            hook = y < car; thin = car <= y < go; full = run <= y < why or mark <= y < brake; slow = why <= y < mark; bad = y >= brake
            if slow:
                if x in (0, 5): ba.n(y, 1.2, R[i], 74)
                if x % 2 == 0: pn.n(y, .9, CH[i][(x // 2) % 3] + 12, 58)
                continue
            if go <= y < run: 
                dr.n(y, .1, SNARE, 50 + 9 * x); continue
            ba.n(y, .22, R[i] + (12 if x % 2 else 0), 100 if full else 78 if not thin else 60)
            if x % 2 == 0 and not thin: dr.n(y, .2, KICK, 112 if full else 88)
            if x % 2 == 1: dr.n(y, .2, HHO if full else HHC, 84 if full else 56)
            if x in (2, 6) and not thin: dr.n(y, .2, CLAP, 100 if full else 78)
            if full or hook: [gt.chord(y + d, .1, CH[i], 82 if full else 60) for d in (0, .25)]
            if full and x in (0, 3): st.n(y, 1.4 if x else .7, CH[i][2] + 12 + (3 if x else 0), 92); 
            if full and x in (0, 3, 6): br.chord(y, .28, [p + 0 for p in CH[i]], 92)
            if thin and x in (1, 4, 6): cl.n(y, .15, CH[i][x % 3], 66)
            if bad and x % 2 == 0: st.chord(y, .5, [57 + int((y - brake) / 1.6), 60 + int((y - brake) / 1.6), 63 + int((y - brake) / 1.6)], min(110, 60 + 3 * (y - brake)))
    pn.chord(end, 3, [69, 76, 81], 84, strum=.05); ba.n(end, 2.5, 45, 84); s.cue(run - .5, 'reverse', beats=2, amp=.05); s.cue(run, 'impact') if False else None
    [dr.n(z, 2, CRASH, w) for z, w in ((b(0) + .02, 80), (run, 112), (mark, 96), (brake, 100))]
    a = np.asarray(s.render(dur, fade_out=1.0)).copy(); g = c['go'] + .7
    return a * np.interp(np.arange(len(a)) / 48000, [0, c['car'] - .1, c['car'] + .2, c['go'] + .5, g, c['why'] - .1, c['why'] + .3, c['mark'] - .1, c['mark'], c['brake'], c['end'], dur], [.85, .85, .62, .75, 1.25, 1.25, .7, .8, 1.25, 1.15, 1.0, .9])[:, None]
