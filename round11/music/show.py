"""Night light show: electronic in F minor. A lonely arpeggio for the one drone, a riser through the zoom out, the drop lands when the whole shape is in frame; the heart turns to the major chords (VI, VII, III) with a sung lead, and the landing thins out note by note."""
from music import *
def song(dur, c):
    s = Song.fit(c['one'] + 4.4, 6, 116, key='F', minor=True); b = s.beat_at; D = s.drop_bar * 4; N = int(np.ceil(b(dur))) + 2; HE = int(round(b(c['heart']))); DN = int(round(b(c['down']))); EN = int(round(b(c['end']))); UP = int(round(b(c['up']))); ON = int(round(b(c['one'])))
    ar = s.part('arp', 81, 74, 84, 52); pd = s.part('pad', 89, 92, 56, 66); bs = s.part('bass', 38, 104, 64, 12); ld = s.part('lead', 80, 80, 60, 56); pl = s.part('pluck', 98, 92, 40, 60); ch = s.part('choir', 52, 78, 70, 66); st = s.part('strings', 48, 82, 58, 60); pn = s.part('piano', 0, 92, 60, 48); dr = s.drums(KIT_ELECTRONIC, 100, 18)
    P = [0, 0, 5, 5, 2, 2, 6, 6]; H = [5, 5, 6, 6, 2, 2, 0, 0]   # i VI III VII, then VI VII III i
    A = [0, 2, 4, 7, 4, 2, 9, 7]
    TU = [(0, 1.5, 7), (1.5, .5, 8), (2, 1.5, 9), (3.5, .5, 8), (4, 1, 7), (5, 1, 5), (6, 2, 4), (8, 1.5, 9), (9.5, .5, 10), (10, 1.5, 11), (11.5, .5, 9), (12, 2, 8), (14, 1, 6), (15, 1, 8)]
    for q in range(0, N, 2):
        z = q // 2; heart = HE <= q < DN or q >= EN; r = (H if heart else P)[z % 8]; v = s.voice(r, 60); one = ON <= q < D; full = D <= q < DN; dn = DN <= q < EN
        pd.chord(q, 1.95, v, 58 if one else 74 if not full else 66); 
        for i in range(8):
            if one and i % 2: continue
            if dn and i % 2 and q > DN + 1: continue
            (pl if one or q < ON else ar).n(q + i / 4, .24, s.deg(r + A[i], 1 if not one else 0), (84 if i % 4 == 0 else 70) - (8 if full else 0))
        if q >= UP and not one and q < ON: bs.n(q, 1.8, s.deg(r, -2), 88)
        if full:
            for i in range(4): bs.n(q + i / 2, .42, s.deg(r, -2 if i % 2 == 0 else -1), 100 if i % 2 == 0 else 84)
            st.chord(q, 1.95, [x + 12 for x in v[:3]], 64)
        if heart: ch.chord(q, 1.95, v, 78)
        if dn or q >= EN: bs.n(q, 1.9, s.deg(r, -2), 84); pn.chord(q, 1.9, v, 66)
    for base in (HE, EN):
        for x, l, n in TU:
            if base + x < (DN if base == HE else N): (ld if base == HE else pn).n(base + x, l * .95, s.deg(n - 2, 1), 84); base == HE and pn.n(base + x, l, s.deg(n - 2, 1), 70)
    for x in range(0, HE - D):
        if x % 8 in (0, 3, 4, 6): pn.n(D + x, .9, s.deg(P[((D + x) // 2) % 8] + 4, 1), 80)
    for q in range(N):
        if UP <= q < ON: dr.n(q, .2, KICK, 76); dr.n(q + .5, .2, HHC, 48)
        if ON <= q < D - 1: q % 2 == 0 and dr.n(q, .2, KICK, 54)
        if D <= q < DN or q >= EN:
            dr.n(q, .2, KICK, 104 if q < EN else 84); dr.n(q + .5, .2, HHO, 60); [dr.n(q + i / 4, .1, HHC, 46) for i in (1, 3)]; q % 2 == 1 and dr.n(q, .2, CLAP, 86 if q < EN else 66)
        if DN <= q < EN and q % 2 == 0: dr.n(q, .2, KICK, 66)
    for i in range(16): dr.n(D - 2 + i / 8, .1, SNARE, 34 + 4 * i)
    s.cue(D, 'riser', beats=6, amp=.13); s.cue(D, 'impact', amp=.22); s.cue(HE, 'reverse', beats=2, amp=.12)
    for q in (D, HE, EN): dr.n(q, 1.5, CRASH, 80)
    return s.render(dur, fade_out=1.3)
