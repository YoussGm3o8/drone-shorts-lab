"""An octocopter that plays Ode to Joy with its motors (sing.lua), or a quad on which all four motors play it.  python flights/fly_song.py <tag> <inst> octo|quad"""
import sys, os; sys.path.insert(0, 'lib'); from base18 import *
tag, inst, kind = sys.argv[1], int(sys.argv[2]), sys.argv[3]; G = 9.80665
C, D, E, F, S = 261.63, 293.66, 329.63, 349.23, 392.0; B = 60/126; T = [(E, 1), (E, 1), (F, 1), (S, 1), (S, 1), (F, 1), (E, 1), (D, 1), (C, 1), (C, 1), (D, 1), (E, 1), (E, 1.5), (D, .5), (D, 5)]
if kind == 'octo':
    s, v, ph = start(tag, quadp.Song, inst, dict(**{f'SERVO{i+1}_FUNCTION': 33+i if i < 8 else 0 for i in range(8)}, FRAME_CLASS=17, SCR_ENABLE=1, MOT_THST_HOVER=.33, MOT_HOVER_LEARN=0), scripts=['flights/sing.lua'], m=3.08, n=8, arm=.36, D=.1778, tau=.028, tw=3.0, I=(.05, .05, .09)); k = ph.shm
    assert v.mode('GUIDED'); assert v.arm(60); v.takeoff(2.2); sleep(v, 9); mark(v, 'ready'); v.setp('SIM_SPEEDUP', .25); rc(v, ch7=1900); t0 = now(v); hs = []
    while now(v)-t0 < 60/126*34: v.pump(.02);
    v.setp('SIM_SPEEDUP', 1); rc(v, ch7=1000); mark(v, 'end'); sleep(v, 1.0)
    # a bow: lean forward, then back
    mark(v, 'bow'); t0 = now(v)
    while (d := now(v)-t0) < 2.6: v.attitude(0, -math.radians(24)*math.sin(min(1, d/1.0)*math.pi) if d < 1 else math.radians(20)*math.sin(min(1, (d-1)/1.2)*math.pi) if d < 2.2 else 0, 0, .5); v.pump(.02)
    v.vel_ned(0, 0, 0); sleep(v, 3)
else:
    TW = 3.2; s, v, ph = start(tag, quadp.Song, inst, dict(GUID_OPTIONS=8, MOT_THST_HOVER=.31, MOT_HOVER_LEARN=0), m=1.50, arm=.22, D=.1778, tau=.028, tw=TW, I=(.011, .011, .02)); q = ph
    up(v, 2.5); sleep(v, 4); mark(v, 'tune'); t0 = now(v); a = 0; hs = []
    for f, b in T:
        a += b*B
        while now(v)-t0 < a: v.attitude(0, 0, 0, (f/329.63)**2/TW*.944); v.pump(.01)
    mark(v, 'end'); v.vel_ned(0, 0, 0); sleep(v, 4)
s.finish(); ph.close(); import numpy as np
P = np.load(f'runs/{tag}/phys.npy'); L = [(t, x) for t, x in v.texts if '@' in x]; print(L); print('height every .5 s', [round(-x, 2) for x in P[::200, 3]][-90:])
n = 8 if kind == 'octo' else 4; i = -int(400*18) if n == 8 else -int(400*13)
for j in range(i, i+4800, 100): print(P[j, 0].round(2), 'bpf', (2*P[j, 30:30+n]).round(0), 'alt', -P[j, 3].round(2))
