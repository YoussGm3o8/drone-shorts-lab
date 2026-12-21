"""Music for short 8: an original Quebecois-style reel in D major (fiddle, accordion, guitar boom-chuck, bass,
podorythmie foot tapping and spoons), 116 bpm, the tune running in sixteenths so it moves like a reel.
Two sounds are tied to what is on screen: a wind bed that follows the same gust table the drones fly in, and a quiet
thruster whir that follows the logged side-thruster force while the thruster drone is in view."""
import os, sys, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import numpy as np
import music as Mu

SR = Mu.SR
NN = {'C': 0, 'C#': 1, 'D': 2, 'D#': 3, 'E': 4, 'F': 5, 'F#': 6, 'G': 7, 'G#': 8, 'A': 9, 'A#': 10, 'B': 11}
def nm(s):
    if s == '_': return None
    return 12 * (int(s[-1]) + 1) + NN[s[:-1]]

# the tune: each line is one reel bar (8 eighths); two reel bars make one of our 4-beat bars (sixteenths at 116)
A = """D5 F#5 A5 F#5 D6 A5 F#5 A5
B5 E5 E5 F#5 G5 F#5 E5 D5
D5 F#5 A5 F#5 D6 A5 F#5 A5
B5 G5 E5 C#5 D5 A4 D5 E5
F#5 D5 A4 D5 F#5 A5 D6 B5
A5 F#5 E5 D5 E5 F#5 G5 E5
F#5 A5 D6 C#6 B5 A5 G5 B5
A5 F#5 E5 C#5 D5 D5 D5 _"""
B = """A5 D6 D6 C#6 D6 E6 F#6 D6
E6 C#6 A5 C#6 E6 C#6 A5 C#6
D6 A5 F#5 A5 D6 F#6 E6 D6
C#6 A5 B5 C#6 D6 C#6 B5 A5
B5 G5 G5 F#5 G5 A5 B5 C#6
D6 A5 F#5 D5 F#5 A5 D6 F#6
E6 C#6 A5 C#6 B5 A5 G5 E5
F#5 D5 E5 C#5 D5 D5 D5 _"""
TUNE = {'A': [[nm(x) for x in l.split()] for l in A.split('\n')], 'B': [[nm(x) for x in l.split()] for l in B.split('\n')]}
# chord per reel bar (root, quality)
CH = {'A': ['D', 'Em', 'D', 'A', 'D', 'A', 'G', 'D'], 'B': ['D', 'A', 'D', 'A', 'G', 'D', 'A', 'D']}
CHORD = {'D': (50, [0, 4, 7]), 'Em': (52, [0, 3, 7]), 'A': (45, [0, 4, 7]), 'G': (43, [0, 4, 7])}

def mix(dur, shot_t, BEAT, wind_f=None, thr_f=None):
    s = Mu.Song(60 / BEAT, 'D', False)
    fid = s.part('fiddle', 110, vol=112, pan=58, rev=42)
    fid2 = s.part('fiddle2', 40, vol=70, pan=78, rev=50)
    acc = s.part('accordion', 21, vol=84, pan=74, rev=46)
    gtr = s.part('guitar', 25, vol=86, pan=44, rev=30)
    bas = s.part('bass', 32, vol=104, pan=64, rev=12)
    dr = s.drums(Mu.KIT_STANDARD, vol=112, rev=22)
    b = [int(round(x / BEAT)) for x in shot_t]; Bb = [x // 4 for x in b]; bars = Bb[-1]
    print('music bars', Bb)

    def tune(part, sec, bar0, idx0, nbars, vel=96, step=0.5, legato=0.9):
        """play reel bars idx0.. of section sec starting at our bar bar0 (2 reel bars per our bar)"""
        for k in range(nbars * 2):
            line = TUNE[sec][(idx0 + k) % 8]; beat0 = bar0 * 4 + k * 2
            for q, p in enumerate(line):
                if p is None: continue
                # hold the last note of a phrase when the next slot is a rest
                d = step * (2 if q + 1 < len(line) and line[q + 1] is None else 1)
                accent = 10 if q % 4 == 0 else (4 if q % 2 == 0 else 0)
                part.n(beat0 + q * 0.25, d * legato * 0.5, p, vel + accent)
    def chords(sec, bar0, idx0, nbars):
        return [CH[sec][(idx0 + k) % 8] for k in range(nbars * 2)]
    def boomchuck(bar0, chs, vel=84, bass=True):
        for k, c in enumerate(chs):
            root, iv = CHORD[c]; beat0 = bar0 * 4 + k * 2
            for h in range(2):
                bt = beat0 + h
                if bass: bas.n(bt, 0.45, root - 12 + (7 if h == 1 else 0), vel + 10)
                gtr.chord(bt + 0.5, 0.35, [root + 12 + x for x in iv] + [root + 24], vel, strum=0.012)
                gtr.n(bt, 0.4, root + (7 if h else 0), vel - 6)
    def acc_hold(bar0, chs, vel=70):
        for k, c in enumerate(chs):
            root, iv = CHORD[c]; acc.chord(bar0 * 4 + k * 2, 1.95, [root + 12 + x for x in iv] + [root + 24], vel)
    def acc_bellows(bar0, chs, vel=80):        # accordion on the offbeats, push-pull
        for k, c in enumerate(chs):
            root, iv = CHORD[c]
            for h in range(4): acc.chord(bar0 * 4 + k * 2 + h * 0.5 + 0.25, 0.22, [root + 12 + x for x in iv], vel - (8 if h % 2 else 0))
    HEEL, TOE, SPOON = Mu.KICK, 76, 54          # 76 hi wood block for the toe, tambourine for the spoons
    FEET = {HEEL: 'x.......x.......', TOE: '..x.x.x...x.x.x.'}
    FEET_LIGHT = {HEEL: 'x.......x.......', TOE: '....x.......x...'}
    SPOONS = {SPOON: 'x.xxx.xxx.xxx.xx'}

    # 0 hook (bars 0-1): straight in, fiddle A part, feet, guitar
    tune(fid, 'A', Bb[0], 0, Bb[1] - Bb[0], 100); boomchuck(Bb[0], chords('A', Bb[0], 0, Bb[1] - Bb[0]))
    dr.pattern(range(Bb[0], Bb[1]), 16, FEET, vel=100, humanize=4)
    # 1 the job: rest of the A part, lighter
    n1 = Bb[2] - Bb[1]
    tune(fid, 'A', Bb[1], 4, n1, 92); boomchuck(Bb[1], chords('A', Bb[1], 4, n1), vel=74)
    dr.pattern(range(Bb[1], Bb[2]), 16, FEET_LIGHT, vel=92, humanize=4)
    # 2 leaning takes time: slow, the fiddle drawn out on chord tones, accordion holds
    n2 = Bb[3] - Bb[2]; ch2 = chords('A', Bb[2], 0, n2); acc_hold(Bb[2], ch2, 66)
    for k, c in enumerate(ch2):
        root, iv = CHORD[c]; fid.n(Bb[2] * 4 + k * 2, 1.9, root + 24 + iv[(k % 2) + 1], 78)
        bas.n(Bb[2] * 4 + k * 2, 1.8, root - 12, 80)
    dr.pattern(range(Bb[2], Bb[3]), 16, {HEEL: 'x.......x.......'}, vel=80)
    # 3 gains up, it rocks: tremolo on the dominant, feet stumble, a short riser into the fix
    n3 = Bb[4] - Bb[3]
    for q in range(n3 * 16):
        bt = Bb[3] * 4 + q * 0.25; fid.n(bt, 0.2, 81 if q % 2 == 0 else (80 if (q // 8) % 2 else 82), 78 + (q % 4 == 0) * 12)
    acc_hold(Bb[3], ['A'] * (n3 * 2), 74)
    for k in range(n3 * 2): bas.n(Bb[3] * 4 + k * 2, 1.0, 33, 96); bas.n(Bb[3] * 4 + k * 2 + 1.5, 0.4, 32 if k % 2 else 34, 86)
    dr.pattern(range(Bb[3], Bb[4]), 16, {HEEL: 'x..x...x.x..x...', TOE: '......x.......x.'}, vel=96, humanize=6)
    s.cue(b[4], 'riser', beats=4, amp=0.12)
    # 4 the fix: B part, full band, accordion on the offbeats
    n4 = Bb[5] - Bb[4]; ch4 = chords('B', Bb[4], 0, n4)
    tune(fid, 'B', Bb[4], 0, n4, 104); tune(fid2, 'B', Bb[4], 0, n4, 70); boomchuck(Bb[4], ch4, 86); acc_bellows(Bb[4], ch4, 78)
    dr.pattern(range(Bb[4], Bb[5]), 16, FEET, vel=106, humanize=4)
    dr.pattern([Bb[4]], 16, {Mu.CRASH: 'x...............'}, vel=70)
    # 5 the split: A part again, spoons join
    n5 = Bb[6] - Bb[5]; ch5 = chords('A', Bb[5], 0, n5)
    tune(fid, 'A', Bb[5], 0, n5, 98); boomchuck(Bb[5], ch5, 80); acc_hold(Bb[5], ch5, 60)
    dr.pattern(range(Bb[5], Bb[6]), 16, FEET, vel=100, humanize=4); dr.pattern(range(Bb[5], Bb[6]), 16, SPOONS, vel=74, humanize=6)
    # 6 the comparison: B part, accordion doubles the tune an octave down
    n6 = Bb[7] - Bb[6]; ch6 = chords('B', Bb[6], 2, n6)
    tune(fid, 'B', Bb[6], 2, n6, 106); tune(acc, 'B', Bb[6], 2, n6, 72)
    boomchuck(Bb[6], ch6, 88); dr.pattern(range(Bb[6], Bb[7]), 16, FEET, vel=108, humanize=4); dr.pattern(range(Bb[6], Bb[7]), 16, SPOONS, vel=80, humanize=6)
    # 7 credit: the end of the A part, then the final D
    n7 = bars - Bb[7]
    tune(fid, 'A', Bb[7], 4, n7 - 1, 94); boomchuck(Bb[7], chords('A', Bb[7], 4, n7 - 1), 78)
    dr.pattern(range(Bb[7], bars - 1), 16, FEET_LIGHT, vel=92, humanize=4)
    last = (bars - 1) * 4
    fid.n(last, 3.6, 74, 96); fid2.n(last, 3.6, 86, 60); acc.chord(last, 3.6, [62, 66, 69, 74], 80); gtr.chord(last, 3.5, [50, 57, 62, 66, 69, 74], 84, strum=0.03)
    bas.n(last, 3.0, 38, 100); dr.pattern([bars - 1], 16, {HEEL: 'x...............', TOE: 'x...............'}, vel=104)
    mus = s.render(dur)

    # sounds tied to the picture
    n = len(mus); fx = np.zeros((n, 2)); rng = np.random.default_rng(8)
    tf = np.arange(n) / SR
    if wind_f is not None:      # wind bed, louder with the gust table the drones are flying in
        w = np.interp(tf, np.arange(len(wind_f)) / 30, wind_f)
        g = np.clip((w - 4.0) / 5.0, 0, 1) ** 1.3
        no = rng.standard_normal((n, 2))
        from scipy.signal import butter, sosfilt
        lo = sosfilt(butter(2, [250, 1400], 'bandpass', fs=SR, output='sos'), no, axis=0)
        hi = sosfilt(butter(2, [2500, 6000], 'bandpass', fs=SR, output='sos'), no, axis=0)
        fx += (lo * 0.05 + hi * 0.012) * (0.25 + g)[:, None]
    if thr_f is not None:       # electric duct fan: tone rises with force, only while the thruster drone is in shot
        f = np.interp(tf, np.arange(len(thr_f)) / 30, thr_f)
        a = np.clip(f / 16.0, 0, 1)
        fr = 520 + 900 * a; ph = np.cumsum(fr) / SR * 2 * math.pi
        tone = 0.5 * np.sin(ph) + 0.25 * np.sin(2 * ph + 0.3) + 0.12 * np.sin(3 * ph) + 0.15 * rng.standard_normal(n)
        fx += (tone * 0.035 * a ** 0.8)[:, None] * [0.9, 1.0]
    env = np.clip(np.minimum(tf / 0.4, (dur - tf) / 1.0), 0, 1)
    return Mu.master_bus(mus * 0.9 + fx * env[:, None])
