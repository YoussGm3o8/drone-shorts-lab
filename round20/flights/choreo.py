"""The routine. at(t) -> 12 x (north, east, yaw). South (-n) is where the camera and the judges are."""
import numpy as np
N = 12; PI = np.pi; BEAT = .5
def sm(x): x = np.clip(x, 0, 1); return x**3*(10-15*x+6*x*x)
ROW = np.arange(N)//4; COL = np.arange(N) % 4
P0 = np.stack([1.7*(1-ROW)+0., 1.45*(COL-1.5)], 1).astype(float)
AR, BR, CR, DR, ER = 0., 4., 7., 12., 17.        # rows, to the ring, ring turns, two rings, closing
END = 21.5
def slots(P):                                       # who goes to which place on the ring: shortest way without swapping order
    from scipy.optimize import linear_sum_assignment
    best = None
    for off in np.linspace(0, 2*PI/N, 25)[:-1]:
        a = off+2*PI*np.arange(N)/N; Q = 2.75*np.stack([np.cos(a), np.sin(a)], 1); D = ((P[:, None]-Q[None])**2).sum(2); r, c = linear_sum_assignment(D); s = D[r, c].sum()
        if best is None or s < best[0]: best = (s, a[c])
    return best[1]
A0 = slots(P0); K = np.argsort(np.argsort(A0 % (2*PI))) % 2      # every second boat goes to the inner ring
def at(t):
    P = P0.copy(); yaw = np.full(N, PI)
    # rows slide sideways, neighbours against each other
    s = .8*np.sin(PI*t/2)*sm(t/1.8)*sm((4.6-t)/1.2) if t < 4.6 else 0; P[:, 1] += np.where(ROW == 1, -1, 1)*s
    if t >= BR:
        k = sm((t-BR)/(CR-BR)); th = A0+0*t
        turn = 1.9*sm((t-CR+.8)/(DR-CR+1.2)); r = 2.75-.75*np.sin(PI*np.clip((t-CR)/(DR-CR), 0, 1))**2
        a = A0+turn; r = np.full(N, r)
        if t >= DR:
            q = sm((t-DR)/2.4)*(1-sm((t-ER+.6)/2.4)); r = r+q*np.where(K == 1, -1.35, .55); g = sm((t-DR)/(ER+1.4-DR)); a = a+np.where(K == 1, -PI*13/18, PI*5/18)*g
            a = a+np.where(K == 1, 1, -1)*0
        Q = np.stack([r*np.cos(a), r*np.sin(a)], 1); P = (1-k)*P+k*Q
        yi = a+PI; d = (A0+PI-PI+PI) % (2*PI)-PI; yaw = PI+sm((t-BR)/(CR-BR))*d+(a-A0)
        yaw = yaw+2*PI*sm((t-ER-1.0)/3.4)
    return np.column_stack([P, yaw])
def sample(dt=.05):
    T = np.arange(0, END+2, dt); X = np.stack([at(min(t, END)) for t in T]); V = np.gradient(X, dt, axis=0); return T, X, V
if __name__ == '__main__':
    T, X, V = sample(); D = np.linalg.norm(X[:, :, None, :2]-X[:, None, :, :2], axis=3)+9*np.eye(N); m = D.min((1, 2)); Ac = np.gradient(V, .05, axis=0)
    for a, b in ((0, 4), (4, 7), (7, 12), (12, 17), (17, 21.5)): k = (T >= a) & (T < b); print(a, b, 'gap', m[k].min().round(2), 'v', np.linalg.norm(V[k][:, :, :2], axis=2).max().round(2), 'a', np.linalg.norm(Ac[k][:, :, :2], axis=2).max().round(2), 'yawrate', abs(V[k][:, :, 2]).max().round(2), 'reach', abs(X[k][:, :, :2]).max((0, 1)).round(2))
    print('end ring order ok', np.sort(np.degrees(np.arctan2(X[-1, :, 1], X[-1, :, 0])) % 360).round(0))
