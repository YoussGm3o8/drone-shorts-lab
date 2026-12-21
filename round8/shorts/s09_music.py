"""Music for short 9: an original surf rock instrumental in E minor at 168 bpm. Tremolo-picked lead guitar with
lots of spring-style reverb, offbeat rhythm guitar stabs, a driving picked bass, a combo organ and a surf two-beat
on the drums with tom rolls into each shot. One sound is tied to the picture: the plane's propeller, whose pitch
follows the logged throttle and airspeed and whose level follows the real camera distance."""
import os, sys, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import numpy as np
import music as Mu

SR = Mu.SR
NN = {'C': 0, 'C#': 1, 'D': 2, 'D#': 3, 'E': 4, 'F': 5, 'F#': 6, 'G': 7, 'G#': 8, 'A': 9, 'A#': 10, 'B': 11}
def nm(s): return None if s == '_' else 12 * (int(s[-1]) + 1) + NN[s[:-1]]
# theme A over Em C D B, theme B over G D Em C / Am Em B B (one line = one bar of quarter notes, each tremolo-picked)
A = ['E5 G5 B5 G5', 'C6 B5 A5 G5', 'A5 F#5 D5 F#5', 'B5 A5 G5 F#5', 'E5 G5 B5 E6', 'C6 B5 A5 C6', 'B5 A5 G5 F#5', 'E5 E5 E5 _']
B = ['G5 B5 D6 B5', 'A5 F#5 D5 F#5', 'G5 E5 B4 E5', 'C5 E5 G5 B5', 'A5 C6 E6 C6', 'B5 G5 E5 G5', 'F#5 A5 D#5 F#5', 'B4 D#5 F#5 _']
TH = {'A': [[nm(x) for x in l.split()] for l in A], 'B': [[nm(x) for x in l.split()] for l in B]}
CH = {'A': ['Em', 'C', 'D', 'B', 'Em', 'C', 'B', 'Em'], 'B': ['G', 'D', 'Em', 'C', 'Am', 'Em', 'B', 'B']}
CHORD = {'Em': (40, [0, 7, 12, 15]), 'C': (36, [0, 7, 12, 16]), 'D': (38, [0, 7, 12, 16]), 'B': (35, [0, 7, 12, 15 + 1]),
         'G': (43, [0, 7, 12, 16]), 'Am': (45, [0, 7, 12, 15])}

def mix(dur, shot_t, BEAT, thr_f=None, spd_f=None, near_f=None):
    s = Mu.Song(60 / BEAT, 'E', True)
    lead = s.part('lead', 27, vol=104, pan=70, rev=90)          # clean electric, drenched
    lead2 = s.part('lead2', 27, vol=60, pan=40, rev=100)
    rhy = s.part('rhythm', 27, vol=84, pan=34, rev=60)
    org = s.part('organ', 17, vol=66, pan=88, rev=50)          # percussive (combo) organ
    bas = s.part('bass', 34, vol=106, pan=64, rev=10)          # picked bass
    dr = s.drums(Mu.KIT_STANDARD, vol=112, rev=34)
    b = [int(round(x / BEAT)) for x in shot_t]; Bb = [x // 4 for x in b]; bars = Bb[-1]
    print('music bars', Bb)

    def trem(part, sec, bar0, idx0, nbars, vel=94, sub=4):
        for k in range(nbars):
            line = TH[sec][(idx0 + k) % 8]
            for q, p in enumerate(line):
                if p is None: continue
                hold = 2 if q + 1 < len(line) and line[q + 1] is None else 1
                for r in range(sub * hold):
                    part.n((bar0 + k) * 4 + q + r / sub, 0.9 / sub, p, vel + (8 if r == 0 else 0) - (r % 2) * 10)
    def chords(sec, idx0, nbars): return [CH[sec][(idx0 + k) % 8] for k in range(nbars)]
    def stabs(bar0, chs, vel=80):          # chk on the offbeats
        for k, c in enumerate(chs):
            root, iv = CHORD[c]
            for h in range(4): rhy.chord((bar0 + k) * 4 + h + 0.5, 0.18, [root + 12 + x for x in iv], vel - (6 if h % 2 else 0), strum=0.006)
    def bassline(bar0, chs, vel=98, walk=True):
        for k, c in enumerate(chs):
            root, _ = CHORD[c]; r = root - 12 if root > 40 else root
            pat = [0, 0, 7, 0, 12, 0, 7, 10] if walk else [0] * 8
            for q in range(8): bas.n((bar0 + k) * 4 + q * 0.5, 0.42, r + pat[q] + 12, vel + (10 if q % 4 == 0 else 0))
    def organ(bar0, chs, vel=70, pulse=False):
        for k, c in enumerate(chs):
            root, iv = CHORD[c]; ps = [root + 24 + x for x in iv[:3]]
            if pulse:
                for h in range(4): org.chord((bar0 + k) * 4 + h, 0.5, ps, vel - (8 if h % 2 else 0))
            else: org.chord((bar0 + k) * 4, 3.9, ps, vel)
    SURF = {Mu.KICK: 'x.....x.x.......', Mu.SNARE: '....x.......x...', Mu.HHC: 'x.x.x.x.x.x.x.x.'}
    DRIVE = {Mu.KICK: 'x.....x.x.....x.', Mu.SNARE: '....x.......x...', Mu.TOML: 'x.xxx.xxx.xxx.xx', Mu.HHO: '..x...x...x...x.'}
    LIGHT = {Mu.KICK: 'x.......x.......', Mu.RIM: '....x.......x...', Mu.HHC: 'x.x.x.x.x.x.x.x.'}
    def fill(bar, vel=100):     # tom roll in the last beat of the bar, into the next shot
        dr.pattern([bar], 16, {Mu.TOMH: '............xx..', Mu.TOMM: '..............x.', Mu.TOML: '...............x', Mu.SNARE: '............x.x.'}, vel=vel)
    def crash(bar, vel=96): dr.pattern([bar], 16, {Mu.CRASH: 'x...............', Mu.KICK: 'x...............'}, vel=vel)
    def sec(bar0, bar1, theme, idx0, drums, vel=96, org_pulse=None, double=False, walk=True):
        n = bar1 - bar0
        if n <= 0: return
        ch = chords(theme, idx0, n); trem(lead, theme, bar0, idx0, n, vel)
        if double: trem(lead2, theme, bar0, idx0, n, vel - 30, sub=2)
        stabs(bar0, ch); bassline(bar0, ch, walk=walk)
        if org_pulse is not None: organ(bar0, ch, pulse=org_pulse)
        dr.pattern(range(bar0, bar1), 16, drums, vel=100, humanize=4)

    # 0 hook: straight in on theme A, full drums
    sec(Bb[0], Bb[1], 'A', 0, DRIVE, 100)
    # 1 text file: theme A continues, lighter kit, organ holds
    fill(Bb[1] - 1); crash(Bb[1]); sec(Bb[1], Bb[2], 'A', 4, LIGHT, 90, org_pulse=False)
    # 2 pieces: theme B, organ pulses on the beat
    fill(Bb[2] - 1); crash(Bb[2]); sec(Bb[2], Bb[3], 'B', 0, SURF, 94, org_pulse=True)
    # 3 the target: back to A, doubled an octave down
    fill(Bb[3] - 1); crash(Bb[3]); sec(Bb[3], Bb[4], 'A', 0, DRIVE, 100, double=True)
    # 4 rate commands: B with the organ, two-beat
    fill(Bb[4] - 1); crash(Bb[4]); sec(Bb[4], Bb[5], 'B', 0, SURF, 98, org_pulse=True, double=True)
    # 5-7 montage: A, a crash on every cut
    for k in (5, 6, 7):
        fill(Bb[k] - 1); crash(Bb[k]); sec(Bb[k], Bb[k + 1], 'A', (k - 5) * 4 % 8, DRIVE, 102, org_pulse=k == 7, double=True)
    # 8 the whole show: stop time for two bars, then B big
    fill(Bb[8] - 1); crash(Bb[8], 104); sb = Bb[8]
    for k in range(2):
        for h in (0, 1.5, 3):
            rhy.chord((sb + k) * 4 + h, 0.4, [52, 59, 64, 67], 92); bas.n((sb + k) * 4 + h, 0.4, 28, 108)
        dr.pattern([sb + k], 16, {Mu.KICK: 'x.....x.....x...', Mu.CRASH: 'x.....x.....x...'}, vel=96)
    trem(lead, 'A', sb, 0, 2, 92)
    sec(sb + 2, Bb[9], 'B', 0, DRIVE, 104, org_pulse=True, double=True)
    # 9 credit: last two bars of A, then the final E with a tremolo slide
    fill(Bb[9] - 1); crash(Bb[9]); n9 = bars - Bb[9]
    sec(Bb[9], bars - 1, 'A', 6, SURF, 96, org_pulse=False)
    last = (bars - 1) * 4
    for r in range(48): lead.n(last + r / 16 * 1.0, 0.06, 76 - (r // 12), 96 - r)
    rhy.chord(last, 3.6, [40, 47, 52, 55, 59, 64], 96, strum=0.03); org.chord(last, 3.6, [64, 67, 71], 74); bas.n(last, 3.2, 28, 110)
    dr.pattern([bars - 1], 16, {Mu.KICK: 'x...............', Mu.CRASH: 'x...............', Mu.TOML: '..x.x.x.........'}, vel=104)
    mus = s.render(dur)

    # the propeller: blade-pass buzz, pitch from throttle and airspeed, level from the camera distance
    n = len(mus); tf = np.arange(n) / SR; fx = np.zeros((n, 2)); rng = np.random.default_rng(9)
    if thr_f is not None:
        fr_ = np.arange(len(thr_f)) / 30
        th = np.interp(tf, fr_, thr_f); sp = np.interp(tf, fr_, spd_f); d = np.interp(tf, fr_, near_f)
        f0 = 95 + 210 * th + 2.0 * sp                    # 2-blade 12 inch prop: 2 x rpm / 60
        ph = np.cumsum(f0) / SR * 2 * math.pi
        buzz = sum(np.sin(h * ph + 0.4 * h) / h ** 1.1 for h in range(1, 9))
        from scipy.signal import butter, sosfilt
        hiss = sosfilt(butter(2, [800, 3500], 'bandpass', fs=SR, output='sos'), rng.standard_normal(n))
        lvl = np.where(d > 0, np.clip(9.0 / np.maximum(d, 4.0), 0, 1.4), 0) * (0.35 + 0.65 * th)
        lvl = np.convolve(lvl, np.ones(2400) / 2400, 'same')
        fx += ((buzz * 0.022 + hiss * 0.012) * lvl)[:, None] * [1.0, 0.92]
    env = np.clip(np.minimum(tf / 0.2, (dur - tf) / 1.0), 0, 1)
    return Mu.master_bus(mus * 0.92 + fx * env[:, None])
