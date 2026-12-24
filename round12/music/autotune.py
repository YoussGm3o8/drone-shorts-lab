"""Club track at 120 so every kick the drone gives itself lands on a beat. It drops to a filtered heartbeat for the slow motion, climbs with the gain, and comes back big when the new gains work."""
from music import *
def song(dur, c):
    s = Song.fit(c['before'], 3, 120, key='F', minor=True); b = s.beat_at; be, ki, cl, no, af, en = [b(c[k]) for k in ('before', 'kick', 'climb', 'nod', 'after', 'end')]
    ba = s.part('bass', 38, 106, 64, 8); pl = s.part('pluck', 81, 82, 40, 36); st = s.part('stab', 62, 92, 84, 30); pd = s.part('pad', 89, 74, 64, 70); ld = s.part('lead', 80, 80, 54, 40); dr = s.drums(KIT_POWER, 116, 12)
    P = [0, 5, 2, 6]; end = b(dur) - .6; R = [0, 2, 4, 2, 5, 4, 2, 4]
    x = 0.0
    while x < end:
        i = int(round(x * 2)); q = int(x); r = P[(q // 4) % 4]; on = i % 2 == 0; slow = be - .01 <= x < cl - .01; big = x >= no - .01 or x < be - .01
        if slow:
            if on and q % 2 == 0: dr.n(x, .3, KICK, 74)
            if x >= ki and not on: dr.n(x, .1, RIM, 46)
            if i % 8 == 0: pd.chord(x, 3.9, [s.deg(r + d, -1) for d in (0, 2, 4)], 74); ba.n(x, 3.6, s.deg(r, -3), 70)
        else:
            g = clamp01((x - cl) / (no - cl)) if cl - .01 <= x < no else 1
            if on: dr.n(x, .3, KICK, 124 if big else 100 + 20 * g)
            else: dr.n(x, .15, HHO if big else HHP, 88 if big else 52 + 30 * g)
            if on and q % 2 == 1 and big: dr.n(x, .2, CLAP, 108)
            if not on: ba.n(x, .4, s.deg(r, -2), 112 if big else 84 + 20 * g)
            pl.n(x, .3, s.deg(r + R[i % 8], 0 if big else int(g * 1.99) - 1), 86 if big else 58 + 30 * g)
            if big and i % 8 in (0, 3, 6): st.chord(x, .3, [s.deg(r + d, 0) for d in (0, 2, 4)], 104)
            if not big and x > no - 4: dr.n(x, .1, SNARE, 60 + 14 * (x - no + 4)); dr.n(x + .25, .1, SNARE, 56 + 14 * (x - no + 4))
            if x >= af - .01 and i % 8 in (0, 2, 3, 5): ld.n(x, .45, s.deg(r + (4, 7, 6, 4)[(0, 2, 3, 5).index(i % 8)], 0), 94)
        x += .5
    for h in (0, no, af, en): dr.n(h, 2, CRASH, 112)
    s.cue(no, 'riser', beats=6, amp=.09); s.cue(no, 'impact', amp=.16); s.cue(af, 'riser', beats=3, amp=.06)
    st.chord(end, .6, [s.deg(d, 0) for d in (0, 2, 4)], 116); ba.n(end, .6, s.deg(0, -2), 118); dr.n(end, .5, KICK, 124); dr.n(end, 1.2, CRASH, 116)
    a = np.asarray(s.render(dur, fade_out=.5)); k = c; return a * np.interp(np.arange(len(a)) / 48000, [0, k['before'] - .02, k['before'] + .05, k['climb'], k['nod'] - .1, k['nod'], dur], [1.05, 1.05, .62, .7, .95, 1.1, 1.15])[:, None]
def clamp01(v): return max(0.0, min(1.0, v))
