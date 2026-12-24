# E minor chase at 132, the floor drops out while it comes down, lands on E major
from music import *
def song(dur, c):
    s = Song.fit(c['down'], 9, 126, key='E', minor=True)
    B = s.part('bass', 38, 100, 60, 10); L = s.part('lead', 81, 66, 72, 40); P = s.part('pad', 89, 70, 40, 70); A = s.part('arp', 4, 74, 90, 45); H = s.part('strings', 48, 74, 54, 80); D = s.drums(KIT_POWER, 112, 18)
    prog = [0, 0, 5, 5, 3, 3, 0, 4, 0]; db = s.beat_at(c['down']); tb = s.beat_at(c['touch'] + 1.9)
    for b in range(9):
        r = prog[b]
        for i in range(8): B.n(b * 4 + i * .5, .42, s.deg(r, -2), 112 if i % 4 == 0 else 92)
        for i, d in enumerate([0, 2, 4, 7, 4, 2, 4, 9] if b % 2 == 0 else [0, 4, 7, 9, 7, 4, 2, 4]): A.n(b * 4 + i * .5, .45, s.deg(r + d, 0), 74 + 14 * (i % 2 == 0))
        for i in range(4): D.n(b * 4 + i, .2, 36, 112); D.n(b * 4 + i + .5, .2, 42, 74)
        D.n(b * 4 + 1, .2, 38, 104); D.n(b * 4 + 3, .2, 38, 106)
        if b >= 3: L.n(b * 4, 1.4, s.deg(r + 4, 1), 88); L.n(b * 4 + 1.5, .9, s.deg(r + 3, 1), 80); L.n(b * 4 + 2.5, 1.3, s.deg(r + 2, 1), 84)
    s.cue(db - 2, 'riser', beats=2, amp=.1); s.cue(0, 'impact', amp=.4)
    # coming down: held strings and a clock
    n = int(np.ceil((tb - db) / 4)) + 1
    for i in range(n):
        x = db + i * 4
        if x >= tb - .5: break
        d = min(4, tb - x); H.chord(x, d, [s.deg(v, 0) for v in ([0, 2, 4], [5, 7, 9], [3, 5, 7], [4, 6, 8])[i % 4]], 62 + i * 9); B.n(x, d, s.deg([0, 5, 3, 4][i % 4], -2), 78)
    x = db
    while x < tb - .3: D.n(x, .1, 37, 58 + 34 * (x - db) / (tb - db)); x += .5 if x > db + (tb - db) * .6 else 1
    s.cue(tb - 3, 'riser', beats=3, amp=.12); s.cue(tb, 'impact', amp=.6)
    # parked: E major, half time and relaxed
    M = [[52, 56, 59, 64], [57, 61, 64, 69], [52, 56, 59, 66], [59, 63, 66, 71]]; end = s.beat_at(dur); b = 0
    while tb + b * 4 < end:
        x = tb + b * 4; m = M[b % 4]; P.chord(x, 4, [v + 0 for v in m], 80); H.chord(x, 4, [v + 12 for v in m[:3]], 60); B.n(x, 1.4, m[0] - 24, 108); B.n(x + 1.5, .5, m[0] - 24, 92); B.n(x + 2.5, 1.2, m[0] - 12, 90)
        for i, v in enumerate([m[2], m[3], m[1] + 12, m[3], m[2] + 12, m[1] + 12, m[3], m[2]]): A.n(x + i * .5, .5, v + 12, 80)
        for i in (0, 1.5, 2): D.n(x + i, .2, 36, 108)
        D.n(x + 1, .2, 38, 100); D.n(x + 3, .2, 38, 104)
        for i in range(8): D.n(x + i * .5, .1, 42, 66 + 14 * (i % 2))
        b += 1
    a = np.asarray(s.render(dur, fade_out=1.0)); return a * np.interp(np.arange(len(a)) / 48000, [0, c['down'] - .1, c['down'] + .3, c['touch'], c['touch'] + 2], [1, 1, .62, .72, 1])[:, None]
