"""Ten eggs: a plucky, slightly nervous tune with pizzicato, clarinet and ukulele. It stops dead when the motors do, tumbles down a scale with the drones, sulks over the scrambled eggs, thinks on a marimba clock and then opens into a wide, happy waltz-in-four for the ten canopies."""
from music import *
def song(dur, c):
    s = Song.fit(c['again'], 18, 116, key='F', minor=False); b = s.beat_at; D = s.drop_bar * 4; how, dA, dB, land, scr, why, code, safe, end = [b(c[k]) for k in ('how', 'dropA', 'dropB', 'land', 'scr', 'why', 'code', 'safe', 'end')]; die = b(c['how'] + 2.0); cut = b(c['code'] + 3.5)
    pz = s.part('pizz', 45, 96, 50, 40); cl = s.part('clarinet', 71, 86, 74, 50); uk = s.part('uke', 24, 80, 84, 40); mb = s.part('marimba', 12, 92, 44, 40); st = s.part('strings', 48, 92, 60, 64); bs = s.part('bass', 32, 100, 64, 20); br = s.part('horns', 60, 92, 40, 60); gl = s.part('glock', 9, 70, 90, 60); bn = s.part('bassoon', 70, 96, 40, 40); fl = s.part('flute', 73, 78, 80, 60); dr = s.drums(KIT_ROOM, 100, 24)
    P = [0, 4, 5, 3]; T = [[(0, .5, 4), (.5, .5, 2), (1, 1, 0), (2, .5, 2), (2.5, .5, 4), (3, 1, 7)], [(0, .5, 6), (.5, .5, 4), (1, 1, 1), (2, .5, 4), (3, .5, 6)], [(0, .5, 5), (.5, .5, 4), (1, 1, 2), (2, .5, 4), (2.5, .5, 5), (3, 1, 7)], [(0, 1.5, 7), (1.5, .5, 5), (2, 1, 3)]]
    q = 0
    while q < die - .3:                                   # ten eggs hovering
        r = P[int(q // 4) % 4]
        for x in range(4):
            if q + x < die - .3: pz.n(q + x, .3, s.deg(r + (0 if x % 2 == 0 else 4), -1), 90); uk.chord(q + x + .5, .25, [s.deg(r + d, 0) for d in (0, 2, 4)], 62)
        for x, l, n in T[int(q // 4) % 4]:
            if q + x < die - .3: cl.n(q + x, l * .85, s.deg(n, 0), 84)
        q += 4
    bn.n(die, 1.4, s.deg(0, -1) - 1, 100)                 # one motor dies
    z = np.ceil(dA); n = 0                                 # falling: a run down that never quite lands
    while z + n * .5 < scr - .6:
        x = z + n * .5; k = n % 14; mb.n(x, .3, s.deg(14 - k, 0) - (1 if k % 3 == 1 else 0), 84); 
        if n % 2 == 0: bs.n(x, .4, s.deg([0, 0, 5, 5, 3, 3, 4, 4][(n // 2) % 8], -2), 98); dr.n(x, .2, KICK, 88)
        else: dr.n(x, .1, SNARE, 60)
        dr.n(x + .25, .1, HHC, 46)
        if n % 8 == 0: st.chord(x, 3.8, [s.deg([5, 3, 1, 4][(n // 8) % 4] + d, -1) for d in (0, 2, 4)], 74)
        n += 1
    for i, (x, m) in enumerate(((.2, 4), (1.1, 3), (2.0, 2), (2.9, -3))): bn.n(scr + x, .85 if i < 3 else 1.6, s.deg(m, -1) - (1 if m == 2 else 0), 96)
    x = np.ceil(why); n = 0                                # thinking, tick tock
    while x < cut - .3:
        mb.n(x, .2, s.deg([0, 4, 2, 4][n % 4], 0), 66); 
        if n % 4 == 0: pz.n(x, .4, s.deg([5, 3, 1, 4][(n // 4) % 4], -2), 92); st.chord(x, 3.9, [s.deg([5, 3, 1, 4][(n // 4) % 4] + d, -1) for d in (0, 2, 4)], 40 + min(24, n))
        if n > 12: dr.n(x + .5, .1, RIM, 50)
        x += 1; n += 1
    gl.n(cut + .3, 1, s.deg(4, 1), 88); gl.n(cut + .7, 1, s.deg(7, 1), 92)
    q = D
    while q < b(dur):                                      # ten canopies
        r = P[int((q - D) // 4) % 4]; late = q >= end + 2; st.chord(q, 3.95, [s.deg(r + d, o) for d in (0, 2, 4) for o in (-1, 0)], 84); br.chord(q, 3.7, [s.deg(r + d, -1) for d in (0, 4)], 84); bs.n(q, 1.8, s.deg(r, -2), 106); bs.n(q + 2, 1.8, s.deg(r + 4, -3), 100)
        for x, l, n in T[int((q - D) // 4) % 4]: fl.n(q + x, l * .9, s.deg(n, 1), 86); st.n(q + x, l * .95, s.deg(n, 0), 92); gl.n(q + x, .5, s.deg(n, 1), 52)
        if not late:
            for x in range(4): dr.n(q + x, .2, KICK if x % 2 == 0 else CLAP, 96); dr.n(q + x + .5, .1, HHC, 52); uk.chord(q + x + .5, .3, [s.deg(r + d, 0) for d in (0, 2, 4)], 66)
        q += 4
    dr.n(D, 3, CRASH, 104); s.cue(D, 'riser', beats=5, amp=.10); a = np.asarray(s.render(dur, fade_out=1.0))
    return a * np.interp(np.arange(len(a)) / 48000, [0, c['how'], c['dropA'], c['land'], c['scr'], c['why'], c['code'], c['again'] - .3, c['again'], c['end'], dur], [1.1, 1.0, .95, .95, 1.4, 1.35, 1.25, 1.1, 1.0, .95, .9])[:, None]
