"""Barn dance: banjo and washboard trot in, the doors cut the tune off, a lone fiddle and tuba limp after the body. Banjo plots the second try, one long held fiddle note while the plane is in the gap, then the full hoedown on the far side."""
from music import *
def song(dur, c):
    hit = c['out'] + .55; s = Song.fit(hit, 10, 136, key='G', minor=False, lo=118, hi=156); b = s.beat_at; N = int(np.ceil(b(dur) / 4)) + 1
    bj = s.part('banjo', 105, 108, 44, 18); bj2 = s.part('banjo 2', 105, 80, 84, 22); fd = s.part('fiddle', 110, 100, 72, 34); ba = s.part('bass', 32, 112, 62, 8); tu = s.part('tuba', 58, 104, 60, 16); st = s.part('strings', 48, 64, 60, 46); dr = s.drums(KIT_BRUSH, 112, 14); dk = s.drums(KIT_STANDARD, 100, 14)
    CH = [(43, [55, 59, 62, 67]), (48, [55, 60, 64, 67]), (43, [55, 59, 62, 67]), (50, [54, 57, 62, 66])]; FM = [[79, 81, 83, 79, 86, 83, 79, 83], [84, 83, 84, 88, 91, 88, 84, 88], [86, 83, 79, 83, 86, 88, 86, 83], [81, 78, 81, 84, 86, 84, 81, 78]]
    hk, ht, sl, idea, run, thru, out, end = [b(c[k]) for k in ('hook', 'hit', 'slide', 'idea', 'run', 'thru', 'out', 'end')]; X = b(c['hit'] + .94); H = b(hit); E2 = b(dur - .7)
    for k in range(int(np.floor(b(0) / 4)), N):
        r, ch = CH[k % 4]
        for x in range(8):
            y = k * 4 + x * .5
            if y < b(0) - .01 or y > E2 - .1: continue
            full = y >= H; go = y < X - .2 or idea <= y < thru + .1
            if full or go:
                roll = [ch[0], ch[2], ch[3], ch[1]]; bj.n(y, .3, roll[x % 4] + (12 if x % 4 == 2 else 0), 104 if full else 88); bj.n(y + .25, .22, roll[(x + 2) % 4], 84 if full else 66)
                if x % 2 == 0: ba.n(y, .7, r if x % 4 == 0 else r - 5, 116 if full else 92)
                if not (idea <= y < idea + 2): dr.n(y, .15, SNARE if x % 2 else KICK, 104 if full else 74); dr.n(y + .25, .1, HHC, 54)
            if full:
                fd.n(y, .44, FM[k % 4][x], 108); fd.n(y, .44, FM[k % 4][x] - 5 if x % 2 == 0 else FM[k % 4][x] - 12, 72); dk.n(y, .2, CLAP if x % 2 else KICK, 108); (x % 2) and bj2.chord(y, .2, [n + 12 for n in ch[:3]], 84)
            elif run <= y < thru: dk.n(y, .1, TOML, int(50 + 50 * (y - run) / max(1, thru - run)))
    q = b(c['slide'] + .2); [fd.n(q + x, l, n, 92) for x, l, n in ((0, .9, 74), (1, .9, 73), (2, .9, 72), (3, 2.0, 71))]; [tu.n(q + x, .4, n, 96) for x, n in ((.5, 43), (1.5, 42), (2.5, 41), (3.5, 38))]
    fd.n(thru, H - thru - .1, 86, 82); fd.n(thru, H - thru - .1, 81, 66); st.chord(thru, H - thru - .1, [62, 66, 69], 70); s.cue(H - .05, 'reverse', beats=3, amp=.06); [dk.n(H - 1 + i * .25, .1, SNARE, 74 + 9 * i) for i in range(4)]
    for z in (H, end): dk.n(z, 2, CRASH, 116)
    [f.chord(E2 + x, .3, ch, 116) for f in (bj, fd) for x, ch in ((-.0, [67, 71, 74, 79]),)]; ba.n(E2, .5, 43, 116); dk.n(E2, 2, CRASH, 118); dk.n(E2, .3, KICK, 120)
    a = np.asarray(s.render(dur, fade_out=.45)).copy()
    return a * np.interp(np.arange(len(a)) / 48000, [0, c['hit'] + .8, c['slide'], c['idea'], c['run'], c['thru'] - .05, c['thru'] + .3, hit - .1, hit, dur], [1.0, 1.05, .9, .7, .8, .95, .45, .7, 1.3, 1.2])[:, None]
