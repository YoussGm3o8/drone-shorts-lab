"""The balancing broom: a tiptoeing minor tune for pizzicato, bassoon and celesta that keeps nearly tripping, a wind-up on a wood block for the four falling sticks, then a full witchy polka for the ride."""
from music import *
HM = [0, 2, 3, 5, 7, 8, 11]                               # harmonic minor, so the dominant bites
def song(dur, c):
    s = Song.fit(c['ride'], 14, 132, key='D', minor=True); b = s.beat_at; D = s.drop_bar * 4; how, bread, spoon, pen, why, end = [b(c[k]) for k in ('how', 'bread', 'spoon', 'pencil', 'why', 'end')]; fall = b(c['pencil'] + 2.05)
    dg = lambda d, o=0: s.deg(d, o, HM)
    pz = s.part('pizz', 45, 104, 50, 40); bn = s.part('bassoon', 70, 104, 78, 36); ce = s.part('celesta', 8, 88, 88, 64); mb = s.part('xylo', 13, 84, 40, 40); st = s.part('strings', 48, 96, 60, 64); ac = s.part('accordion', 21, 84, 90, 40); tu = s.part('tuba', 58, 108, 58, 24); vl = s.part('violin', 40, 100, 44, 50); cl = s.part('clarinet', 71, 92, 74, 46); ch = s.part('choir', 52, 78, 64, 80); dr = s.drums(KIT_ROOM, 96, 26)
    P = [0, 0, 3, 4]; T = [[(0, .5, 4), (.5, .5, 3), (1, .5, 4), (1.5, .5, 5), (2, 1, 4), (3, .5, 2)], [(0, .5, 4), (.5, .5, 3), (1, .5, 4), (1.5, .5, 7), (2, 1.5, 4)], [(0, .5, 3), (.5, .5, 2), (1, .5, 3), (1.5, .5, 5), (2, 1, 3), (3, .5, 7)], [(0, .5, 6), (.5, .5, 4), (1, .5, 6), (1.5, .5, 8), (2, 1.5, 6)]]
    q = 0
    while q < fall - .3:                                  # tiptoe
        k = int(q // 4); r = P[k % 4]; hot = q >= bread - 2
        for x in range(4):
            if q + x > fall - .3: break
            pz.n(q + x, .25, dg(r + (0 if x % 2 == 0 else 4), -1), 96 if x % 2 == 0 else 80)
            if hot: pz.chord(q + x + .5, .2, [dg(r + d, 0) for d in (0, 2, 4)], 60); dr.n(q + x + .5, .1, RIM, 58)
            elif x == 3: dr.n(q + x, .1, RIM, 60)
        for x, l, n in T[k % 4]:
            if q + x < fall - .3 and q + x >= .9:
                bn.n(q + x, l * .7, dg(n, -1), 96)
                if hot: ce.n(q + x, l, dg(n, 1), 72)
        q += 4
    for i in range(7): mb.n(fall + i * .16, .15, dg(9 - i, 0), 96 - i * 4)     # the pencil goes
    tu.n(fall + 1.5, 1.2, dg(0, -2), 92)
    x = np.ceil(why); n = 0                               # four sticks: tick tock, holding its breath
    while x < D - 3:
        dr.n(x, .1, 76, 66 + n); dr.n(x + .5, .1, 77, 48 + n); pz.n(x, .25, dg([0, 4, 5, 4][n % 4], -1), 70 + n * 2)
        if n % 4 == 0: st.chord(x, 3.9, [dg([0, 5, 3, 4][(n // 4) % 4] + d, -1) for d in (0, 2, 4)], 48 + n * 2)
        x += 1; n += 1
    for i in range(6): cl.n(D - 1.5 + i * .25, .25, dg(i + 2, 0), 78 + i * 6); vl.n(D - 1.5 + i * .25, .25, dg(i + 2, 1), 70 + i * 7)
    q = D
    while q < b(dur):                                     # the ride: a fast oom-pah
        k = int((q - D) // 4); r = P[k % 4]; late = q >= end + 2.5
        st.chord(q, 3.9, [dg(r + d, o) for d in (0, 2, 4) for o in (-1, 0)], 84); ch.chord(q, 3.9, [dg(r + d, 0) for d in (0, 2, 4)], 84)
        for x in range(4):
            tu.n(q + x, .4, dg(r + (0 if x % 2 == 0 else 4), -2 if x % 2 == 0 else -3), 112); ac.chord(q + x + .5, .28, [dg(r + d, 0) for d in (0, 2, 4)], 92)
            if not late: dr.n(q + x, .2, KICK, 104); dr.n(q + x + .5, .15, SNARE, 78); dr.n(q + x + .5, .1, TAMB, 60)
        for x, l, n in T[k % 4]: vl.n(q + x, l * .9, dg(n, 1), 104); cl.n(q + x, l * .85, dg(n, 0), 98); mb.n(q + x, .2, dg(n, 1), 74)
        if k % 4 == 3:
            for i in range(4): cl.n(q + 3 + i * .25, .24, dg(4 + i, 1), 96)
        q += 4
    dr.n(D, 3, CRASH, 106); s.cue(D, 'riser', beats=4, amp=.09); dr.n(np.round(end), 2, CRASH, 92); a = np.asarray(s.render(dur, fade_out=1.0))
    return a * np.interp(np.arange(len(a)) / 48000, [0, c['how'], c['bread'], c['pencil'], c['why'], c['ride'] - .3, c['ride'], c['end'], dur], [1.0, .95, 1.1, 1.0, 1.15, 1.25, .95, .95, .9])[:, None]
