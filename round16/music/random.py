"""Samba school: a two-bar burst of batucada and whistle, then cheeky plucked strings while we meet the drones, a tuba that trips down the stairs with the stock settings, and the whole street parade with brass once every drone has its own settings. The band peaks on the wave, drops out for the crash (a cuica laughs) and comes back for a last hit."""
from music import *
SURDO, SURDO_M, SHORT, LONG, GUIRO, AGO_H, AGO_L, CUICA_M, CUICA_O, TAMBORIM, SHK = 87, 86, 71, 72, 73, 67, 68, 78, 79, 76, 82
def song(dur, c):
    s = Song.fit(c['am'], 12, 118, key='Bb', minor=False); b = s.beat_at; N = int(np.ceil(b(dur) / 4)) + 1; D = s.drop_bar * 4; A = D
    m, sh, st, up, ov, wv, fl, en = (b(c[k]) for k in ('meet', 'share', 'stock', 'up', 'over', 'wave', 'fail', 'end'))
    pz = s.part('pizz', 45, 112, 44, 40); bn = s.part('bassoon', 70, 96, 84, 40); tb = s.part('tuba', 58, 112, 64, 24); cv = s.part('cavaquinho', 24, 96, 92, 22); fl_ = s.part('flute', 73, 88, 40, 46); br = s.part('brass', 61, 104, 58, 40); tp = s.part('trumpet', 56, 96, 76, 40); bs = s.part('bass', 33, 104, 64, 12)
    dr = s.drums(KIT_STANDARD, 118, 22); P = [0, 5, 1, 4]; Q = {0: (0, 2, 4), 5: (5, 7, 9), 1: (1, 3, 5), 4: (4, 6, 8)}
    full = lambda x: x < m - .1 or A - .05 <= x < fl - .1 or x >= en - .05
    TB = 'x.xx.x.x.xx.x.x.'; AG = 'h.hl.l.hh.l.lh..'; CP = 'x..x..x.x..x.x..'
    for i in range(N * 16):
        x = i * .25; k = i % 16; hot = wv - .1 <= x < fl - .1
        if x >= b(dur) - .2: break
        if full(x):
            dr.n(x, .1, SHK, 96 if k % 4 in (0, 3) else 66); dr.n(x, .1, SNARE, (92 if k % 4 == 3 or k % 16 in (6, 12) else 46) * (1 if hot else .9)); dr.n(x, .1, TAMBORIM, 102) if TB[k] == 'x' else None
            if AG[k] != '.': dr.n(x, .1, AGO_H if AG[k] == 'h' else AGO_L, 96)
            if k in (0, 8): dr.n(x, .3, SURDO_M if k == 0 else SURDO, 112 if k == 8 else 86); dr.n(x, .2, KICK, 70 if k == 0 else 110)
            if k in (14, 15): dr.n(x, .1, SURDO_M, 74)
            if hot and k % 4 == 0: dr.n(x, .1, CLAP, 92)
        elif m - .1 <= x < up - .1:
            if k % 2 == 0: dr.n(x, .1, SHK, 58 if k % 4 else 78)
            if x >= sh - .1 and k in (0, 6, 12): dr.n(x, .1, TAMBORIM, 66)
    for bar in range(N):
        q = bar * 4; r = P[bar % 4]; ch = Q[r]
        for k in range(16):
            x = q + k * .25
            if x >= b(dur) - .2: break
            if full(x):
                if CP[k] == 'x': cv.chord(x, .2, [s.deg(d, 0) for d in ch], 92)
                if k in (0, 3, 8, 11): bs.n(x, .6, s.deg(r if r < 3 else r - 7, -2), 108 if k in (0, 8) else 84)
            elif m - .1 <= x < st - .1 and k % 2 == 0: j = [0, None, 2, 1, None, 2, 1, 2][k // 2]; pz.n(x, .3, s.deg(ch[j], 0 if j else -1), 98 if k == 0 else 80) if j is not None else None
    H = [(0, 0, .5, 4), (0, .75, .25, 4), (0, 1, .5, 5), (0, 1.75, .75, 4), (0, 3, .5, 2), (0, 3.5, .5, 4), (1, 0, 1, 5), (1, 1.5, .5, 4), (1, 2, .5, 3), (1, 2.75, 1.1, 2), (2, 0, .5, 3), (2, .75, .25, 3), (2, 1, .5, 5), (2, 1.75, .75, 8), (2, 3, .5, 7), (2, 3.5, .5, 5), (3, 0, 1, 6), (3, 1.5, .5, 5), (3, 2, .5, 4), (3, 2.75, .9, 1)]
    def tune(x0, x1, f, v):
        for bar in range(int(x0 // 4), N):
            for a, o, l, d in H:
                x = bar * 4 + o
                if a == bar % 4 and x0 - .1 <= x < x1 - .15: f(x, l * .92, d, v)
    brass = lambda x, l, d, v: (br.chord(x, l, [s.deg(d, 0), s.deg(d + 2, 0)], v), tp.n(x, l, s.deg(d, 0) + 0, v))
    tune(0, m, brass, 104); tune(m, st, lambda x, l, d, v: (bn.n(x, l * .6, s.deg(d, -1), v)), 84); tune(A, fl, brass, 106); tune(wv, fl, lambda x, l, d, v: fl_.n(x, l, s.deg(d, 1), v), 100); tune(en, b(dur) - 1.4, brass, 104)
    # the stock settings: a tuba and plucked strings fall down the stairs
    x = st; d = 7; i = 0
    while x < up - .3: tb.n(x, .4, s.deg(d - 7, -2) if d >= 0 else s.deg(d, -2), 104); pz.n(x + .5, .25, s.deg(d + 4, 0), 92); pz.n(x + .5, .25, s.deg(d + 2, 0), 84); d -= 1; x += 1; i += 1; d = d if d > -4 else 6
    for k in range(16): pz.n(up + k * .25, .2, s.deg(k, 0), 78 + 2 * k)
    for k in range(int((A - ov) * 2 - 2)): tb.n(ov + k * .5, .3, s.deg([4, 2, 0, -3][k % 4], -2), 92) if ov + k * .5 < b(c['over'] + 1.6) else None
    for k in range(8): dr.n(A - 2 + k * .25, .1, SNARE, 70 + 6 * k)
    for x, n, v in ((A - 1.5, SHORT, 112), (A - 1, SHORT, 112), (A - .5, LONG, 118), (0, LONG, 108), (wv - .5, LONG, 118), (wv + 4, SHORT, 104), (wv + 4.5, SHORT, 104)): dr.n(x, .3, n, v)
    e = b(c['fail'] + 2.86)
    for k in range(int((e - fl) * 2)): pz.n(fl + k * .5, .25, s.deg([0, 1][k % 2], -1), 84); dr.n(fl + k * .5, .1, TAMBORIM, 60)
    for x, n in ((e + .15, CUICA_O), (e + .4, CUICA_M), (e + .65, CUICA_O)): dr.n(x, .3, n, 118)
    dr.n(A, 2, CRASH, 100); dr.n(wv, 2, CRASH, 108); dr.n(en, 2, CRASH, 96); f = b(dur) - 1.3
    brass(f, .4, 7, 118); dr.n(f, 1, CRASH, 112); dr.n(f, .4, KICK, 120); dr.n(f, .4, SURDO, 118); a = np.asarray(s.render(dur, fade_out=.3)); t = np.arange(len(a)) / 48000
    return a * np.interp(t, [0, c['meet'] - .05, c['meet'], c['am'] - .05, c['am'], c['wave'] - .1, c['wave'], c['fail'] - .05, c['fail'], c['end'] - .05, c['end'], dur], [.95, .95, 1.7, 1.6, .9, .9, 1.05, 1.05, 1.5, 1.5, .9, .9])[:, None]
