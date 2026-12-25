"""Sheepdog trial: a 6/8 jig in D for tin whistle, fiddle and accordion with a bodhran. It gathers players as the flock gathers, trips when they miss the gate, tears through on the second try, then drops to one stubborn tuba for the one that is left, and finishes on the last bar when the gate shuts."""
from music import *
def song(dur, c):
    s = Song.fit(c['in'], 16, 118, key='D', minor=False); b = s.beat_at; D = s.drop_bar * 4; plan, low, bun, miss, inn, one, care, slow, last, end = [b(c[k]) for k in ('plan', 'low', 'bunch', 'miss', 'in', 'one', 'care', 'slow', 'last', 'end')]; oops = b(c['miss'] + 1.35); shut = b(c['last'] + 1.7)
    wh = s.part('whistle', 78, 78, 80, 50); fd = s.part('fiddle', 110, 90, 48, 44); ac = s.part('accordion', 21, 72, 72, 36); gt = s.part('guitar', 25, 84, 40, 36); bs = s.part('bass', 32, 102, 64, 20); tb = s.part('tuba', 58, 106, 56, 36); pz = s.part('pizz', 45, 92, 78, 40); st = s.part('strings', 48, 80, 60, 60); dr = s.drums(KIT_ROOM, 100, 24); t3 = 1 / 3
    P = [0, 0, 3, 4, 0, 5, 3, 4]; J = [[0, 2, 4, 7, 4, 2], [4, 2, 0, 2, 4, 7], [3, 5, 7, 9, 7, 5], [8, 6, 4, 6, 8, 6], [7, 4, 2, 0, 2, 4], [5, 4, 2, 5, 7, 9], [10, 9, 7, 5, 7, 5], [4, 6, 8, 6, 4, 1]]   # one figure of six quavers for every two beats
    def jig(a, z, lv, up=0, stop=None):
        q = np.ceil(a / 2 - .01) * 2; k = int(q // 2)
        while q < z - .2:
            r = P[k % 8]
            for i in range(6):
                x = q + i * t3
                if x >= z - .1: break
                v = 96 if i % 3 == 0 else 78
                if lv >= 1: fd.n(x, t3 * .9, s.deg(J[k % 8][i], up), v)
                if lv >= 2 or (lv == 0 and i % 3 == 0): wh.n(x, t3 * (.9 if lv else 2.6), s.deg(J[k % 8][i], 1), v - 6)
                dr.n(x, .1, TOML if i % 3 == 0 else CONGA_L, (96 if i % 3 == 0 else 46) if lv else 40)
                if lv >= 3 and i % 3 == 2: dr.n(x, .1, TAMB, 60)
            for x in (0, 1):
                if q + x < z - .1: bs.n(q + x, .6, s.deg(r + 4 * x, -2 if r + 4 * x < 7 else -3), 98 if lv else 80); gt.chord(q + x + 2 * t3, .25, [s.deg(r + d, 0) for d in (0, 2, 4)], 74 if lv else 58)
            if lv >= 2: ac.chord(q, 1.8, [s.deg(r + d, 0) for d in (0, 2, 4)], 74)
            if lv >= 3: st.chord(q, 1.9, [s.deg(r + d, -1) for d in (0, 4)], 84); dr.n(q, .2, KICK, 104); dr.n(q + 1, .2, CLAP, 88)
            q += 2; k += 1
    jig(0, plan, 1); jig(plan, low - .3, 0); jig(low, bun, 1); jig(bun, oops, 2)
    for i, n in enumerate((4, 3, 2, 1, 0)): fd.n(oops + i * .33, .3, s.deg(n, 0) - 1, 92)     # missed it
    tb.n(oops + 1.7, .8, s.deg(0, -2), 104); jig(oops + 3, D, 1); s.cue(D, 'riser', beats=4, amp=.09); jig(D, one - .4, 3, 0)
    q = np.ceil(one) + 1; k = 0; mel = [0, None, 4, None, 2, None, -3, None, 0, 1, 2, None, -3, None, None, None]
    while q < last - .4:                                   # the one that is left
        m = mel[k % 16]; fast = q >= slow - .5
        if m is not None: tb.n(q, .55, s.deg(m, -2), 108)
        if q >= care - .5 and k % 2 == 1: pz.chord(q, .25, [s.deg({0: 0, 1: 4}[(k // 4) % 2] + d, 0) for d in (0, 2, 4)], 74)
        if fast: dr.n(q, .1, TOML, 70); dr.n(q + 2 * t3, .1, CONGA_L, 46); fd.n(q, .3, s.deg([7, 4, 5, 4][k % 4], 0), 74); fd.n(q + 2 * t3, .25, s.deg([4, 2, 3, 2][k % 4], 0), 62)
        q += 1; k += 1
    jig(last, shut, 1); jig(shut, end + 1.0, 3, 0)
    e = max(end + 1.0, np.ceil(end + 1)); [p.n(e, 1.5, s.deg(0, o), 100) for p, o in ((fd, 1), (wh, 1), (bs, -2), (tb, -2))]; ac.chord(e, 1.5, [s.deg(d, 0) for d in (0, 2, 4)], 92); dr.n(e, .3, KICK, 110); dr.n(e, .3, TAMB, 90); a = np.asarray(s.render(dur, fade_out=.8))
    return a * np.interp(np.arange(len(a)) / 48000, [0, c['plan'], c['low'], c['bunch'], c['in'], c['one'], c['one'] + .4, c['care'], c['slow'], c['last'] + 1.7, dur], [1.0, 1.35, 1.05, 1.0, .9, .9, 1.6, 1.5, 1.35, .95, .95])[:, None]
