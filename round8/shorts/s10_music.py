"""Music for short 10: an original flamenco rumba at 126 bpm over the Andalusian cadence Am G F E (E Phrygian,
ending on E major). A nylon guitar plays the rumba strum (muted golpe on 2 and 4) with rasgueado rolls into
each shot, a second nylon guitar plays the melody, an acoustic bass plays the tumbao, and palmas, cajón and a
shaker keep time. One sound is tied to the picture: the plane's propeller, whose pitch follows the logged
throttle and whose level follows the real camera distance (silent in the wide shots)."""
import os, sys, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import numpy as np
import music as Mu

SR = Mu.SR
NN = {'C': 0, 'C#': 1, 'D': 2, 'D#': 3, 'E': 4, 'F': 5, 'F#': 6, 'G': 7, 'G#': 8, 'A': 9, 'A#': 10, 'B': 11}
def nm(s): return 12 * (int(s[-1]) + 1) + NN[s[:-1]]
PROG = ['Am', 'G', 'F', 'E']
VOX = {'Am': [45, 52, 57, 60, 64], 'G': [43, 47, 50, 55, 59, 67], 'F': [41, 48, 53, 57, 60, 65], 'E': [40, 47, 52, 56, 59, 64]}
ROOT = {'Am': 45, 'G': 43, 'F': 41, 'E': 40}
# melody, one line per bar in eighths: a note, '-' holds the one before, '_' rests
MA = ['E5 - D5 C5 B4 C5 A4 -', 'D5 - C5 B4 A4 B4 G4 -', 'C5 - B4 A4 G4 A4 F4 -', 'E4 F4 G#4 A4 B4 C5 B4 -']
MB = ['A5 - G5 F5 E5 - C5 -', 'B4 - D5 G5 F5 - E5 D5', 'C5 - A4 C5 F5 E5 D5 C5', 'B4 C5 B4 A4 G#4 - E4 -']
MC = ['E5 E5 _ E5 F5 E5 D5 C5', 'D5 D5 _ D5 E5 D5 C5 B4', 'C5 C5 _ C5 D5 C5 B4 A4', 'G#4 A4 B4 C5 D5 C5 B4 G#4']

def mix(dur, shot_t, BEAT, thr_f=None, spd_f=None, near_f=None):
    s = Mu.Song(60 / BEAT, 'E', True)
    gtr = s.part('rumba', 24, vol=98, pan=46, rev=40)
    gtr2 = s.part('rumba2', 24, vol=70, pan=84, rev=46)
    lead = s.part('lead', 24, vol=112, pan=64, rev=58)
    bas = s.part('bass', 32, vol=104, pan=64, rev=12)
    dr = s.drums(Mu.KIT_STANDARD, vol=104, rev=30)
    b = [int(round(x / BEAT)) for x in shot_t]; Bb = [x // 4 for x in b]; bars = Bb[-1]
    print('music bars', Bb)

    def strum(part, bar0, nbars, vel=84, sparse=False):
        for k in range(nbars):
            ch = VOX[PROG[(bar0 + k) % 4]]
            for q in range(8):
                beat = (bar0 + k) * 4 + q * 0.5
                if q in (2, 6): part.chord(beat, 0.07, ch[-4:], vel - 8, strum=0.004); continue     # golpe: muted slap
                if sparse and q not in (0, 3, 4): continue
                up = q % 2 == 1; v = vel + (14 if q == 0 else 8 if q == 4 else 0) - (10 if up else 0)
                part.chord(beat, 0.42, ch[::-1] if up else ch, v, strum=0.008 if up else 0.012)
    def rasg(part, bar, vel=96):
        """a rasgueado roll over the last beat of `bar`, into the next chord."""
        ch = VOX[PROG[(bar + 1) % 4]]
        for r in range(6): part.chord(bar * 4 + 3 + r / 6, 0.15, ch if r % 2 == 0 else ch[::-1], vel - 14 + r * 3, strum=0.004)
    def melody(lines, bar0, nbars, idx0=0, vel=96, octave=0):
        for k in range(nbars):
            toks = lines[(idx0 + k) % len(lines)].split()
            for q, tk in enumerate(toks):
                if tk in ('-', '_'): continue
                h = 1
                while q + h < len(toks) and toks[q + h] == '-': h += 1
                lead.n((bar0 + k) * 4 + q * 0.5, 0.5 * h - 0.04, nm(tk) + 12 * octave, vel + (8 if q % 4 == 0 else 0))
    def tumbao(bar0, nbars, vel=100):
        for k in range(nbars):
            r = ROOT[PROG[(bar0 + k) % 4]] - 12; base = (bar0 + k) * 4
            bas.n(base, 0.9, r, vel + 8); bas.n(base + 1.5, 0.45, r, vel); bas.n(base + 2.5, 0.45, r + 7, vel - 6); bas.n(base + 3, 0.9, r + 12 if r < 33 else r + 7, vel)
    PERC = {Mu.KICK: 'x......xx.......', Mu.RIM: '....x.......x...', Mu.CLAP: '..x...x...x...x.', Mu.SHAKER: 'x.x.x.x.x.x.x.x.'}
    PERC_FULL = {Mu.KICK: 'x......xx.....x.', Mu.RIM: '....x..x....x...', Mu.CLAP: '..x.x.x...x.x.x.', Mu.SHAKER: 'xxxxxxxxxxxxxxxx', Mu.CONGA_L: '...x.......x....'}
    PERC_LIGHT = {Mu.CLAP: '..x...x...x...x.', Mu.SHAKER: 'x.x.x.x.x.x.x.x.'}
    def perc(bar0, bar1, pat, vel=92): dr.pattern(range(bar0, bar1), 16, pat, vel=vel, humanize=5)
    def roll(bar, vel=96): dr.pattern([bar], 16, {Mu.RIM: '............xxxx', Mu.CLAP: '............x.x.', Mu.KICK: '............x..x'}, vel=vel)
    def cut(k, vel=100):
        if k > 0: rasg(gtr, Bb[k] - 1, vel); roll(Bb[k] - 1, vel - 6)
        dr.pattern([Bb[k]], 16, {Mu.CRASH: 'x...............', Mu.KICK: 'x...............'}, vel=vel - 18)

    # 0 hook: straight in on the rumba and the melody
    strum(gtr, Bb[0], Bb[1] - Bb[0]); tumbao(Bb[0], Bb[1] - Bb[0]); perc(Bb[0], Bb[1], PERC); melody(MA, Bb[0], Bb[1] - Bb[0])
    # 1 the textbook formula: theme continues, second guitar comes in
    cut(1); n = Bb[2] - Bb[1]; strum(gtr, Bb[1], n); strum(gtr2, Bb[1], n, 66, sparse=True); tumbao(Bb[1], n); perc(Bb[1], Bb[2], PERC); melody(MA, Bb[1], n, 3)
    # 2 it gets less: the band drops to palmas, guitar and bass, melody low
    cut(2, 90); n = Bb[3] - Bb[2]; strum(gtr, Bb[2], n, 74, sparse=True); tumbao(Bb[2], n, 90); perc(Bb[2], Bb[3], PERC_LIGHT, 86); melody(MC, Bb[2], n, 2, 88, octave=-1)
    # 3 83 m: everything back
    cut(3); n = Bb[4] - Bb[3]; strum(gtr, Bb[3], n); strum(gtr2, Bb[3], n, 66, sparse=True); tumbao(Bb[3], n); perc(Bb[3], Bb[4], PERC); melody(MB, Bb[3], n, 1)
    # 4 the fix learns K: high theme, full percussion
    cut(4, 104); n = Bb[5] - Bb[4]; strum(gtr, Bb[4], n, 88); strum(gtr2, Bb[4], n, 70, sparse=True); tumbao(Bb[4], n, 104); perc(Bb[4], Bb[5], PERC_FULL); melody(MB, Bb[4], n, 0, 100)
    # 5 banks harder on purpose
    cut(5); n = Bb[6] - Bb[5]; strum(gtr, Bb[5], n, 88); strum(gtr2, Bb[5], n, 70, sparse=True); tumbao(Bb[5], n, 104); perc(Bb[5], Bb[6], PERC_FULL); melody(MA, Bb[5], n, 1, 100)
    # 6 the circle comes out right: the top of the song
    cut(6, 106); n = Bb[7] - Bb[6]; strum(gtr, Bb[6], n, 92); strum(gtr2, Bb[6], n, 74); tumbao(Bb[6], n, 106); perc(Bb[6], Bb[7], PERC_FULL, 96); melody(MC, Bb[6], n, 0, 104)
    # 7 credit: one more pass of the theme, then the cadence lands on E
    cut(7); n = bars - 1 - Bb[7]; strum(gtr, Bb[7], n, 84); tumbao(Bb[7], n); perc(Bb[7], bars - 1, PERC, 88); melody(MA, Bb[7], n, 0, 94)
    last = (bars - 1) * 4; E = VOX['E']
    for r in range(8): gtr.chord(last - 1 + r / 8, 0.12, E if r % 2 == 0 else E[::-1], 80 + r * 3, strum=0.004)
    gtr.chord(last, 3.6, E, 104, strum=0.03); gtr2.chord(last, 3.6, E, 80, strum=0.04); lead.n(last, 3.4, nm('E5'), 100); bas.n(last, 3.2, 28, 110)
    dr.pattern([bars - 1], 16, {Mu.KICK: 'x...............', Mu.CRASH: 'x...............', Mu.CLAP: 'x...............'}, vel=100)
    mus = s.render(dur)

    n = len(mus); tf = np.arange(n) / SR; fx = np.zeros((n, 2)); rng = np.random.default_rng(10)
    if thr_f is not None:
        fr_ = np.arange(len(thr_f)) / 30
        th = np.interp(tf, fr_, thr_f); sp = np.interp(tf, fr_, spd_f); d = np.interp(tf, fr_, near_f)
        f0 = 95 + 210 * th + 2.0 * sp
        ph = np.cumsum(f0) / SR * 2 * math.pi
        buzz = sum(np.sin(h * ph + 0.4 * h) / h ** 1.1 for h in range(1, 9))
        from scipy.signal import butter, sosfilt
        hiss = sosfilt(butter(2, [800, 3500], 'bandpass', fs=SR, output='sos'), rng.standard_normal(n))
        lvl = np.where(d > 0, np.clip(9.0 / np.maximum(d, 4.0), 0, 1.4), 0) * (0.35 + 0.65 * th)
        lvl = np.convolve(lvl, np.ones(2400) / 2400, 'same')
        fx += ((buzz * 0.02 + hiss * 0.011) * lvl)[:, None] * [1.0, 0.92]
    env = np.clip(np.minimum(tf / 0.2, (dur - tf) / 1.0), 0, 1)
    return Mu.master_bus(mus * 0.92 + fx * env[:, None])

if __name__ == '__main__':
    import soundfile as sf
    BEAT = 60 / 126; st = [0, 171, 342, 513, 684, 913, 1084, 1313, 1542]
    x = mix(1542 / 30, [a / 30 for a in st], BEAT); sf.write('/tmp/s10_music.wav', x, SR); print('wrote /tmp/s10_music.wav', x.shape)
