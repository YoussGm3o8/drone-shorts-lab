"""Garden polka for gnomes: tuba oom-pah, accordion, clarinet and glockenspiel. The flip gets a slide, the time lapse doubles up, and the whole band comes in when the picture shows."""
from music import *
def song(dur, c):
    s = Song.fit(c['dive'], 4, 126, key='F', minor=False); bar = lambda x: int(round(s.beat_at(x) / 4)); N = int(np.ceil(s.beat_at(dur) / 4)) + 1; B = {k: bar(v) for k, v in c.items()}; rev = int(round(s.beat_at(c['up'] + 3.7)))
    tb = s.part('tuba', 58, 112, 64, 14); ac = s.part('accordion', 21, 78, 90, 24); cl = s.part('clarinet', 71, 100, 44, 32); gl = s.part('glock', 9, 74, 82, 42); fl = s.part('piccolo', 72, 76, 74, 38); pz = s.part('pizz', 45, 88, 34, 30); br = s.part('brass', 61, 100, 64, 40); st = s.part('strings', 48, 72, 60, 50); dr = s.drums(0, 90, 20)
    prog = [0, 0, 4, 4, 4, 4, 0, 0, 3, 3, 0, 0, 4, 4, 0, 0]
    tune = [[(0, .5, 4), (.5, .25, 4), (.75, .25, 5), (1, .5, 4), (1.5, .5, 2), (2, .9, 0), (3, .9, 2)], [(0, .5, 4), (.5, .5, 7), (1, .5, 6), (1.5, .5, 5), (2, 1.6, 4)], [(0, .5, 5), (.5, .25, 5), (.75, .25, 6), (1, .5, 5), (1.5, .5, 3), (2, .9, 1), (3, .9, 3)], [(0, .5, 5), (.5, .5, 4), (1, .5, 3), (1.5, .5, 1), (2, 1.6, 2)], [(0, .5, 8), (.5, .5, 6), (1, .5, 4), (1.5, .5, 6), (2, .9, 8), (3, .9, 6)], [(0, .5, 4), (.5, .5, 5), (1, .5, 6), (1.5, .5, 8), (2, 1.6, 6)], [(0, .5, 7), (.5, .5, 4), (1, .5, 2), (1.5, .5, 4), (2, .5, 7), (2.5, .5, 8), (3, .5, 9), (3.5, .5, 7)], [(0, .9, 7), (1, .4, 4), (1.5, .4, 4), (2, 1.2, 0)]]
    for k in range(N - 1):
        q = k * 4; d = prog[k % 16]; i = k % 8; big = q + 2 >= rev and k < B['end']; hush = B['hat'] <= k < B['ring'] or (k >= B['up'] and q + 2 < rev)
        if hush:                                                                            # tiptoe: pizzicato and glockenspiel only
            for j, g in enumerate((0, 2, 4, 2)): pz.n(q + j, .3, s.deg(d + g, -1), 92); 
            for j, g in enumerate((4, 5, 4, 2)): gl.n(q + j + .5, .3, s.deg(d + g, 1), 74)
            dr.pattern([k], 16, {37: 'x...x...x...x...'}, 56)
            if k >= B['up']: st.chord(q, 3.9, s.voice(4, 66), 84)
            continue
        for x, g in ((0, 0), (2, 4)): tb.n(q + x, .8, s.deg(d + g, -2 if g == 0 else -3), 114)
        for x in (1, 3) if k < B['ring'] else (.5, 1, 1.5, 2.5, 3, 3.5): ac.chord(q + x, .32, s.voice(d, 67), 88 if x in (1, 3) else 66, .006)
        dr.pattern([k], 16, {36: 'x.......x.......', 38: '....x.......x..o', 42: '..x...x...x...x.'}, 78, humanize=4)
        for x, l, g in tune[i]:
            cl.n(q + x, l * .9, s.deg(g, 0), 98)
            if k >= B['mow1']: gl.n(q + x, l * .9, s.deg(g, 1), 70)
            if k >= B['ring']: fl.n(q + x, l * .9, s.deg(g + 2, 1), 74)
            if big: br.n(q + x, l * .95, s.deg(g, 0), 108); br.n(q + x, l * .95, s.deg(g - 3, 0), 90)
        if k >= B['ring']: dr.pattern([k], 16, {54: 'x.x.x.x.x.x.x.x.'}, 58)
        if big: st.chord(q, 3.9, s.voice(d, 70), 96); dr.pattern([k], 16, {49: 'x...............'}, 80)
    s.cue(rev, 'riser', beats=4, amp=.08); s.cue(rev, 'impact', amp=.2); dr.n(B['dive'] * 4, 1, 49, 90)
    e = (N - 1) * 4; ac.chord(e, .5, s.voice(0, 67), 98); tb.n(e, .5, s.deg(0, -2), 114); cl.n(e, .5, s.deg(0, 1), 98); dr.n(e, .5, 38, 90)
    return s.render(dur, fade_out=.6)
