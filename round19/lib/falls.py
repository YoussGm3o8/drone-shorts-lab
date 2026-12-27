"""A 2.4 m work boat on a river that ends in a waterfall. Servo 1 left motor, 3 right motor.
The river comes from the north and the edge is at north = 0. The water speeds up near the edge, like it does over a weir. The hull floats on 6 points, so when the stern runs out of water it tips over by itself."""
from phys import *
H = 7.0                                             # height of the falls
class Falls:
    M, IZ = 60.0, 14.0
    def __init__(s, start=(7, 0, 0)):
        s.B = Body(s.M, (5, 16, s.IZ), p=(start[0], start[1], 0), yaw=start[2]); s.n = [0.0, 0.0]; s.U = 0.0; s.over = 0; s.pw = 0.0; s.lc = 0.0
        s.pts = [(x, y, .05) for x in (-.95, 0, .95) for y in (-.42, .42)]
    @staticmethod
    def surf(n):
        """height of the water (m, down is positive) at north n"""
        if n >= .0: return .10*math.exp(-n/.8)
        return min(H, .10+n*n*2.2) if n > -1.77 else H
    def flow(s, n): return s.U*(1+.55*math.exp(-max(n, 0)/1.6)) if n > -.5 else (.6 if n > -6 else .35)
    def step(s, pwm, dt, t, ev):
        B = s.B; q = B.q; U = ev.get('cur', 0.0); s.U += max(-.25*dt, min(.25*dt, U-s.U)); f = [0.0]*3; m = [0.0]*3; wet = 0.0
        # buoyancy of six floats and the heave drag
        for r in s.pts:
            e = qrot(q, r); n, z = B.p[0]+e[0], B.p[2]+e[2]; d = z-s.surf(n)
            if n < -.05 and n > -1.5 and d > .8: d = 0                              # behind the curtain there is no water to float on
            if d > 0:
                k = min(d, .42)/.10; cv = qrot(q, cross(B.w, r)); vz = B.v[2]+cv[2]; F = -(s.M*G/6*k*1.0)-(95*vz+60*vz*abs(vz)*(1 if d > .15 else .3)); F = max(F, -2500); fb = qinv(q, (0, 0, F)); wet += min(1, d/.08)/6
                f = [a+b for a, b in zip(f, fb)]; c = cross(r, fb); m = [a+b for a, b in zip(m, c)]
        upb = qinv(q, (0, 0, -1)); inv = upb[2] > 0
        if inv: f = [a*.55 for a in f]; m = [a*.12 for a in m]                      # bottom up the cabin floods and it rolls back
        yaw = math.atan2(2*(q[0]*q[3]+q[1]*q[2]), 1-2*(q[2]**2+q[3]**2)); c, sn = math.cos(yaw), math.sin(yaw); fl = -1 if inv else 1
        for i, k in enumerate((0, 2)): s.n[i] += ((max(-1, min(1, (pwm[k]-1500)/500)) if pwm[k] else 0)-s.n[i])*min(1, dt/.18)
        s.lc = s.flow(B.p[0]); wob = .06*s.lc*math.sin(.7*t)+.05*s.lc*math.sin(1.9*t+1); rx, ry = B.v[0]+s.lc, B.v[1]-wob; u, v = c*rx+sn*ry, -sn*rx+c*ry; r = B.w[2]
        th = [(70*n if n > 0 else 50*n)*min(1, wet*1.3) for n in s.n]; s.pw = (abs(s.n[0])**3+abs(s.n[1])**3)/2
        f[0] += sum(th)-wet*(14*u*abs(u)+6*u); f[1] += -fl*wet*(150*v*abs(v)+45*v); m[2] += .38*(th[0]-th[1])-wet*(22*r*abs(r)+14*r-7*v*u+2.2*math.sin(1.1*t+2)*s.lc*.5)
        m[0] -= wet*28*B.w[0]+1*B.w[0]; m[1] -= wet*60*B.w[1]+2*B.w[1]
        va = qinv(q, B.v); f = [a-.8*v_*abs(v_)*.6 for a, v_ in zip(f, va)]
        if wet > 0:                                                                 # self righting: the ballast sits low
            up = upb; m[0] += (90*up[1] if not inv else 260*(1 if up[1] > 0 else -1)*min(1, wet*2)); m[1] -= 90*up[0]*wet if not inv else 60*up[0]*wet
        if B.p[0] < -.6: s.over = 1
        B.step(f, m, dt); s.shm[0], s.shm[1], s.shm[2], s.shm[3], s.shm[4], s.shm[5] = B.p[0], B.p[1], yaw, B.p[2], s.over, s.lc
    def log(s): return (s.n[0], s.n[1], s.U, s.lc, s.pw)
if __name__ == '__main__':
    b = Falls((5, 0, 0)); b.shm = [0]*24; e = {'cur': 1.2}
    for i in range(400*22):
        b.step([1500]*8, 1/400, i/400, e)
        if i % 120 == 0 and (b.B.p[0] < 1 or i < 700): up = qrot(b.B.q, (0, 0, -1)); print('%.1f n%.2f z%.2f v%.1f,%.1f pit%.0f up%.1f' % (i/400, b.B.p[0], b.B.p[2], b.B.v[0], b.B.v[2], math.degrees(math.asin(max(-1, min(1, -qrot(b.B.q, (1, 0, 0))[2])))), -up[2]), end=' | ')
