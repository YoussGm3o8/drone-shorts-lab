"""Ode to Joy (Beethoven, 1824), sung by the motors: every motor's tone is made from its logged speed, two blades = two pushes of air per turn. The orchestra only joins for the concert, the quad only gets a tuba."""
from music import *
import json, scipy.signal as sg
from pathlib import Path
R = Path(__file__).resolve().parents[1]; B = 60/126
def sing(tag, t0, n, ids, lv, sr=48000):
    'the sound of the motors ids of a log from t0 on, from their revolutions per second'
    d = json.load(open(R/'data'/f'{tag}.json')); N = int(n*sr); t = t0+np.arange(N)/sr; o = np.zeros((N, 2)); r = np.random.default_rng(5)
    for j, i in enumerate(ids):
        x = np.asarray(d['ch'][f'r{i}']); f = 2*np.interp(t, d['t0']+np.arange(len(x))*d['dt'], x)*(1+.0022*(j-1.5)); ph = 2*np.pi*np.cumsum(f)/sr+r.uniform(0, 6)
        w = sum(a*np.sin(k*ph+.4*k*k) for k, a in ((1, 1), (2, .62), (3, .44), (4, .30), (5, .20), (6, .15), (7, .10), (8, .08), (10, .05), (12, .03))); w += .16*np.sin(ph/2)+.10*np.sin(1.5*ph); w *= 1+.10*np.sin(ph/2+1)
        nz = sg.sosfilt(sg.butter(2, [900, 5200], 'band', fs=sr, output='sos'), r.normal(size=N))*(.5+.5*np.sin(ph))*.16
        g = (f/330)**1.2; p = .5+.30*(j-1.5)/1.5; y = (w*.5+nz)*g; o[:, 0] += y*np.cos(p*np.pi/2); o[:, 1] += y*np.sin(p*np.pi/2)
    e = np.minimum(1, np.minimum(np.arange(N), np.arange(N)[::-1])/(.012*sr)); return o*e[:, None]*lv/len(ids)
def song(dur, c):
    s = Song(126, key='C', minor=False, bars=int(dur/B/4)+3) if False else Song.fit(c['play'], int(round(c['play']/B/4)), 126, key='C', minor=False); b = s.beat_at
    st = s.part('strings', 48, 92, 60, 60); vl = s.part('violins', 40, 88, 78, 60); ce = s.part('celli', 42, 96, 50, 50); hn = s.part('horns', 60, 84, 40, 60); fl = s.part('flute', 73, 84, 88, 60); tu = s.part('tuba', 58, 108, 60, 30); pz = s.part('pizz', 45, 96, 56, 40); ti = s.part('timp', 47, 104, 64, 40); tp = s.part('trpt', 56, 84, 96, 50); dr = s.drums(KIT_ORCH, 98, 40)
    M = [(0, 1, 2), (1, 1, 2), (2, 1, 3), (3, 1, 4), (4, 1, 4), (5, 1, 3), (6, 1, 2), (7, 1, 1), (8, 1, 0), (9, 1, 0), (10, 1, 1), (11, 1, 2), (12, 1.5, 1), (13.5, .5, 0), (14, 2.5, 0)]
    # the quad: only a tuba, and it gives up on the way down
    u = b(c['up'])
    for i, dg in enumerate((0, 4, 0, 4, 0, 4, 2, 4)): tu.n(u+i, .55, s.deg(dg, -2), 100); pz.chord(u+i+.5, .3, [s.deg(k, -1) for k in (2, 4)], 80)
    f = b(c['fall'])
    for i, dg in enumerate((7, 6, 5, 4)): tu.n(f+i, .8, s.deg(dg, -3), 104)
    h = b(c['fall']+(62.02-(53.31+14*B))); tu.n(h, 1.4, s.deg(0, -3), 118); ti.n(h, 1.2, s.deg(0, -2), 110); dr.n(h, 1.5, CRASH, 76)
    x = b(c['fix'])
    for i in range(8): pz.n(x+i, .4, s.deg([0, 4, 0, 4, 0, 4, 2, 4][i], -1), 70+i*3); (i > 3) and pz.n(x+i+.5, .3, s.deg([2, 4, 2, 6][i-4], 0), 62+i*3)
    q = b(c['play']); H = [0, 0, 4, 4, 0, 4, 0, 4]; e = b(c['end'])
    for i in range(4): dr.n(q-1+i*.25, .1, SNARE, 60+12*i); ti.n(q-1+i*.25, .25, s.deg(4, -2), 70+10*i)
    for o0 in (0, ):
        for a, l, n in M:
            vl.n(q+a, l*.95, s.deg(n, 1), 92 if a < 8 else 106); fl.n(q+a, l*.95, s.deg(n, 2 if a >= 8 else 1), 84); hn.n(q+a, l*.95, s.deg(n, 0), 84); a >= 8 and tp.n(q+a, l*.9, s.deg(n, 1), 98)
    for i in range(8):
        k = q+i*2; w = H[i]; ch = [w, w+2, w+4]; st.chord(k, 1.95, [s.deg(j, 0 if w == 0 else -1) for j in ch], 84 if i < 4 else 98); ce.n(k, .9, s.deg(w, -2), 104); ce.n(k+1, .9, s.deg(w+(4 if w == 0 else -3), -2), 96); ti.n(k, .5, s.deg(w if w == 0 else 4, -2), 88 if i < 4 else 106)
        if i >= 4: dr.n(k, .4, KICK, 96); dr.n(k+1, .3, SNARE, 74); i % 2 == 0 and dr.n(k, 1.6, CRASH, 84)
    [ti.n(q+16+j*.125, .12, s.deg(0, -2), 74+j*3) for j in range(10)]; k = q+16.5+1
    for P, z in ((st, 0), (hn, 0), (tp, 1), (vl, 1)): P.chord(min(k, e-.1), 2.6, [s.deg(j, z) for j in (0, 2, 4, 7)], 100)
    ce.n(min(k, e-.1), 2.6, s.deg(0, -2), 110); dr.n(min(k, e-.1), 2.5, CRASH, 100); ti.n(min(k, e-.1), 1.5, s.deg(0, -2), 112)
    a = np.asarray(s.render(dur, fade_out=.8)); N = len(a); a = a*np.interp(np.arange(N)/48000, [0, c['up'], c['fix'], c['play']-.4, c['play'], c['solo'], dur], [.7, .72, .6, .75, 1.0, 1.2, 1.2])[:, None]; m = np.zeros_like(a); L = (1, 2, 5, 6); K = (3, 4, 7, 8); r0 = float(np.sqrt((a[int(c['play']*48000):int(c['end']*48000)]**2).mean()))
    def put(id, end, tag, t0, ids, lv):
        i = int(c[id]*48000); y = sing(tag, t0, c[end]-c[id]+.02 if end else dur-c[id], ids, lv); y = y[:N-i]; m[i:i+len(y)] += y
    bt = lambda b: 56.25+b*B; put('hook', 'notes', 'song', bt(0), L, .40); put('notes', 'up', 'song', bt(7), L, .44); put('up', 'fall', 'song0', 53.31, (1, 2, 3, 4), .50); put('fall', 'fix', 'song0', 53.31+14*B, (1, 2, 3, 4), .46); put('fix', 'play', 'song', bt(0), L, .44); put('fix', 'play', 'song', bt(0), K, .10); put('play', 'solo', 'song', bt(16), L, .62); put('solo', 'end', 'song', bt(24), L, .62); put('end', None, 'song', 73.05, (1, 2, 3, 4, 5, 6, 7, 8), .20)
    # a small room round the motors, the real stage is outside but a dry buzz hurts on a phone
    w = np.random.default_rng(2).normal(size=(int(.9*48000), 2))*np.exp(-np.arange(int(.9*48000))/48000/.22)[:, None]; w = w/np.sqrt((w**2).sum(0)); wet = np.stack([sg.fftconvolve(m[:, k], w[:, k])[:N] for k in (0, 1)], 1); m = sg.sosfilt(sg.butter(1, 5200, fs=48000, output='sos'), m, axis=0)+.10*wet
    # clapping: little drones buzz their props on and off
    r = np.random.default_rng(9); i0 = int((c['end']+.5)*48000)
    for k in range(6):
        n = N-i0-int(k*.05*48000); t = np.arange(n)/48000; f0 = 210+38*k; ph = 2*np.pi*np.cumsum(f0*(1+.10*np.sin(2*np.pi*(4.2+.5*k)*t+k)))/48000; y = (np.sin(ph)+.5*np.sin(2*ph)+.3*np.sin(3*ph))*np.minimum(1, t/.25)*.030; p = k/5; j = i0+int(k*.05*48000); m[j:j+n, 0] += y*(1-p); m[j:j+n, 1] += y*p
    return a+m*r0/.11
