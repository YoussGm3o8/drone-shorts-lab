"""Gain for balancing a stick when the drone answers late: discrete LQR whose state also holds the commands that are still on their way."""
import numpy as np; from scipy.linalg import expm, solve_discrete_are
G = 9.80665
def model(L, dt=.01, w=40., z=.6, delay=.08):
    c = 1.5/L; n = int(round(delay/dt)); Ac = np.zeros((6, 6)); Bc = np.zeros((6, 1))      # x, v, tilt accel a, da, lean f, df
    Ac[0, 1] = Ac[2, 3] = Ac[4, 5] = 1; Ac[1, 2] = 1; Ac[3, 2] = -w*w; Ac[3, 3] = -2*z*w; Ac[5, 2] = -c; Ac[5, 4] = c*G; Bc[3, 0] = w*w
    M = expm(np.block([[Ac, Bc], [np.zeros((1, 7))]])*dt); A, B = M[:6, :6], M[:6, 6:]; N = 6+n; AA = np.zeros((N, N)); BB = np.zeros((N, 1)); AA[:6, :6] = A
    if n: AA[:6, 6:7] = B; AA[6:N-1, 7:N] = np.eye(n-1); BB[N-1] = 1
    else: BB[:6] = B
    return AA, BB, n
def gain(L, R=.6, q=(1.2, .8, 60, 2), **k):
    A, B, n = model(L, **k); N = len(A); Q = np.zeros((N, N)); Q[0, 0], Q[1, 1], Q[4, 4], Q[5, 5] = q; Q += 1e-6*np.eye(N); P = solve_discrete_are(A, B, Q, np.array([[R]])); return np.linalg.solve(R+B.T@P@B, B.T@P@A)[0], n
if __name__ == '__main__':
    for L in (3, 1.4, .65, .32, .18):
        K, n = gain(L); print(L, K.round(2), n)
        for td in (.06, .08, .1, .12):          # does it survive if the real delay is not the one it was designed for?
            A, B, m = model(L, delay=td); x = np.zeros(6); x[4] = .01; q = [0.]*max(m, n); mx = 0
            Ab = A[:6, :6]; Bb = A[:6, 6]
            for i in range(1500):
                s = np.r_[x, q[-n:] if n else []]; u = float(np.clip(-K@s, -9, 9)); q.append(u); x = Ab@x+Bb*q[-1-m]; mx = max(mx, abs(x[4]))
                if abs(x[4]) > .7: break
            print('   delay', td, 'steps', i, 'max lean', round(float(np.degrees(mx)), 1), 'end', abs(x[4]).round(4))
