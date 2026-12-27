"""Dance of the Little Swans (Tchaikovsky, Swan Lake, 1876). A stately try that falls to pieces with the first boats (bassoon and oboe trip, the brass
bumps in), a small pizzicato sketch for the fix, then the real dance with strings, harp and timpani and a major chord for the fountains."""
from music import *
def song(dur, c):
    s = Song.fit(c['rows'], 12, 104, key='F#', minor=True); b = s.beat_at; fail, low, fix, slide, rows, ring, rings, fin, high = (b(c[k]) for k in ('fail', 'low', 'fix', 'slide', 'rows', 'ring', 'rings', 'fin', 'high')); E = b(dur)
    ob = s.part('oboe', 68, 108, 50, 40); fl = s.part('flute', 73, 92, 78, 40); fg = s.part('bassoon', 70, 104, 58, 34); pz = s.part('pizz', 45, 112, 60, 38); vn = s.part('violins', 48, 104, 42, 46); lo = s.part('low', 43, 108, 74, 34); hp = s.part('harp', 46, 104, 88, 52); br = s.part('horns', 60, 96, 40, 46); tb = s.part('tuba', 58, 104, 70, 34); gl = s.part('bells', 9, 78, 92, 46); tp = s.part('timp', 47, 104, 64, 40)
    dr = s.drums(KIT_ORCH if 'KIT_ORCH' in globals() else KIT_STANDARD, 96, 30)
    # the tune, eighths. Two bar pairs: (beat, length, note), 4 beats a bar
    A = [(0, .5, 73), (1, .5, 73), (2, .5, 73), (3, .5, 73), (3.5, .5, 74), (4, .5, 76), (4.5, .5, 74), (5, .5, 73), (5.5, .5, 71), (6, .5, 73), (7, .5, 69), (7.5, .5, 71)]
    A2 = [(0, .5, 73), (1, .5, 73), (2, .5, 73), (3, .5, 73), (3.5, .5, 74), (4, .5, 76), (4.5, .5, 74), (5, .5, 73), (5.5, .5, 71), (6, .5, 69), (6.5, .5, 68), (7, .8, 66)]
    B = [(0, .9, 81), (1, .5, 78), (1.5, .5, 80), (2, .9, 81), (3, .5, 78), (3.5, .5, 80), (4, .5, 81), (4.5, .5, 80), (5, .5, 78), (5.5, .5, 76), (6, .5, 74), (6.5, .5, 73), (7, .5, 71), (7.5, .5, 68)]
    C = [(0, .9, 76), (1, .5, 73), (1.5, .5, 74), (2, .9, 76), (3, .5, 73), (3.5, .5, 74), (4, .5, 76), (4.5, .5, 74), (5, .5, 73), (5.5, .5, 71), (6, .5, 69), (6.5, .5, 68), (7, .8, 66)]
    HA = [(42, [54, 57, 61])]*4 + [(47, [54, 59, 62]), (49, [53, 56, 61]), (42, [54, 57, 61]), (49, [53, 56, 61])]
    HB = [(50, [54, 57, 62]), (50, [54, 57, 62]), (42, [54, 57, 61]), (42, [54, 57, 61]), (47, [54, 59, 62]), (49, [53, 56, 61]), (42, [54, 57, 61]), (49, [53, 56, 61])]
    SEQ = [(A, HA), (A2, HA), (B, HB), (C, HB)]
    def dance(x0, x1, start, parts, bass=True, vel=104, oct=()):
        i = 0
        while x0 + i*8 < x1 - .1:
            T, H = SEQ[(start + i) % 4]
            for x, d, p in T:
                if x0 + i*8 + x < x1 - .1:
                    for q in parts: q.n(x0 + i*8 + x, d*.62, p, vel + (8 if x % 4 == 0 else 0))
                    for q in oct: q.n(x0 + i*8 + x, d*.62, p + 12, vel - 14)
            if bass:
                for k in range(8):
                    x = x0 + i*8 + k
                    if x < x1 - .1: r, ch = H[k]; fg.n(x, .34, r + 12, 98); lo.n(x, .34, r, 92); pz.chord(x + .5, .2, ch, 84) if x + .5 < x1 else 0
            i += 1
    # first try: starts proper, then notes go missing, the brass sits on wrong ones
    dance(0, fail + 1.0, 0, [ob], vel=100); x = fail + 1.0
    W = [(0, .5, 73), (1, .5, 73), (1.75, .5, 72), (2.75, .5, 73), (3.25, .5, 75), (4.25, .5, 76), (4.5, .5, 73), (5.25, .5, 70), (6.25, .5, 72), (6.75, .5, 68), (7.5, .8, 65)]
    for k, d, p in W:
        if x + k < low - .4: ob.n(x + k, d*.6, p, 104); k > 3 and fl.n(x + k + .22, d*.6, p + 11, 84)
    for i in range(int(low - x)):
        if i % 2 == 0: fg.n(x + i + (.12 if i > 2 else 0), .3, [54, 49, 53, 48, 52][(i//2) % 5], 104)
        if i >= 2: tb.n(x + i + .5, .28, [42, 41, 43, 40, 38, 41][i % 6], 112); br.chord(x + i + .5, .2, [[54, 55], [53, 57, 58], [52, 53]][i % 3], 92); tp.n(x + i + .5, .2, 38, 90)
    [fg.n(low + .1 + i*.5, .48, p, 112) for i, p in enumerate([54, 53, 52])]; tb.n(low + 1.7, 1.3, 39, 116); fg.n(low + 1.7, 1.3, 51, 112)
    # the idea: pizzicato and harp climb while the thrusters are shown
    f0 = np.ceil(fix); n = int(slide - f0)
    for i in range(max(0, n)): pz.n(f0 + i, .3, [42, 45, 49, 54, 57, 61][i % 6], 106); hp.n(f0 + i + .5, .6, [66, 69, 73, 78, 81, 85][i % 6], 98); gl.n(f0 + i + .5, .4, [78, 81, 85, 90, 93, 97][i % 6], 60)
    s0 = np.ceil(slide); m = int(rows - s0)
    for i in range(m):
        r, ch = HA[(i + 8 - m % 8) % 8]; lo.n(s0 + i, .34, r, 92); pz.chord(s0 + i + .5, .2, ch, 92); hp.n(s0 + i, .7, ch[0] + 12, 96); hp.n(s0 + i + .5, .7, ch[2] + 12, 92); fl.n(s0 + i, .5, [73, 74, 76, 78, 80, 81][min(5, i)], 88)
        if i >= m - 2: [tp.n(s0 + i + j*.25, .2, 37, 66 + 14*j + 10*(i - m + 2)) for j in range(4)]
    [hp.n(rows - 1 + j*.125, .5, [61, 66, 69, 73, 78, 81, 85, 90][j], 84 + 4*j) for j in range(8)]
    # the dance
    dr.n(rows, 2, CRASH, 84); F = round(fin - rows) + rows; g = round(ring - rows) + rows; h = round(rings - rows) + rows; dance(rows, F, 0, [ob, fl], vel=108); dance(g, F, 0, [vn], bass=False, vel=100) if (g - rows) % 8 == 0 else None
    k = rows
    while k < F - .1:
        i = int(round(k - rows)); T, H = SEQ[(i//8) % 4]; r, ch = H[i % 8]
        if k >= g: vn.chord(k, .9, [p + 12 for p in ch], 88); hp.n(k, .8, ch[0] + 12, 92); hp.n(k + .5, .8, ch[1] + 24, 88)
        if k >= h: gl.n(k, .4, ch[2] + 24, 74); tp.n(k, .4, 42 if r in (42, 50) else 37, 96 if i % 4 == 0 else 74); br.chord(k, .5, ch, 74); dr.n(k + .5, .1, RIM if 'RIM' in globals() else SNARE, 50)
        k += 1
    # fountains: F sharp major, everybody
    [hp.n(F - 1 + j*.125, .6, [54, 58, 61, 66, 70, 73, 78, 82][j], 92 + 3*j) for j in range(8)]; dr.n(F + round(b(c['fin'] + 1.1) - F), 2, CRASH, 108)
    MJ = [(42, [54, 58, 61]), (42, [54, 58, 61]), (47, [54, 59, 63]), (49, [53, 56, 61]), (42, [54, 58, 61]), (47, [54, 59, 63]), (49, [56, 59, 65]), (42, [54, 58, 61])]
    TM = [(0, .5, 73), (1, .5, 73), (2, .5, 75), (3, .5, 73), (3.5, .5, 75), (4, .5, 78), (4.5, .5, 77), (5, .5, 75), (5.5, .5, 73), (6, .5, 77), (6.5, .5, 80), (7, .5, 78)]
    e = np.floor(E - .2); n = int(e - F) - 2
    for i in range(max(0, n)):
        r, ch = MJ[i % 8]; lo.n(F + i, .45, r, 108); tb.n(F + i, .4, r, 90); tp.n(F + i, .4, 42 if r != 49 else 37, 104 if i % 2 == 0 else 84); vn.chord(F + i, .95, [p + 12 for p in ch], 104); br.chord(F + i + .5, .3, ch, 96); hp.n(F + i, .7, ch[0] + 24, 96); hp.n(F + i + .5, .7, ch[2] + 24, 92)
    for x, d, p in TM + [(8 + a, d, p) for a, d, p in TM]:
        if x < n: [q.n(F + x, d*.8, p + o, v) for q, o, v in ((fl, 12, 108), (ob, 0, 112), (vn, 0, 106), (gl, 12, 82))]
    # a trill on the last card, then the final chord
    q = F + n; [fl.n(q + j*.125, .13, 85 + 2*(j % 2), 84 + 2*j) for j in range(8)]; tp.n(q + .5, .2, 37, 88); tp.n(q + .75, .2, 37, 96)
    for x, d in ((q + 1, 1.8),): vn.chord(x, d, [66, 70, 73, 78], 116); br.chord(x, d, [54, 58, 61], 110); lo.n(x, d, 30, 116); tb.n(x, d, 42, 106); tp.n(x, .6, 42, 116); dr.n(x, 2, CRASH, 110); gl.n(x, 1, 90, 96); ob.n(x, d, 78, 108)
    a = s.render(dur, fade_out=.4); t = np.arange(len(a))/SR; return a*(10**(np.interp(t, [c['rows'] - .4, c['rows'] + .1], [5, 0])/20))[:, None]
