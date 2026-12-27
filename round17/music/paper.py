"""A whistling tune for a paper plane: plucked strings and a ukulele, the tune slides off when the plane turns away, marches when it only keeps level, builds while it steers, and the band lands with the plane. Then a hush for the wrong way throw, and it all lands again."""
from music import *
def song(dur, c):
    hit = c['land'] + 2.75; s = Song.fit(hit, 8, 118, key='G', minor=False, lo=96, hi=140); b = s.beat_at; N = int(np.ceil(b(dur) / 4)) + 1
    pz = s.part('pizz', 45, 104, 50, 34); uk = s.part('uke', 24, 74, 84, 22); wh = s.part('whistle', 78, 88, 62, 44); ba = s.part('bass', 32, 104, 62, 10); br = s.part('brass', 61, 88, 40, 30); gl = s.part('glock', 9, 74, 78, 40); st = s.part('strings', 48, 62, 64, 46); dr = s.drums(KIT_STD if 'KIT_STD' in globals() else 0, 100, 18)
    CH = [(43, [67, 71, 74]), (48, [67, 72, 76]), (50, [66, 69, 74]), (43, [67, 71, 74])]; ME = [[79, 0, 83, 86, 0, 83, 79, 0], [84, 0, 88, 86, 0, 84, 83, 0], [81, 0, 86, 90, 0, 86, 81, 0], [83, 86, 79, 0, 79, 0, 0, 0]]
    one, two, thr, land, back, rnd, end = [b(c[k]) for k in ('one', 'two', 'three', 'land', 'back', 'round', 'end')]; H1, H2 = b(hit), b(c['end'] + 1.9)
    for k in range(int(np.floor(b(0) / 4)), N):
        r, ch = CH[k % 4]
        for x in range(8):
            y = k * 4 + x * .5
            if y < b(0) or y > b(dur) - .5: continue
            if one + 2 <= y < two or H1 - .75 <= y < H1 or back + 1.5 <= y < rnd or H2 - .75 <= y < H2: continue
            full = H1 <= y < back or y >= H2; mid = thr <= y < H1 or rnd <= y < H2; m = ME[k % 4][x]
            pz.n(y, .3, ch[[0, 1, 2, 1][x % 4]] - (12 if x % 4 == 0 else 0), 92 if full else 76)
            if x % 2 == 0: ba.n(y, .7, r if x % 4 == 0 else r + 7, 108 if full or mid else 80) if y >= two or x == 0 else None
            if full or mid or two <= y < thr: uk.chord(y, .25, ch, 84 if x % 2 else 60)
            if m and (full or mid or y < one): wh.n(y, .46, m, 104 if full else 84)
            if full:
                dr.n(y, .2, [KICK, HHC, SNARE, HHC][x % 4], 112 if x % 2 == 0 else 74); dr.n(y + .25, .1, HHC, 50)
                if x in (0, 3): br.chord(y, .35, [n - 12 for n in ch], 92)
                if m: gl.n(y, .4, m + 12, 70)
            elif mid: dr.n(y, .15, RIM if x % 4 == 2 else HHC, 84); (x % 4 == 0) and dr.n(y, .2, KICK, 92)
            elif two <= y < thr: dr.n(y, .12, SNARE, 58 if x % 2 else 78)
        if thr <= k * 4 < H1 - 1 or rnd <= k * 4 < H2 - 1: st.chord(k * 4, 3.9, ch, 70)
    [wh.n(one + i * .5, .5, n, 90 - i * 6) for i, n in enumerate((86, 85, 83, 81))]; pz.n(one + 3, 1, 43, 90)
    for z in (H1, H2): dr.n(z, 2, CRASH, 122); br.chord(z, 1.6, [55, 62, 67, 71], 108); s.cue(z - .1, 'reverse', beats=2, amp=.05); [dr.n(z - 2 + i * .25, .12, SNARE, 60 + 8 * i) for i in range(5)]
    a = np.asarray(s.render(dur, fade_out=.9)).copy()
    return a * np.interp(np.arange(len(a)) / 48000, [0, c['one'], c['two'], c['three'], hit - .3, hit, c['back'], c['back'] + .6, c['round'], c['end'] + 1.6, c['end'] + 1.9, dur], [.7, .7, .6, .75, .95, 1.25, 1.1, .5, .75, 1, 1.3, 1.0])[:, None]
