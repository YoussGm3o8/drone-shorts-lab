"""Surf rock for a stunt show: twangy guitar picking fast over drums and organ. Every jump gets its own drum roll and a held breath, every landing its own band hit. The number 100 gets the whole band, bus 101 gets a pile of broken chords, and the bear gets a slow slide guitar."""
from music import *
def song(dur, c):
    L100 = c['hund'] + 4.0; s = Song.fit(L100, 14, 152, key='E', minor=True); b = s.beat_at; D = s.drop_bar * 4; q = {k: b(v) for k, v in c.items()}; E = b(dur)
    gt = s.part('twang', 27, 116, 40, 58); g2 = s.part('rhythm', 27, 88, 90, 40); bs = s.part('bass', 34, 118, 62, 10); og = s.part('organ', 16, 78, 74, 40); br = s.part('horns', 61, 112, 64, 44); tp = s.part('trumpets', 56, 100, 54, 48); sr = s.part('strings', 44, 92, 64, 62); pz = s.part('pizz', 45, 96, 58, 40); tm = s.part('timpani', 47, 112, 64, 44); sl = s.part('slide', 26, 116, 56, 60); dr = s.drums(KIT_ROOM, 116, 22)
    def beat(B, v, n=4):
        for i in range(int(n * 2)): dr.n(B + i * .5, .1, RIDE if i % 2 == 0 else HHC, 70 if i % 2 == 0 else 56)
        for x in np.arange(0, n, 2): dr.n(B + x, .2, KICK, v + 4); dr.n(B + x + 1, .2, SNARE, v); dr.n(B + x + 1.5, .2, SNARE, v - 12); dr.n(B + x + .5, .2, KICK, v - 14)
    def comp(B, r, v, n=4):
        t = s.triad(r, 0); a = s.deg(r, -2)
        for i in range(int(n * 2)): bs.n(B + i * .5, .42, [a, a, a + 7, a, a + 12, a, a + 7, a + 10][i % 8], v - (0 if i % 2 == 0 else 14))
        for x in np.arange(.5, n, 1): g2.chord(B + x, .14, [p + 12 for p in t], v - 18)
        og.chord(B, n - .1, t, 60)
    def lick(B, ds, v, oc=0, st=.25):
        for i, d in enumerate(ds): gt.n(B + i * st, st * .95, s.deg(d, oc), v + (8 if i % 4 == 0 else 0) - (6 if i % 2 else 0))
    def roll(a, z, v0=44, v1=112, up=1):
        n = max(1, int((z - a) * 4))
        for i in range(n): u = i / n; dr.n(a + i * .25, .1, SNARE, int(v0 + (v1 - v0) * u)); sr.chord(a + i * .25, .24, [s.deg(4, 0) + int(12 * u * up), s.deg(0, 1) + int(12 * u * up)], int(52 + 44 * u))
        for i in range(int(z - a)): tm.n(a + i, .8, 40, int(56 + 44 * i / max(1, z - a)))
    def stab(x, r, v=110, l=.4, oc=0):
        br.chord(x, l, [p + 12 * oc for p in s.triad(r, 0)], v); tp.chord(x, l, [p + 12 * (oc + 1) for p in s.triad(r, 0)][:2], v - 6); dr.n(x, .4, KICK, 116); dr.n(x, 1.2, CRASH, 96); bs.n(x, l, s.deg(r, -2), 112); gt.chord(x, l, [p + 12 for p in s.triad(r, 0)], v - 6)
    R8 = lambda x: np.round(x * 2) / 2
    # hook: the famous fast slide up, then a held breath over the buses
    lick(0, [0] * 4 + [2] * 4, 100); stab(R8(b(.45)), 0, 104); a = R8(b(.45)) + .5; roll(a, R8(q['row']) - .25, 40, 84)
    # the row of buses: groove starts, numbers run up the neck
    B = R8(q['row']); Z = R8(q['ten']); beat(B, 96, Z - B); comp(B, 0, 96, Z - B); lick(B, [0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 7, 7, 8, 8, 9, 9, 10, 10][:int((Z - B) * 4)], 98)
    # try 1: goes up fine and comes down wrong
    up, dn = R8(b(c['ten'] + .5)), R8(b(c['ten'] + 2.85)); stab(Z, 5, 96); lick(Z, [4, 4, 5, 5, 6, 6, 7, 7][:int((up - Z) * 4)], 96); roll(up, dn, 40, 96); stab(dn, 0, 104)
    [br.n(dn + .75 + i * .5, .45, s.deg(4, -1) - i, 98 - i * 4) for i in range(5)]; [bs.n(dn + .75 + i * .5, .4, s.deg(4, -2) - i, 96) for i in range(5)]
    # why: quiet detective bit, up for the nose going up, down for the script
    a, m, z = R8(q['why']), R8(b(c['why'] + 2.5)), R8(q['ten2'])
    for i in range(int((m - a) * 2)): x = a + i * .5; pz.n(x, .3, s.deg(i, 0), 92); gt.n(x + .25, .2, s.deg(i, 0), 74); bs.n(x, .3, s.deg(0, -2), 90) if i % 2 == 0 else 0; dr.n(x, .1, HHC, 66); g2.n(x, .1, s.deg(0, 0), 70)
    for i in range(int((z - m) * 2)): x = m + i * .5; pz.n(x, .3, s.deg([7, 4, 5, 2, 4, 2, 0, 1][i % 8], 0), 94); bs.n(x, .3, s.deg(0, -2), 92) if i % 2 == 0 else 0; dr.n(x, .1, HHC, 70); dr.n(x, .1, RIM, 78) if i % 4 == 2 else 0
    og.chord(m, z - m, s.triad(5, 0), 56)
    # try 2
    up, dn = R8(b(c['ten2'] + .2)), R8(b(c['ten2'] + 1.7)); roll(up, dn, 46, 104); stab(dn, 2, 112, .4, 0); lick(dn + .5, [4, 5, 6, 7], 104)
    # forty: full band, theme one
    TH = [[(0, .7, 4), (.75, .2, 4), (1, .45, 7), (1.5, .45, 9), (2, .95, 8), (3, .45, 7), (3.5, .45, 6)], [(0, 1.4, 7), (1.5, .45, 4), (2, .45, 5), (2.5, .45, 6), (3, .9, 4)], [(0, .7, 4), (.75, .2, 4), (1, .45, 7), (1.5, .45, 9), (2, .95, 11), (3, .45, 9), (3.5, .45, 8)], [(0, 1.9, 9), (2, .45, 7), (2.5, .45, 8), (3, .9, 9)]]
    def theme(B, k, v, full=0, z=1e9):
        for x, l, d in TH[k % 4]:
            if B + x >= z - .05: continue
            n = max(1, int(l / .24)); [gt.n(B + x + i * .25, .24, s.deg(d, 0), v - (0 if i == 0 else 10)) for i in range(n)]
            if full: tp.n(B + x, l, s.deg(d, 0), v - 4); br.chord(B + x, l, [s.deg(d - 3, 0), s.deg(d - 5, 0)], v - 8)
    B = R8(q['forty']); Z = R8(q['hund']); dn = R8(b(c['forty'] + 2.3)); n = dn - B; beat(B, 102, n); comp(B, 2, 100, n); theme(B, 0, 106, 0, dn); theme(B + 4, 1, 106, 0, dn); stab(dn, 6, 112); lick(dn + .5, [6, 7, 8, 9, 10, 11][:max(0, int((Z - dn - .5) * 4))], 108)
    # one hundred: everything stops but the roll, and the roll goes up with the number
    up = R8(b(c['hund'] + .75)); beat(Z, 108, up - Z); lick(Z, [0, 0, 2, 2, 4, 4, 7, 7, 9, 9][:int((up - Z) * 4)], 110); dr.n(up, 1.5, CRASH, 90); roll(up, D, 34, 122)
    n = int(D - up)
    for i in range(n * 2): u = i / (n * 2); pz.n(up + i * .5, .3, s.deg(int(14 * u), 0), int(70 + 34 * u)); br.n(up + i * .5, .5, s.deg(int(7 * u), -1), int(50 + 50 * u))
    # landed: whole band, major
    Z = np.round(q['big']); crash = R8(b(c['big'] + 2.5)); stab(D, 2, 122, 1.0, 0); dr.n(D, 2, CRASH, 120)
    x = D; k = 0
    while x < crash - .1: n = min(4, crash - x); beat(x, 110, n); comp(x, [2, 5, 6, 3][k % 4], 106, n); theme(x, k, 112, 1, crash); x += 4; k += 1
    # bus 101
    dr.n(crash, 2, CRASH, 118); tm.n(crash, 1.2, 40, 120); [bs.n(crash, .5, p, 110) for p in (s.deg(0, -2), s.deg(0, -2) + 1)]
    for i, w in enumerate((.0, .5, 1, 1.5, 2, 2.75, 3.25)): br.chord(crash + w, .3, [s.deg(4, 0) - i * 2, s.deg(4, 0) - i * 2 + 1, s.deg(4, 0) - i * 2 + 6], 104 - i * 6); dr.n(crash + w + .25, .2, [TOMH, TOMM, TOML][i % 3], 96 - i * 5)
    # the bear
    e = R8(q['end'])
    for x, l, d in ((0, .9, 4), (1, .45, 5), (1.5, .9, 4), (2.5, .45, 2), (3, 1.2, 0)): sl.n(e + x, l, s.deg(d, 0), 112)
    og.chord(e, 3, s.triad(0, 0), 62); [bs.n(e + x, .5, s.deg(d, -2), 96) for x, d in ((0, 0), (1.5, 4), (3, 0))]
    f = R8(b(c['end'] + 1.9)); f = max(f, e + 4); stab(f, 0, 108, .3); lick(f + .5, [0], 100)
    for p in s.parts: p.notes = [z for z in p.notes if z[0] >= 0 and z[0] < E]
    s.cue(D, 'impact', amp=.12); a = np.asarray(s.render(dur, fade_out=.5))
    return a * np.interp(np.arange(len(a)) / 48000, [0, c['why'], c['why'] + .1, c['ten2'], c['ten2'] + .2, c['forty'], c['hund'] + .8, L100 - .1, L100, c['big'] + 2.5, c['end'], c['end'] + .1, dur], [1.1, 1, 1.35, 1.35, 1.05, 1.05, .8, 1.1, 1.2, 1.15, 1, 1.4, 1.4])[:, None]
