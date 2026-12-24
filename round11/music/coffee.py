"""Paris pavement cafe swing: two acoustic guitars chop la pompe, accordion and clarinet trade the tune. The band holds its breath while each cup falls, and comes back in when it has landed."""
from music import *
def song(dur, c):
    s = Song.fit(c['drop'], 5, 184, key='G', minor=True); b = s.beat_at; N = int(np.ceil(b(dur) / 4)) + 1; E = int(round(b(c['end']) / 4)); L = int(round(b(c['land']) / 4))
    HM = [0, 2, 3, 5, 7, 8, 11]; dg = lambda n, o=0: s.deg(n, o, HM)
    g1 = s.part('gtrL', 25, 104, 36, 18); g2 = s.part('gtrR', 26, 92, 92, 18); bs = s.part('bass', 32, 118, 64, 10); ac = s.part('accordion', 21, 104, 54, 34, 14); cl = s.part('clarinet', 71, 100, 84, 40); vn = s.part('violin', 40, 74, 22, 50); br = s.part('trombone', 57, 88, 70, 30); dr = s.drums(KIT_ROOM, 92, 22)
    # quiet windows: from each release until the cup has landed
    Q = [(b(c['drop'] + 1.5), b(c['drop'] + 1.5 + 1.41 / .55)), (b(c['low'] + 1.7), b(c['low'] + 1.7 + .51 / .4))]; quiet = lambda q: any(a - .3 <= q < z - .05 for a, z in Q)
    P = [0, 0, 3, 3, 4, 4, 0, 0]; sw = .16; S = lambda x: x + (sw if abs(x % 1 - .5) < .01 else 0)
    T1 = [[(0, .5, 4), (.5, .4, 5), (1, .5, 4), (1.5, .4, 2), (2, .9, 0), (3, .5, 1), (3.5, .4, 2)], [(0, 1.4, 4), (2, .5, 6), (2.5, .4, 7), (3, .9, 9)], [(0, .5, 8), (.5, .4, 7), (1, .5, 5), (1.5, .4, 3), (2, .9, 5), (3, .5, 7), (3.5, .4, 8)], [(0, 1.4, 7), (2, .5, 5), (2.5, .4, 4), (3, .9, 3)], [(0, .5, 4), (.5, .4, 6), (1, .5, 8), (1.5, .4, 10), (2, .9, 11), (3, .5, 10), (3.5, .4, 8)], [(0, .9, 6), (1, .9, 8), (2, .9, 4), (3, .9, 6)], [(0, 1.8, 7), (2, .5, 4), (2.5, .4, 5), (3, .5, 4), (3.5, .4, 2)], [(0, 1.8, 0), (3, .5, 4), (3.5, .4, 4)]]
    for k in range(N):
        q = k * 4; r = P[k % 8]; v = s.voice(r, 60, True, HM) if r != 4 else s.voice(r, 60, True, HM)
        for i in range(4):
            x = q + i
            if quiet(x): continue
            g1.chord(x, .16 if i % 2 else .26, v, 96 if i % 2 else 74); g2.chord(x + .01, .13 if i % 2 else .22, [n + 12 for n in v[:3]], 80 if i % 2 else 58)
            if i % 2 == 0: bs.n(x, .85, dg(r if i == 0 else r + 4, -2), 112)
            elif k % 4 == 3: bs.n(x, .7, dg(r + (2 if i == 1 else 6), -2), 92)
            dr.n(x, .1, HHC if i % 2 else KICK, 74 if i % 2 else 62); i % 2 and dr.n(x, .1, RIM, 52)
        lead = cl if (k // 4) % 2 else ac
        for x, l, n in T1[k % 8]:
            if quiet(q + x): continue
            lead.n(S(q + x), l, dg(n, 0 if lead is cl else 0), 100)
            if k >= L and lead is ac: vn.n(S(q + x), l, dg(n + 2, 0), 84)
            if k >= L and lead is cl: ac.n(S(q + x), l, dg(n - 2, 0), 70)
    for a, z in Q:   # a held violin tremble that slides down with the cup, then a trombone "wah"
        m = 14; st = (z - a) / m
        for i in range(m): vn.n(a + i * st, st * 1.05, dg(9, 1) - i, 58 + 2 * i)
        br.n(z + .5, .7, dg(1, -1), 88); br.n(z + 1.25, 1.5, dg(0, -1), 92)
    dr.n(L * 4, 1.5, CRASH, 80); dr.n(E * 4, 1.5, CRASH, 78)
    return s.render(dur, fade_out=1.0)
