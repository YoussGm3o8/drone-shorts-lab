"""A sideways habanera: marimba and steel drum over an upright bass that keeps stepping off the beat. Stops dead when the wind takes the plane, comes back as a carnival when it lands into the wind."""
from music import *
def song(dur, c):
    s = Song.fit(c['turn'], 14, 124, key='G'); b = s.beat_at; N = int(np.ceil(b(dur) / 4)) + 1; X = lambda k: b(c[k])
    ma = s.part('marimba', 12, 100, 70, 36); sd = s.part('steel', 114, 74, 50, 48); ba = s.part('bass', 32, 112, 62, 10); ac = s.part('accordion', 21, 56, 90, 36); tp = s.part('trumpets', 56, 80, 48, 34); gt = s.part('guitar', 24, 66, 34, 28); dr = s.drums(KIT_STANDARD, 100, 26); pc = s.drums(KIT_BRUSH, 90, 30)
    R = [43, 43, 48, 50, 43, 40, 45, 50]; CH = [[59, 62, 67], [59, 62, 65], [60, 64, 67], [60, 62, 66], [59, 62, 67], [59, 64, 67], [57, 60, 64], [57, 60, 66]]
    M = [[7, 0, 11, 7, 12, 0, 11, 7], [5, 0, 4, 5, 11, 0, 7, 5], [9, 0, 12, 9, 16, 0, 12, 9], [6, 0, 9, 6, 12, 0, 11, 9], [7, 0, 11, 7, 14, 0, 12, 11], [4, 0, 7, 4, 11, 0, 9, 7], [9, 0, 12, 9, 14, 0, 12, 9], [11, 0, 9, 0, 6, 0, 9, 11]]
    calm, gust, top, skid, far, turn, stop, end = [X(k) for k in ('calm', 'gust', 'top', 'skid', 'far', 'turn', 'stop', 'end')]; hit = b(c['far'] + 4.1); slip = b(c['far'] + 2.2); td = b(c['stop'] + 2.6)
    for k in range(N):
        q = k * 4; i = k % 8
        for x in range(8):
            y = q + x * .5
            if slip <= y < turn - .55 or y >= b(dur) - .3: continue
            quiet = calm <= y < gust; lab = top <= y < skid; full = y >= turn - .55; v = 104 if full else 62 if quiet else 78 if lab else 88
            if x in (0, 3, 4, 6): ba.n(y, .45, R[i] + (0 if x in (0, 4) else 7), v + 4)        # habanera
            if M[i][x]:
                ma.n(y, .4, 67 + M[i][x], v)
                if not quiet: ma.n(y + .25, .2, 67 + M[i][x], v - 26)
                if full: sd.n(y, .5, 79 + M[i][x], 84); tp.n(y, .3, 67 + M[i][x], 82)
            if x in (1, 3, 5, 7): gt.chord(y, .22, CH[i], v * (.7 if quiet else .85), strum=.01)
            if x == 0 and not quiet: ac.chord(y, 3.6, CH[i], 60 if not full else 74)
            pc.n(y, .1, HHC, 46 + 18 * (x % 2)); 
            if not quiet:
                if x in (0, 3): dr.n(y, .2, KICK, v)
                if x in (2, 6): dr.n(y, .2, RIM if not full else SNARE, v - 6)
                if x == 7 or full and x == 5: dr.n(y, .2, TOMH, v - 14)
                if full: dr.n(y + .25, .1, 82, 70)
    # the slide off the runway: a rising tremolo that stops at the thud, then two sad notes
    st = s.part('strings', 44, 78, 64, 50); u = slip
    while u < hit - .1: f = (u - slip) / (hit - slip); st.chord(u, .24, [62 + int(6 * f), 65 + int(6 * f), 68 + int(6 * f)], 46 + 52 * f); dr.n(u, .1, SNARE, 26 + 58 * f); u += .25
    tb = s.part('trombone', 57, 92, 60, 30); tb.n(hit + .55, .8, 50, 84); tb.n(hit + 1.4, 1.5, 43, 90); s.cue(turn - .5, 'reverse', beats=1.5, amp=.05)
    [dr.n(z, 2, CRASH, w) for z, w in ((gust, 84), (skid, 84), (turn, 108), (td, 100), (end, 96))]
    a = np.asarray(s.render(dur, fade_out=1.0)).copy()
    return a * np.interp(np.arange(len(a)) / 48000, [0, c['calm'] - .1, c['calm'] + .3, c['gust'], c['gust'] + .3, c['top'], c['far'], c['far'] + 4.0, c['turn'], c['end'], dur], [1.15, 1.15, 1.0, 1.0, 1.25, 1.2, 1.25, 1.2, 1.25, 1.2, 1.1])[:, None]
