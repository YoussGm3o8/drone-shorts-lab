"""Read runs/lacc_<tag>/flight.BIN and write series.npz + stats.json:
pose (POS, ATT), servo outputs, the PR's RLAG messages (learned gain K, demanded / modelled / measured lateral
acceleration) and how far the plane sits from the 70 m loiter circle on every lap.

    python lacc/analyze_lacc.py off on"""
import sys, json, math
from pathlib import Path
import numpy as np
from pymavlink import mavutil
RUNS = Path(__file__).resolve().parent.parent / 'runs'

def read(tag):
    rd = RUNS / f'lacc_{tag}'
    mi = json.load(open(rd / 'mission.json'))
    h = mi['home']; lat0, lon0 = h[0], h[1]
    m = mavutil.mavlink_connection(str(rd / 'flight.BIN'))
    pos, att, rc, rl, nt, msgs, cmds = [], [], [], [], [], [], []
    while True:
        x = m.recv_match()
        if x is None: break
        t = x.get_type()
        if t == 'POS': pos.append((x.TimeUS / 1e6, x.Lat, x.Lng, x.Alt))
        elif t == 'ATT': att.append((x.TimeUS / 1e6, x.Roll, x.Pitch, x.Yaw))
        elif t == 'RCOU': rc.append((x.TimeUS / 1e6, x.C1, x.C2, x.C3, x.C4))
        elif t == 'RLAG': rl.append((x.TimeUS / 1e6, x.K, x.KRaw, x.LAccDem, x.LAccModel, x.LAccMeas, x.Status))
        elif t == 'NTUN': nt.append((x.TimeUS / 1e6, x.XT, x.Dist, x.TBrg))
        elif t == 'MSG': msgs.append((x.TimeUS / 1e6, x.Message))
        elif t == 'CMD': cmds.append((x.TimeUS / 1e6, x.CNum, x.CId))
    pos, att, rc, nt = map(np.array, (pos, att, rc, nt))
    rl = np.array(rl) if rl else np.zeros((0, 7))
    N = (pos[:, 1] - lat0) * 111320.0
    E = (pos[:, 2] - lon0) * 111320.0 * math.cos(math.radians(lat0))
    return mi, dict(pos_t=pos[:, 0], N=N, E=E, alt=pos[:, 3] - h[2], att=att, rc=rc, rl=rl, nt=nt), msgs, cmds

def loiter_window(msgs, cmds, d):
    """from reaching the loiter (CMD #3 start + first lap) to 'Loiter orbits complete'"""
    t_start = next(t for t, s in msgs if s.startswith('Mission: 3'))
    t_end = next(t for t, s in msgs if 'orbits complete' in s)
    return t_start, t_end

def main():
    out = {}
    for tag in sys.argv[1:] or ['off', 'on']:
        mi, d, msgs, cmds = read(tag)
        cx, cy = mi['centre']; R = mi['radius']
        t0, t1 = loiter_window(msgs, cmds, d)
        r = np.hypot(d['N'] - cx, d['E'] - cy)
        ang = np.unwrap(np.arctan2(d['E'] - cy, d['N'] - cx))
        sel = (d['pos_t'] >= t0) & (d['pos_t'] <= t1)
        # drop the entry: start counting once the plane is within 25 m of the circle
        i0 = np.argmax(sel & (np.abs(r - R) < 25)); sel &= d['pos_t'] >= d['pos_t'][i0]
        laps = []
        a0 = ang[i0]
        lap = np.floor(np.abs(ang - a0) / (2 * math.pi)).astype(int)
        for k in range(int(lap[sel].max()) + 1):
            s = sel & (lap == k)
            if s.sum() < 20: continue
            laps.append(dict(lap=k, mean_r=float(r[s].mean()), max_r=float(r[s].max()), min_r=float(r[s].min()),
                             t0=float(d['pos_t'][s][0]), t1=float(d['pos_t'][s][-1])))
        rl = d['rl']
        st = dict(tag=tag, radius=R, loiter_t=[float(t0), float(t1)], laps=laps,
                  mean_r=float(r[sel].mean()), err_mean=float(np.abs(r[sel] - R).mean()), err_max=float(np.abs(r[sel] - R).max()),
                  K_end=float(rl[-1, 1]) if len(rl) else 1.0,
                  K_loiter=float(np.median(rl[(rl[:, 0] > t0) & (rl[:, 0] < t1), 1])) if len(rl) else 1.0,
                  roll_loiter=float(np.median(np.abs(np.interp(d['pos_t'][sel], d['att'][:, 0], d['att'][:, 1])))),
                  msgs=[(float(t), s) for t, s in msgs], cmds=[(float(t), int(n), int(i)) for t, n, i in cmds])
        # sharp-turn section: from CMD 4 to RTL
        tz0 = next(t for t, s in msgs if s.startswith('Mission: 4')); tz1 = next((t for t, s in msgs if s.startswith('Mission: 8')), d['pos_t'][-1])
        nt = d['nt']; sz = (nt[:, 0] > tz0) & (nt[:, 0] < tz1)
        st.update(zig_t=[float(tz0), float(tz1)], zig_xt_mean=float(np.abs(nt[sz, 1]).mean()), zig_xt_max=float(np.abs(nt[sz, 1]).max()))
        np.savez(RUNS / f'lacc_{tag}' / 'series.npz', **d)
        json.dump(st, open(RUNS / f'lacc_{tag}' / 'stats.json', 'w'), indent=1)
        out[tag] = st
        print(tag, 'loiter mean r %.1f (target %.0f), |err| mean %.1f max %.1f, K loiter %.2f end %.2f, bank %.1f deg, zigzag xt mean %.1f max %.1f'
              % (st['mean_r'], R, st['err_mean'], st['err_max'], st['K_loiter'], st['K_end'], st['roll_loiter'], st['zig_xt_mean'], st['zig_xt_max']))
        print('   laps', [round(l['mean_r'], 1) for l in laps])

if __name__ == '__main__':
    main()
