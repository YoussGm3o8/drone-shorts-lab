"""How far off target the antenna points: runs/trk_ant against the true track in runs/trk_plane. Clock offset found from the position messages."""
import sys, numpy as np; from pymavlink import mavutil
def rd(tag, ty):
    m = mavutil.mavlink_connection(f'runs/{tag}/flight.BIN'); o = {}
    while (x := m.recv_match(type=list(ty))) is not None: o.setdefault(x.get_type(), []).append([x.TimeUS / 1e6] + [getattr(x, f) for f in ty[x.get_type()]])
    return {k: np.array(v) for k, v in o.items()}
A = rd('trk_ant', dict(ATT=['DesYaw', 'Yaw', 'DesPitch', 'Pitch'], VPOS=['Lat', 'Lng', 'Alt'])); P = rd('trk_plane', dict(POS=['Lat', 'Lng', 'RelHomeAlt']))
p, v, a = P['POS'], A['VPOS'], A['ATT']; v = v[v[:, 0] > 60]; L0 = -35.363261; k = 111319.5
print('VPOS sample', v[:2]); S = 1 if abs(v[0, 1]) > 1 else 1e7
best = min((np.mean(np.abs(np.interp(v[:, 0] + o, p[:, 0], p[:, 1]) - v[:, 1] * S)), o) for o in np.arange(-60, 60, .05)); print('offset', best)
off = best[1]; T = a[:, 0] + off; ok = (T > 28) & (T < p[-1, 0]); T = T[ok]; a = a[ok]; n = (np.interp(T, p[:, 0], p[:, 1]) - L0) * k - 150; e = (np.interp(T, p[:, 0], p[:, 2]) - 149.165230) * k * np.cos(np.radians(L0)); u = np.interp(T, p[:, 0], p[:, 3])
b = np.degrees(np.arctan2(e, n)); el = np.degrees(np.arctan2(u, np.hypot(n, e))); r = np.radians; f = lambda y, p: np.stack([np.cos(r(p)) * np.cos(r(y)), np.cos(r(p)) * np.sin(r(y)), np.sin(r(p))], 1)
err = np.degrees(np.arccos(np.clip((f(b, el) * f(a[:, 2], a[:, 4])).sum(1), -1, 1)))
for i in range(0, len(T), 8 if len(sys.argv) < 2 else int(sys.argv[1])): print('%.1f n %.0f e %.0f u %.0f | bearing %.0f elev %.0f | yaw %.0f des %.0f pitch %.0f des %.0f | err %.1f' % (T[i], n[i], e[i], u[i], b[i] % 360, el[i], a[i, 2], a[i, 1], a[i, 4], a[i, 3], err[i]))
