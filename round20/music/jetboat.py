"""Flight of the Bumblebee (Rimsky-Korsakov, 1900) at boat race speed: strings, clarinet and xylophone over a train-beat kit. Everything hangs in
the air on a harp for the slow motion, a pizzicato wobble while the duck swims, then the bee comes back for the run on foils and does not trip."""
from music import *
A5 = 81
def song(dur, c):
    s = Song.fit(c['same'], 12, 152, key='A', minor=True); b = s.beat_at; meet, why, duck, foils, same, cut, end = (b(c[k]) for k in ('meet', 'why', 'duck', 'foils', 'same', 'cut', 'end')); E = b(dur)
    vn = s.part('violins', 40, 106, 44, 34); fd = s.part('fiddle', 110, 74, 34, 30); cl = s.part('clarinet', 71, 96, 80, 34); xy = s.part('xylo', 13, 84, 92, 28); pz = s.part('pizz', 45, 112, 58, 34); bs = s.part('bass', 32, 116, 64, 10); hp = s.part('harp', 46, 108, 72, 50); st = s.part('strings', 48, 88, 50, 48); br = s.part('brass', 61, 100, 54, 34); fg = s.part('bassoon', 70, 104, 50, 30); gt = s.part('guitar', 24, 88, 84, 24)
    dr = s.drums(KIT_STANDARD, 116, 20); q = .25
    M1 = [76,77,76,75]*4 + [76,75,74,73,72,77,76,75] + [76,75,74,73,72,73,74,75]; M2 = [p + 5 for p in M1]; M3 = [76,75,74,73,72,73,74,75]*2 + [76,77,78,79,80,79,78,77]*1 + [76,75,74,73,74,75,76,77]
    DN = [88 - i for i in range(16)]; TUNE = DN + [72 + [0,-1,-2,-1][i % 4] for i in range(16)] + M1 + M2 + M1 + M3
    BASS = [(45, [57,60,64])]*4 + [(45, [57,60,64])]*8 + [(50, [57,62,65])]*8 + [(45, [57,60,64])]*8 + [(40, [56,59,64])]*4 + [(45, [57,60,64])]*4
    def bee(x0, x1, start=0, full=True):
        i = 0
        while x0 + i*q < x1 - .05:
            x = x0 + i*q; p = TUNE[(start + i) % len(TUNE)]; a = 112 if i % 4 == 0 else 92; vn.n(x, q*.95, p, a); cl.n(x, q*.95, p - 12, a - 6)
            if full: fd.n(x, q*.95, p, a - 14); xy.n(x, q*.9, p + 12, a - 20)
            if i % 2 == 0:
                r, ch = BASS[((start + i)//4) % len(BASS)]; h = i % 4 == 0
                if h: bs.n(x, .42, r - (12 if (i//4) % 2 else 0) + (12 if r - 12 < 33 and (i//4) % 2 else 0), 114); dr.n(x, .2, KICK, 112)
                else: gt.chord(x, .2, [k + 12 for k in ch], 96); dr.n(x, .2, SNARE, 94 if full else 70); full and br.chord(x, .16, ch, 78)
            dr.n(x, .1, SNARE if full else RIM, 46 if i % 2 else 34); i % 2 == 0 and dr.n(x, .1, HHC, 74)
            i += 1
    # hook: the bee, then the boat leaves the water: a run up into nothing
    fl = b(1.45); fl = round(fl*4)/4; dr.n(0, 2, CRASH, 104); bee(0, fl, 32, True); n = int((b(3.0) - fl)*4)
    for i in range(n): x = fl + i*q; p = 69 + int(i*24/max(1, n)); vn.n(x, q, p, 112); cl.n(x, q, p, 100); xy.n(x, q, p + 12, 92); st.n(x, q, p - 12, 90); dr.n(x, .1, SNARE, 60 + 40*i//max(1, n))
    dr.n(fl + n*q, 2, SPLASH, 104)
    # the calm driver: a bassoon stroll
    x0 = np.ceil(meet*2)/2; W = [(0, 57), (.5, 60), (1, 64), (2, 63), (3, 62), (3.5, 60), (4, 59), (5, 56), (6, 57), (6.5, 57), (7, 52)]
    for x, p in W:
        if x0 + x < why - .3: fg.n(x0 + x, .4, p, 114); pz.n(x0 + x, .3, p + 12, 92)
    for i in range(int(why - x0)): bs.n(x0 + i, .4, [45, 40][i % 2], 100); pz.chord(x0 + i + .5, .2, [69, 72, 76], 92); dr.n(x0 + i + .5, .1, RIM, 78); dr.n(x0 + i, .1, SHAKER, 74)
    # slow motion: harp and strings climb by half steps as the nose does
    m = max(2, int(duck - why)); [hp.n(why + i*.5, 1.2, [57, 64, 69, 72, 76, 81][i % 6] + min(5, i//6), 104 + i % 3*4) for i in range(m*2)]; [st.chord(why + i*4, 4, [45 + min(5, i*2), 57 + min(5, i*2), 60 + min(5, i*2), 64 + min(5, i*2)], 92) for i in range(m//4 + 1)]; [dr.n(why + i, .2, TOML, 84 if i % 2 == 0 else 62) for i in range(m)]
    vn.expr(why, duck, 40, 120); [vn.n(why + m/2 + i*q, q, 76 + (i % 2) + i//8, 60 + i) for i in range(m*2)]; vn.cc.append((duck - .05, 11, 115))
    # splash, then a small wet wobble
    sp = b(c['duck'] + 1.55); [pz.n(sp + .75 + i*.5, .3, p, 108) for i, p in enumerate([64, 68, 71, 76, 71, 76, 80, 76][:max(1, int((foils - sp - .75)*2))])]; fg.n(sp + .1, .5, 33, 110); [bs.n(sp + 1 + i, .4, 40, 96) for i in range(int(foils - sp - 1))]
    # workshop: pizzicato ladder and a snare roll into the run
    f0 = np.ceil(foils); m = int(same - f0)
    for i in range(m):
        k = i/max(1, m); r = 45 + (i//2) % 4; bs.n(f0 + i, .4, r - 5*(i % 2), 104); [pz.n(f0 + i + j*q, .2, [57, 60, 64, 69][j] + (i//2) % 4, 96 + int(20*k)) for j in range(4)]; gt.chord(f0 + i + .5, .2, [69 + (i//2) % 4, 72 + (i//2) % 4, 76 + (i//2) % 4], 84); dr.n(f0 + i, .2, KICK, 96); dr.n(f0 + i + .5, .1, HHC, 80)
        if k > .5: [dr.n(f0 + i + j*q, .1, SNARE, int(30 + 80*k + (8 if j == 0 else 0))) for j in range(4)]; cl.n(f0 + i, 1, 64 + i - m//2, 96)
    [vn.n(same - 1 + j*.125, .125, 80 + j, 90 + 3*j) for j in range(8)]
    # the run, all the way through the dead engine
    dr.n(same, 2, CRASH, 116); stop = np.floor(end - same) + same; bee(same, stop, 32, True); dr.n(round(cut - same) + same, 2, CRASH, 100); [st.chord(same + 8*i, 7.8, [57, 60, 64] if i % 2 == 0 else [57, 62, 65], 80) for i in range(int((stop - same)/8) + 1) if same + 8*i < stop - 2]
    for i, p in enumerate([76, 77, 78, 79, 80]): vn.n(stop + i*q, q, p, 116); cl.n(stop + i*q, q, p - 12, 104); xy.n(stop + i*q, q, p + 12, 92)
    f = stop + 5*q; [q_.chord(x, d, ch, 116) for x, d in ((f, .3), (f + 1, .3), (f + 2, 2.2)) for q_, ch in ((br, [57, 61, 64, 69]), (vn, [69, 73, 76, 81]), (st, [57, 61, 64, 69]))]; [(bs.n(x, .5, p, 118), dr.n(x, .2, KICK, 118), dr.n(x, .2, SNARE, 108), dr.n(x, 1.5, CRASH, 106)) for x, p in ((f, 33), (f + 1, 40), (f + 2, 33))]
    a = s.render(dur, fade_out=.35); t = np.arange(len(a))/SR; return a*(10**(np.interp(t, [c['why'] + .2, c['why'] + .2 + .5, c['foils'] + 2, c['foils'] + 2 + .3], [0, 3, 3, 0])/20))[:, None]   # the quiet part a bit louder
