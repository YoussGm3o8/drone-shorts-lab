"""Street samba for a goalkeeper: a lone cavaquinho and shaker, the whole batucada and a brass section for the shots, half time when the ball starts to curl, the band back with a key lift for the fix, and a sad trombone line at the end."""
from music import *
def song(dur, c):
    s = Song.fit(c['s1'], 4, 126, key='G', minor=False); b = s.beat_at; D = s.drop_bar; N = int(np.ceil(b(dur) / 4)) + 1
    q = {k: b(v) for k, v in c.items()}; near = lambda x: round(x / 4)
    how, spin, curl, top, fix, c7, f10, f11, end = [near(q[k]) for k in ('how', 'spin', 'curl', 'top', 'fix', 'c7', 'f10', 'f11', 'end')]
    cv = s.part('cavaquinho', 24, 96, 40, 42); bs = s.part('bass', 33, 104, 64, 8); br = s.part('brass', 61, 100, 80, 44); fl = s.part('flute', 73, 84, 54, 50); st = s.part('strings', 48, 74, 64, 60); tb = s.part('trombone', 57, 104, 70, 40); dr = s.drums(KIT_STANDARD, 112, 24)
    P = [0, 5, 1, 4, 0, 5, 3, 4]; SY = (0, .75, 1.5, 2.25, 3, 3.5); SURDO, SURDO2 = 41, 45; TAMB, SHK, AGH, AGL, SNR = 54, 70, 67, 68, 38
    RIFF = [[(0, .5, 4), (.75, .5, 4), (1.5, .5, 5), (2.25, .75, 7), (3.25, .5, 5)], [(0, 1, 4), (1.5, .5, 2), (2.25, 1.4, 4)], [(0, .5, 3), (.75, .5, 3), (1.5, .5, 4), (2.25, .75, 5), (3.25, .5, 4)], [(0, 1, 2), (1.5, .5, 1), (2.25, 1.4, 1)]]
    for k in range(N):
        B = k * 4; r = P[(k - D) % 8]; tn = s.triad(r, 0); full = k >= D and not (how <= k < c7) and k < end; soft = k < D; calm = how <= k < spin; tense = spin <= k < top; think = top <= k < c7; last = k >= end
        if soft or full or calm:
            for i, x in enumerate(SY): cv.chord(B + x, .28, [p + 12 for p in tn], (84 if full else 70) - 8 * (i % 2), strum=.012)
        for i in range(16):
            a = (i % 4 in (0, 3))
            if not last and not think and (k > 0 or not soft): dr.n(B + i * .25, .1, SHK, (88 if a else 58) if full else (66 if a else 40))
            if full: dr.n(B + i * .25, .1, SNR, (74 if i % 4 == 3 else 34)); dr.n(B + i * .25, .1, TAMB, 78 if i % 4 in (0, 2, 3) else 48)
        if full:
            dr.n(B + 1, .8, SURDO, 116); dr.n(B + 3, .8, SURDO, 122); dr.n(B, .5, SURDO2, 84); dr.n(B + 2, .5, SURDO2, 88); dr.n(B + 2.75, .3, SURDO2, 72); dr.n(B, .2, KICK, 96); dr.n(B + 2, .2, KICK, 96)
            for x, h in ((0, 1), (.5, 1), (1.25, 0), (1.75, 1), (2.25, 0), (3, 1), (3.5, 0)): dr.n(B + x, .2, AGH if h else AGL, 74)
            for x, d, g in ((0, .7, 0), (.75, .2, 4), (1, .9, 0), (2, .7, 4), (2.75, .2, 2), (3, .9, 0)): bs.n(B + x, d, s.deg(r + g, -2), 104)
            for x, l, g in RIFF[(k - D) % 4]: br.chord(B + x, l * .8, [s.deg(g, 0), s.deg(g + 2, 0), s.deg(g, 1)], 100 if x == 0 else 90)
        elif soft:
            if k >= 2: dr.n(B + 3, .8, SURDO, 84); bs.n(B, 1.8, s.deg(r, -2), 78); bs.n(B + 3, .8, s.deg(r + 4, -2), 72)
        elif calm: bs.n(B, 1.4, s.deg(r, -2), 84); bs.n(B + 1.5, .4, s.deg(r + 4, -2), 72); bs.n(B + 2, 1.6, s.deg(r, -2), 84); dr.n(B + 3, .8, SURDO, 90); [fl.n(B + x, l * .9, s.deg(g, 1), 74) for x, l, g in RIFF[(k - D) % 4]]
        elif tense:
            g0 = s.deg(-1, -1) if k % 2 == 0 else s.deg(0, -1)
            st.chord(B, 3.9, [g0, g0 + 3, g0 + 6, g0 + 12], 84); [bs.n(B + x, .4, g0 - 12, 88) for x in (0, 1, 2, 3)]; dr.n(B, .8, SURDO, 104); dr.n(B + 2, .8, SURDO, 96)
        elif think:
            [cv.n(B + i * .5, .45, s.triad(r, 1)[i % 3], 66) for i in range(8)]; bs.n(B, 3.6, s.deg(r, -2), 70); st.chord(B, 3.9, s.triad(r, 0), 50)
    e = end * 4
    for i, (x, l, p) in enumerate(((0, .9, s.deg(4, -1)), (1, .9, s.deg(4, -1) - 1), (2, .9, s.deg(4, -1) - 2), (3, 2.6, s.deg(4, -1) - 3))): tb.n(e + x, l, p, 100)
    dr.n(e + 3, .5, KICK, 96)
    for B in (D * 4, c7 * 4, f10 * 4): [dr.n(B - 1 + i * .25, .12, SNR, 80 + 9 * i) for i in range(4)]; dr.n(B, 2, CRASH, 112)
    s.cue(D * 4, 'riser', beats=5, amp=.07); s.cue(D * 4, 'impact', amp=.16); s.cue(c7 * 4, 'riser', beats=4, amp=.07); s.cue(c7 * 4, 'impact', amp=.16)
    a = np.asarray(s.render(dur, fade_out=.7)); T = lambda k: s.t(k * 4)
    return a * np.interp(np.arange(len(a)) / 48000, [0, T(D) - .1, T(D), T(how), T(how) + .2, T(spin), T(top), T(top) + .2, T(c7) - .1, T(c7), T(end) - .05, T(end) + .1, dur], [1.35, 1.2, 1.1, 1.1, .75, .75, .9, .7, .75, 1.15, 1.15, .95, .9])[:, None]
