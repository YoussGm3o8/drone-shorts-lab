"""Fly drones a..b of the show, each its own ArduCopter with its path on board (lua/show.lua). python fly_show.py a b"""
import sys; sys.path.insert(0, __file__.rsplit('/', 2)[0] + '/lib10'); sys.path.insert(0, __file__.rsplit('/', 1)[0])
from sim import *
import threading, pathlib, numpy as np, show_plan as S
a, b = int(sys.argv[1]), int(sys.argv[2]); PAR = int(os.environ.get('PAR', 4)); SPD = float(os.environ.get('SPEED', 20)); I0 = int(os.environ.get('INST', 30)); START = 62.0
tr = np.arange(0, S.T['end'] + .35, .1); PL = np.array([S.plan(min(t, S.T['end'])) for t in np.r_[-.1, tr, tr[-1] + .1]]); PL[0] = PL[1]; Q = PL[1:-1]; VV = (PL[2:] - PL[:-2]) / .2; AA = (PL[2:] - 2 * PL[1:-1] + PL[:-2]) / .01
tt = np.arange(-4, S.T['end'] + 8, .1); sem = threading.Semaphore(PAR); lk = threading.Lock(); free = list(range(PAR))
def one(i):
    with sem:
        with lk: n = free.pop(0)
        try:
            g = S.grid[i]; la, lo = ll(g[1], g[0]); f = pathlib.Path(f'/tmp/show/{i:03d}'); f.mkdir(parents=True, exist_ok=True); q = Q[:, i] - [g[0], g[1], 0]; q[:, 2] = np.maximum(q[:, 2], 1.5); v_, a_ = VV[:, i], AA[:, i]
            np.savetxt(f / 'show.csv', np.c_[q[:, 1], q[:, 0], -q[:, 2], v_[:, 1], v_[:, 0], -v_[:, 2], a_[:, 1], a_[:, 0], -a_[:, 2]], '%.3f', ',')
            s = Sitl(f'show/{i:03d}', 'copter', 'quad', ['copter.parm', str(R10 / 'flights/scr.parm')], home=f'{la},{lo},584,0', speedup=SPD, inst=I0 + n, scripts=[R10 / 'flights/lua/show.lua', f / 'show.csv']); v = s.launch()
            setp_all(v, {'ARMING_SKIPCHK': -1, 'LOG_BITMASK': 0, 'WP_YAW_BEHAVIOR': 0, 'WP_SPD': 20, 'WP_ACC': 10, 'WP_ACC_Z': 5, 'WP_SPD_UP': 9, 'WP_SPD_DN': 7, 'ATC_ANGLE_MAX': 45, 'PSC_NE_JERK': 20, 'PSC_D_JERK': 20, 'ATC_ACC_R_MAX': 0, 'ATC_ACC_P_MAX': 0}); v.streams(10)
            w = time.time()
            while v.boot_s() - START < S.T['end'] + 9 and time.time() - w < 300: v.pump(.01)
            P = np.array([[r['time_boot_ms'] / 1000 - START, r['y'], r['x'], -r['z']] for r in v.rec if r['mavpackettype'] == 'LOCAL_POSITION_NED']); A = np.array([[r['time_boot_ms'] / 1000 - START, r['roll'], r['pitch']] for r in v.rec if r['mavpackettype'] == 'ATTITUDE'])
            o = np.stack([np.interp(tt, P[:, 0], P[:, j]) + (g[j - 1] if j < 3 else 0) for j in (1, 2, 3)], 1); r = np.stack([np.interp(tt, A[:, 0], A[:, j]) for j in (1, 2)], 1)
            ref = np.array([PL[1 + k * 10][i] for k in range(2, 108)]); er = np.linalg.norm(o[60:1120:10] - ref, axis=1); np.save(R10 / f'runs/show/{i:03d}.npy', np.c_[o, r]); print(i, 'err mean %.2f max %.2f at %.0f end %.2f gap %.2f rate %.1f' % (er.mean(), er.max(), 2 + er.argmax(), o[-1, 2], np.diff(P[P[:, 0] > 0, 0]).max(), (v.boot_s()) / (time.time() - w)), [m for m in {r['text'] for r in v.rec if r['mavpackettype'] == 'STATUSTEXT'} if any(w in m for w in ('rror','lua','show','rm:'))], flush=True); s.stop()
        except Exception as e: print(i, 'FAIL', repr(e), flush=True)
        finally:
            time.sleep(1)
            with lk: free.append(n)
th = [threading.Thread(target=one, args=(i,)) for i in range(a, b)]; [x.start() for x in th]; [x.join() for x in th]
