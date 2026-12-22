"""Pirate jig in D minor: accordion and fiddle over an oom-pah bass, the kraken gets low brass and a pipe organ, the blind flight is a tiptoe on pizzicato and clarinet."""
from music import *
def song(dur, c):
    s = Song.fit(c['peek'] + 1.2, 10, 126, key='D', minor=True); bar = lambda x: int(round(s.beat_at(x) / 4)); N = int(np.ceil(s.beat_at(dur) / 4)) + 1; B = {k: bar(v) for k, v in c.items()}
    ac = s.part('accordion', 21, 100, 48, 30); fi = s.part('fiddle', 40, 102, 84, 34); bs = s.part('bass', 32, 112, 64, 8); tb = s.part('tuba', 58, 112, 60, 18); lb = s.part('lowbrass', 57, 104, 72, 40); og = s.part('organ', 19, 78, 64, 60); pz = s.part('pizz', 45, 104, 40, 30); cl = s.part('clarinet', 71, 100, 78, 34); wh = s.part('whistle', 72, 90, 52, 44); st = s.part('strings', 48, 74, 64, 54); dr = s.drums(0, 100, 20)
    prog = [0, 0, 6, 4, 0, 5, 6, 0]
    tune = [[(0, .5, 0), (.5, .5, 2), (1, .5, 4), (1.5, .5, 4), (2, .5, 5), (2.5, .5, 4), (3, .5, 3), (3.5, .5, 2)], [(0, 1, 4), (1, .5, 7), (1.5, .5, 6), (2, 1.5, 4), (3.5, .5, 2)], [(0, .5, 1), (.5, .5, 2), (1, .5, 3), (1.5, .5, 1), (2, .5, 6), (2.5, .5, 5), (3, .5, 3), (3.5, .5, 1)], [(0, 1, 4), (1, .5, 3), (1.5, .5, 1), (2, 1.5, -1), (3.5, .5, 1)],
            [(0, .5, 0), (.5, .5, 2), (1, .5, 4), (1.5, .5, 7), (2, .5, 9), (2.5, .5, 8), (3, .5, 7), (3.5, .5, 4)], [(0, 1, 5), (1, .5, 7), (1.5, .5, 9), (2, 1, 7), (3, .5, 5), (3.5, .5, 4)], [(0, .5, 3), (.5, .5, 4), (1, .5, 5), (1.5, .5, 3), (2, .5, 6), (2.5, .5, 5), (3, .5, 3), (3.5, .5, 1)], [(0, 1, 2), (1, .5, 1), (1.5, .5, -1), (2, 2, 0)]]
    for k in range(N - 1):
        q = k * 4; d = prog[k % 8]
        if B['kraken'] <= k < B['plan']:                                                     # the kraken: stomping low brass
            for x, g in ((0, 0), (.75, 0), (1.5, 1), (2, 0), (2.75, -1), (3.25, 0)): lb.chord(q + x, .5, [s.deg(g, -1), s.deg(g, -2)], 116); tb.n(q + x, .5, s.deg(g, -2), 118)
            og.chord(q, 3.9, [s.deg(g, 0) for g in (0, 2, 4)] + [s.deg(0, 1)], 88); dr.pattern([k], 16, {41: 'x..x..x.x..x.x..', 49: ('x' if k == B['kraken'] else '.') + '.' * 15, 38: '....x.......x.xx'}, 104); continue
        if B['plan'] <= k < B['peek'] + 1 or B['drift'] <= k < B['where']:                     # tiptoe
            wind = k >= B['drift']
            for x in range(4): pz.n(q + x, .3, s.deg(d + (0, 4)[x % 2], -1), 104); pz.chord(q + x + .5, .2, s.voice(d, 62), 78, .004)
            for i, (x, l, g) in enumerate(tune[k % 8]):
                if i % 2 == 0 or wind: cl.n(q + x, min(l, .4), s.deg(g, 0), 96); (fi.n(q + x, l * .9, s.deg(g, 1), 88) if wind else None)
            bs.n(q, .8, s.deg(d, -2), 100); bs.n(q + 2, .8, s.deg(d + 4, -3), 96); dr.pattern([k], 16, {37: 'x...x...x...x...', 42: '..x...x...x...x.', 36: 'x.......x.......'} if not wind else {36: 'x.x...x.x.x...x.', 45: '....x..x....x.xx', 42: 'x.x.x.x.x.x.x.x.'}, 82)
            if wind: st.chord(q, 3.95, s.voice(d, 62 + (k - B['drift']) * 2), 78 + (k - B['drift']) * 10)
            continue
        if B['where'] <= k < B['end']:                                                        # lost: a tired whistle
            for x, l, g in tune[(k * 2 + 1) % 8]:
                if l >= .5 and x in (0, 1, 2): wh.n(q + x, l + .4, s.deg(g, 0), 92)
            st.chord(q, 3.95, s.voice((5, 4)[k % 2], 60), 78); bs.n(q, 3.6, s.deg((5, 4)[k % 2], -3), 96); continue
        for x, g in ((0, 0), (1, 4), (2, 0), (3, 4)): tb.n(q + x, .55, s.deg(d + g, -2 if g == 0 else -3), 112); bs.n(q + x, .6, s.deg(d + g, -2 if g == 0 else -3), 96)       # full jig
        for x in range(4): ac.chord(q + x + .5, .28, s.voice(d, 62), 98)
        for x, l, g in tune[k % 8]: fi.n(q + x, l * .92, s.deg(g, 1), 108); ac.n(q + x, l * .9, s.deg(g, 0), 92)
        if k >= B['peek']:
            for x, l, g in tune[k % 8]: wh.n(q + x, l * .9, s.deg(g, 2), 74)
        dr.pattern([k], 16, {36: 'x.......x.......', 38: '....x.......x..x', 54: '..x...x...x...x.', 42: 'x.xxx.xxx.xxx.xx', 39: '....x.......x...'}, 92, humanize=4)
    s.cue(B['kraken'] * 4 - 2, 'reverse', beats=2, amp=.12); s.cue(B['kraken'] * 4, 'impact', amp=.3); s.cue((B['peek'] + 1) * 4, 'riser', beats=2, amp=.08); s.cue(B['where'] * 4, 'sub', amp=.25)
    e = (N - 1) * 4; ac.chord(e, 1.2, s.voice(0, 66), 104); fi.n(e, 1.2, s.deg(7, 1), 108); tb.n(e, 1, s.deg(0, -2), 116); dr.n(e, .5, 49, 96)
    return s.render(dur, fade_out=.6)
