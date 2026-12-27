"""A sea shanty for a boat that will not go over: concertina, fiddle and bodhran while it sits on its pin, one more voice and a step up every time the river gets faster, brass and timpani when the river is stronger, a stop at the edge with only a slide and a held violin, then the same shanty on a lonely tuba and ukulele in the pool."""
from music import *
def song(dur, c):
    s = Song.fit(c['lose'], 9, 122, key='D', minor=True); b = s.beat_at; D = s.drop_bar * 4; q = {k: b(v) for k, v in c.items()}; E = b(dur); T = 1/3; R3 = lambda x: np.ceil(x * 3 - 1e-6) / 3; R1 = lambda x: np.round(x)
    ac = s.part('concertina', 21, 104, 74, 36); fd = s.part('fiddle', 110, 104, 46, 46); wh = s.part('whistle', 78, 78, 84, 54); bs = s.part('bass', 32, 120, 62, 14); uk = s.part('uke', 24, 104, 92, 24); hn = s.part('horns', 60, 112, 56, 54); tb = s.part('low brass', 57, 112, 70, 46); sr = s.part('strings', 48, 94, 64, 60); cy = s.part('cellos', 42, 108, 50, 40); tu = s.part('tuba', 58, 120, 62, 34); vn = s.part('one violin', 44, 84, 50, 60); tm = s.part('timpani', 47, 114, 64, 40); ch = s.part('voices', 52, 84, 64, 66); dr = s.drums(KIT_ROOM, 116, 24)
    # the tune, two bars of four jigs, (start, length, degree) in thirds of a beat
    TN = [[(0, 2, 0), (2, 1, 1), (3, 2, 2), (5, 1, 4), (6, 2, 4), (8, 1, 3), (9, 2, 2), (11, 1, 1)], [(0, 2, 2), (2, 1, 1), (3, 2, 0), (5, 1, -1), (6, 3, 0), (9, 1, 0), (10, 1, 1), (11, 1, 2)], [(0, 2, 4), (2, 1, 4), (3, 2, 5), (5, 1, 6), (6, 2, 7), (8, 1, 6), (9, 2, 5), (11, 1, 4)], [(0, 2, 3), (2, 1, 2), (3, 2, 1), (5, 1, 4), (6, 5, 0)]]; CH = [0, 6, 0, 4]
    def tune(p, B, k, v, oc=0, up=0, z=1e9):
        for x, l, d in TN[k % 4]:
            if B + x * T < z - .05: p.n(B + x * T, l * T * .92, s.deg(d, oc) + up, v)
    def boom(B, r, v, n=4, up=0, z=1e9):
        a = s.deg(r, -2) + up; t = [p + up for p in s.triad(r, 0)]
        for x in range(n):
            if B + x > z - .05: return
            bs.n(B + x, .55, a if x % 2 == 0 else a + 7, v); uk.chord(B + x + 2 * T, .25, [p + 12 for p in t], v - 20)
    def bodhran(B, v, n=4, full=0, z=1e9):
        for x in range(n):
            for i in range(3):
                if B + x + i * T < z - .05: dr.n(B + x + i * T, .1, (TOML if x % 2 == 0 else TOMM) if i == 0 else (CONGA_L if i == 1 else CONGA_H), v - (0 if i == 0 else 30 if i == 1 else 14)); dr.n(B + x + i * T, .1, SHAKER, v - 42)
            if full and B + x < z: dr.n(B + x, .1, KICK, v); dr.n(B + x + (2 * T if x % 2 else 0), .1, SNARE if x % 2 else TAMB, v - 14)
    # hook: strings run down the falls, the splash
    sp = b(c['hook'] + 2.6); n = 0; x = 0
    sr.chord(0, .9, s.triad(0, 0), 96); dr.n(0, .5, CRASH, 74); cy.n(0, 1.2, s.deg(0, -2), 104)
    xs = np.arange(1.0, R3(sp) - .1, T / 2); [fd.n(x, T * .5, s.deg(14 - int(17 * i / len(xs)), 0), 92 + int(16 * i / len(xs))) for i, x in enumerate(xs)]; [sr.n(x, T * .5, s.deg(14 - int(17 * i / len(xs)), -1), 88 + int(16 * i / len(xs))) for i, x in enumerate(xs)]
    for x in np.arange(0, R3(sp) - .1, 1): cy.n(x, .8, s.deg(0, -2), 96); dr.n(x, .1, TOML, 92); dr.n(x + 2 * T, .1, TOMM, 70)
    x = R3(sp); dr.n(x, 1, CRASH, 112); dr.n(x, .3, KICK, 118); tm.n(x, 1, s.deg(0, -2), 110)
    # hold: concertina and bodhran walk in, not a care
    h = R1(q['hold']); m = [h, h + 4]; Z = q['pin']; x = h; k = 0
    while x < D - .1:
        up = 0 if x < q['rise'] - .5 else (2 if x < q['full'] - .5 else 4); lv = 0 if x < q['pin'] - .5 else 1 if x < q['rise'] - .5 else 2 if x < q['full'] - .5 else 3
        boom(x, CH[k % 4], [100, 100, 106, 110][lv], z=D, up=up); bodhran(x, [84, 88, 98, 106][lv], full=lv >= 2, z=D); tune(ac, x, k, [100, 82, 96, 102][lv], 0, up, D)
        if lv == 1: tune(wh, x, k, 96, 1, up, D)
        if lv >= 2: tune(fd, x, k, 102, 1, up, D); cy.n(x, 2, s.deg(CH[k % 4], -2) + up, 100); cy.n(x + 2, 1.9, s.deg(CH[k % 4], -2) + up, 104)
        if lv == 3: hn.chord(x, 1.8, [p + up for p in s.triad(CH[k % 4], 0)], 98); hn.chord(x + 2, 1.8, [p + up for p in s.triad(CH[k % 4], 0)], 106); [sr.n(x + i * T / 2, T * .5, s.deg([0, 2, 4, 7, 4, 2][i % 6], 0) + up, 88 + i // 2) for i in range(24) if x + i * T / 2 < D - .05]; [tm.n(x + y, .4, s.deg(0, -2) + up, 96) for y in (0, 1, 2, 2 + T, 2 + 2 * T, 3) if x + y < D - .05]
        x += 4; k += 1
    for i in range(6): dr.n(D - 1 + i / 6, .1, SNARE, 74 + i * 8)
    # lose: the river is stronger, everybody, up to the edge
    lip = R3(b(c['lose'] + 2.05)); fall = b(c['lose'] + 3.98); u = 5; x = D; k = 2; dr.n(D, 1, CRASH, 116)
    while x < lip - .1:
        boom(x, CH[k % 4], 116, z=lip, up=u); bodhran(x, 112, full=1, z=lip); tune(fd, x, k, 114, 1, u, lip); tune(ac, x, k, 112, 0, u, lip); tune(ch, x, k, 104, 0, u, lip)
        for y in range(4):
            if x + y < lip - .05: hn.chord(x + y, .8, [p + u for p in s.triad(CH[k % 4], 0)], 114); tb.n(x + y, .8, s.deg(CH[k % 4], -2) + u, 116); tm.n(x + y, .5, s.deg(CH[k % 4], -2) + u, 108); cy.n(x + y, .8, s.deg(CH[k % 4], -2) + u, 112)
        x += 4; k += 1
    sr.chord(lip, .5, [p + u for p in s.triad(0, 0)], 116); hn.chord(lip, .5, [p + u for p in s.triad(0, 0)], 116); dr.n(lip, 1, CRASH, 100); tm.n(lip, .5, s.deg(0, -2) + u, 112)
    y0 = lip + .6; N = max(3, int((fall - y0) * 6)); [vn.n(y0 + i / 6, .18, s.deg(14, 0) + u - int(24 * i / N), 98) for i in range(N)]; [wh.n(y0 + i / 6, .18, s.deg(14, 0) + u - int(24 * i / N), 84) for i in range(N)]
    x = R3(fall); dr.n(x, 1.4, CRASH, 124); dr.n(x, .4, KICK, 124); tm.n(x, 1.4, s.deg(0, -2), 120); tb.chord(x, .9, [s.deg(0, -2), s.deg(0, -2) + 1, s.deg(4, -2)], 118); dr.n(x, .3, TOML, 118)
    # end: the shanty again, tuba and uke, still going
    x = R1(q['end']); k = 0
    while x < E - 2.2:
        tune(tu, x, k, 116, -2); [uk.chord(x + y + 2 * T, .25, [p + 12 for p in s.triad(CH[k % 4], 0)], 92) for y in range(4) if x + y < E - 1.4]; [dr.n(x + y, .1, TAMB if y % 2 else TOML, 74) for y in range(4) if x + y < E - 1.2]; tune(wh, x, k, 84, 1); x += 4; k += 1
    z = E - 1.0; [ac.chord(z + o, l, s.triad(0, 0), 100) for o, l in ((0, .25), (T * 2, .7))]; tu.n(z + T * 2, .7, s.deg(0, -2), 116); dr.n(z + 2 * T, .3, KICK, 104); dr.n(z, .1, TAMB, 90)
    return s.render(dur, fade_out=.35)
