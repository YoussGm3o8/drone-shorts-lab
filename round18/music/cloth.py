"""Dinner on a runway: a prim harpsichord and string quartet minuet that is rudely cut off by the first crash, a nervous clock while the friction is explained, a snare roll as the drone winds up, and a galop from the moment the rope goes tight."""
from music import *
def song(dur, c):
    snap = c['fast'] + 1.25; s = Song.fit(snap, 10, 138, key='G', minor=False); b = s.beat_at; D = s.drop_bar * 4; slow, crash, why, fast, rep, end = [b(c[k]) for k in ('slow', 'crash', 'why', 'fast', 'replay', 'end')]; hit = b(c['crash'] + .5)
    hp = s.part('harpsi', 6, 96, 44, 50); st = s.part('strings', 48, 96, 64, 64); vl = s.part('violin', 40, 92, 46, 54); vc = s.part('cello', 42, 96, 80, 44); pz = s.part('pizz', 45, 100, 60, 40); bn = s.part('bassoon', 70, 100, 72, 40); fl = s.part('flute', 73, 84, 84, 56); br = s.part('brass', 61, 96, 40, 50); tu = s.part('tuba', 58, 108, 60, 26); gl = s.part('glock', 9, 74, 90, 60); dr = s.drums(KIT_ORCH, 100, 34)
    P = [0, 4, 5, 3]; T = [[(0, 1, 4), (1, .5, 2), (1.5, .5, 3), (2, 1, 4), (3, 1, 7)], [(0, 1, 6), (1, .5, 4), (1.5, .5, 5), (2, 2, 6)], [(0, 1, 5), (1, .5, 7), (1.5, .5, 6), (2, 1, 5), (3, 1, 4)], [(0, .5, 3), (.5, .5, 4), (1, .5, 5), (1.5, .5, 3), (2, 2, 4)]]
    q = 0
    while q < hit - .2:                                   # polite dinner music
        r = P[int(q // 4) % 4]
        for x in range(8):
            if q + x * .5 < hit - .2: hp.n(q + x * .5, .4, s.deg(r + [0, 2, 4, 2, 7, 4, 2, 4][x], 0), 84 if x % 4 == 0 else 68)
        for x in range(0, 4, 2):
            if q + x < hit - .2: vc.n(q + x, 1.8, s.deg(r + (0 if x == 0 else 4), -1 if x == 0 else -2), 90)
        for x, l, n in T[int(q // 4) % 4]:
            if q + x < hit - .2: vl.n(q + x, min(l * .9, hit - q - x), s.deg(n, 1), 88)
        q += 4
    vl.n(hit, .5, s.deg(6, 1) - 1, 70)                    # a wrong note and then nothing
    for i, (x, m) in enumerate(((1.4, 2), (2.3, 1), (3.2, 0))): bn.n(hit + x, .8 if i < 2 else 1.6, s.deg(m, -1) - (1 if i == 0 else 0), 94)
    x = np.ceil(why); n = 0
    while x < fast - .3:                                  # thinking
        pz.n(x, .25, s.deg([5, 9, 7, 9][n % 4], -1), 84); 
        if n % 2: hp.n(x + .5, .3, s.deg([12, 11, 9, 11][(n // 2) % 4], 0), 66)
        if n % 4 == 0: st.chord(x, 3.9, [s.deg([5, 3, 1, 4][(n // 4) % 4] + d, -1) for d in (0, 2, 4)], 56 + min(24, n * 2))
        x += 1; n += 1
    k = int((D - fast) / .125)                            # snare roll
    for i in range(k): dr.n(D - (k - i) * .125, .1, SNARE, 34 + int(66 * i / k))
    st.chord(fast, D - fast, [s.deg(4 + d, o) for d in (0, 2, 4, 6) for o in (-1, 0)], 88)
    q = D
    while q < b(dur):                                     # galop
        i = int((q - D) // 4); r = P[i % 4]; late = q >= end + 3; st.chord(q, 3.9, [s.deg(r + d, o) for d in (0, 2, 4) for o in (-1, 0)], 86)
        for x in range(4):
            tu.n(q + x, .4, s.deg(r + (0 if x % 2 == 0 else 4), -2 if x % 2 == 0 else -3), 110); br.chord(q + x + .5, .25, [s.deg(r + d, 0) for d in (0, 2, 4)], 92)
            if not late: dr.n(q + x, .2, KICK, 100); dr.n(q + x + .5, .1, SNARE, 84); dr.n(q + x + .25, .1, SNARE, 40); dr.n(q + x + .75, .1, SNARE, 46)
        for x, l, n in T[i % 4]: vl.n(q + x, l * .9, s.deg(n, 1), 104); fl.n(q + x, l * .85, s.deg(n, 2), 88); gl.n(q + x, .4, s.deg(n, 1), 78); st.n(q + x, l * .9, s.deg(n, 1), 92)
        q += 4
    dr.n(D, 3, CRASH, 108); dr.n(np.round(end), 2, CRASH, 92); a = np.asarray(s.render(dur, fade_out=1.0))
    return a * np.interp(np.arange(len(a)) / 48000, [0, c['slow'], c['crash'] + .4, c['crash'] + .6, c['why'], c['fast'], snap, c['end'], dur], [1.0, 1.0, 1.0, 1.2, 1.2, 1.1, .95, .95, .9])[:, None]
