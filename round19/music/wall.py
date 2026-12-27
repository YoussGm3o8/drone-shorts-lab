"""Cartoon spy jazz: walking bass, brushes, muted trumpet and a clarinet sneaking up to the wall. Each try climbs a step and gets a stop at the crash; the third one lands on a held chord and one click of the hi-hat. Parked is an elevator bossa. Leaving is the full big band going up the wall in half steps."""
from music import *
def song(dur, c):
    s = Song.fit(c['parked'], 13, 168, key='G', minor=True); b = s.beat_at; D = s.drop_bar * 4; q = {k: b(v) for k, v in c.items()}; E = b(dur); R1 = np.round; S2 = lambda x: np.round(x * 2) / 2
    bs = s.part('upright', 32, 126, 60, 16); tp = s.part('mute trumpet', 59, 104, 80, 34); cl = s.part('clarinet', 71, 104, 48, 34); br = s.part('brass', 61, 116, 66, 40); sx = s.part('saxes', 65, 106, 50, 34); vb = s.part('vibes', 11, 104, 88, 46); pn = s.part('piano', 0, 104, 40, 26); gt = s.part('nylon', 24, 108, 78, 28); st = s.part('strings', 48, 84, 64, 60); tu = s.part('bari sax', 67, 110, 58, 26); dr = s.drums(KIT_ROOM, 114, 22)
    sw = lambda x: np.floor(x) + (2 / 3 if x % 1 > .3 else 0)
    BL = [0, 2, 3, 4, 5, 4, 3, 1]
    RF = [(0, .9, 4), (1, .5, 7), (1.5, 1.2, 6), (3, .5, 4), (3.5, .4, 3), (4, .9, 4), (5.5, .4, 0), (6, 1.4, 1)]
    def walk(a, z, up=0, v=106):
        i = 0; x = R1(a)
        while x < z - .1: bs.n(x, .85, s.deg(BL[i % 8], -2) + up, v + (4 if i % 2 == 0 else 0)); x += 1; i += 1
    def swing(a, z, v=80, sn=0):
        x = R1(a)
        while x < z - .1:
            dr.n(x, .1, RIDE, v); 
            if x % 2 == 1: dr.n(x, .1, HHP, v + 6); dr.n(x + 2 / 3, .1, RIDE, v - 18)
            if sn: dr.n(x, .1, KICK, v + 4 if x % 2 == 0 else v - 14); (x % 2 == 1) and dr.n(x, .1, SNARE, v + 8)
            x += 1
    def lick(p, a, z, up=0, oc=0, v=100):
        x = R1(a); 
        while x < z - .3:
            for y, l, d in RF:
                if x + y < z - .15: p.n(sw(x + y), l * .9, s.deg(d, oc) + up, v)
            x += 8
    def stab(x, up=0, v=114, l=.5): br.chord(x, l, [p + up for p in s.triad(0, 0)] + [s.deg(6, 0) + up], v); tu.n(x, l, s.deg(0, -2) + up, v); dr.n(x, .6, CRASH, v - 6); dr.n(x, .3, KICK, v)
    hit = lambda sh, t: b(c[sh] + t)
    # hook: running in, crash at 1.05
    h = hit('hook', .70); n = 8; [sx.n(h - (n - i) * .33, .3, s.deg(i, -1), 92 + 3 * i) for i in range(n) if h - (n - i) * .33 > -.05]; [dr.n(h - (n - i) * .33, .1, SNARE, 66 + 6 * i) for i in range(n) if h - (n - i) * .33 > -.05]; stab(h, 0, 122, .9)
    f = hit('hook', 2.11); [cl.n(h + .9 + i * .33, .3, s.deg(9, 0) - i, 96 - i) for i in range(int((f - h - .9) / .33))]; dr.n(f, .4, TOML, 104); tu.n(f, .7, s.deg(0, -2), 104)
    # late, early, right: the same riff a step higher each time, a stop at the hit
    for k, (sh, ht, up, p) in enumerate((('late', 2.45, 0, cl), ('early', 3.18, 2, tp), ('right', 3.8, 3, tp))):
        a, z = R1(q[sh]), hit(sh, ht); w = z if sh != 'early' else hit('early', 1.9); walk(a, w, up, 104 + 4 * k); swing(a, w, 78 + 8 * k, k > 1); lick(p, a, w, up, 0, 98 + 4 * k)
        [vb.chord(sw(x + .5), .3, [y + up + 12 for y in s.triad(0, 0)], 84) for x in np.arange(a + 1, w - .6, 2)]
        if k: lick(cl if k == 1 else sx, a, w, up, 0 if k == 1 else -1, 94)
        if sh == 'late': stab(z, 0, 118)
        if sh == 'early': m = int((z - w) / .33); [cl.n(w + i * .33, .3, s.deg(8, 0) + up - i, 100) for i in range(m)]; [st.n(w + i * .33, .3, s.deg(8, 0) + up - i, 90) for i in range(m)]; stab(z, 2, 116); tu.n(z + 1, .5, s.deg(0, -2) + 2, 100)
        if sh == 'right': [st.chord(a + 2 * i, 1.9, [y + up + i for y in s.triad(0, 0)], 84 + 6 * i) for i in range(int((z - a) / 2))]
    # feet: held breath, one click
    a, t = q['feet'], hit('feet', 1.0); st.chord(a, max(1, D - a - .2), [s.deg(0, 0) + 3, s.deg(4, 0) + 3, s.deg(8, 0) + 3], 92); [bs.n(a + i, .4, s.deg(0, -2) + 3, 96) for i in range(int(t - a))]; dr.n(t, .1, RIM, 118); dr.n(t + .5, .1, RIM, 98); vb.n(t, 1.5, s.deg(4, 1) + 3, 104); vb.n(t + .5, 1.5, s.deg(7, 1) + 3, 104); [pn.n(D - 2 + i * .5, .4, s.deg([4, 5, 6, 8][i], 0), 88 + 6 * i) for i in range(4)]
    # parked: lift music
    z = q['leave']; x = D; k = 0
    while x < z - .2:
        r = [0, 3, 6, 2][k % 4]; ch = [s.deg(r, 0), s.deg(r + 2, 0), s.deg(r + 4, 0), s.deg(r + 6, 0)]
        for y in (0, 1.5, 2, 3.5):
            if x + y < z - .2: gt.chord(x + y, .5, ch, 100); bs.n(x + y, .7, s.deg(r if y in (0, 2) else r + 4, -2), 106)
        for y in np.arange(0, 4, .5):
            if x + y < z - .2: dr.n(x + y, .1, SHAKER, 74 if y % 1 else 88); (y in (0, 1.5, 3)) and dr.n(x + y, .1, RIM, 84)
        for y, l, d in [(0, 1.4, 4), (1.5, .4, 5), (2, 1.4, 4), (3.5, .4, 2)]:
            if x + y < z - .2: vb.n(x + y, l, s.deg(d + (r if r < 4 else r - 7), 1), 104); cl.n(x + y, l, s.deg(d + (r if r < 4 else r - 7), 0), 92)
        x += 4; k += 1
    # leave: up the wall in half steps, then the big band on the roof
    a, w = R1(q['leave']), R1(q['over']); n = int((w - a) * 1); swing(a, w, 100, 1); stab(a, 0, 118); [bs.n(a + i * .5, .45, s.deg(0, -2) + i // 2, 114) for i in range(n * 2)]; [sx.n(a + i * .5, .4, s.deg(0, 0) + i // 2 + (7 if i % 2 else 0), 102) for i in range(n * 2)]; [br.chord(a + i + .5, .3, [y + i for y in s.triad(0, 0)], 92 + 3 * i) for i in range(1, n)]; [dr.n(w - 2 + i / 3, .1, SNARE, 84 + 6 * i) for i in range(6)]
    e = R1(q['end']); walk(w, e, 0, 116); swing(w, e, 104, 1); stab(w, 0, 122); lick(tp, w, e, 0, 1, 114); lick(sx, w, e, 0, 0, 108); lick(br, w, e, 0, 0, 104); [pn.chord(w + i + .667, .3, [p + 12 for p in s.triad(0, 0)], 96) for i in range(1, int(e - w), 2)]
    stab(e, 0, 112, .4); F = E - 1.6; [cl.n(e + 1.5 + i * .5, .35, s.deg([4, 3, 2, 1][i % 4], 0), 98) for i in range(int((F - e - 2) * 2))]; [bs.n(e + 1 + i, .5, s.deg([0, 4][i % 2], -2), 104) for i in range(int(F - e - 1))]; [dr.n(e + 1 + i, .1, RIM, 82) for i in range(int(F - e - 1))]
    tu.n(F, .5, s.deg(4, -2), 116); stab(F + .66, 0, 116, .5); bs.n(F + .66, .8, s.deg(0, -2), 118); return s.render(dur, fade_out=.35)
