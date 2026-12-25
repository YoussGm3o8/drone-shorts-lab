"""Mecanum goalkeeper robot and the footballs that get shot at it. Ground plane, north = away from the goal, east = along the goal line."""
from phys import *
RB, MB, AB, RHO = .11, .43, math.pi*.11**2, 1.2
class Goalie:
    M, VX, VY, MU = 28.0, 4.6, 4.2, .82                 # mass, wheel limited speed forward / sideways, rubber grip
    HW, FRONT, TALL = .50, .33, .95                     # blocker: half width, how far in front of the centre, height
    def __init__(s, line=.45):
        s.B = Body(s.M, (2, 2, 2.6), p=(line, 0, 0)); s.w = [0.0]*4; s.ball = None; s.bid = 0; s.st = 0; s.t = 0; s.fr = (0, 0)
    sub = 2
    def launch(s, e):
        i, v, y0, zt, cl, x0 = e; s.bid = i; s.st = 1; s.cl = cl; T = x0/v*1.03; z0 = .42
        d = math.hypot(x0, y0); s.ball = [x0-.0, 0.0, z0]; s.bv = [-v*x0/d, v*y0/d, (zt-z0+.5*G*T*T)/T]; s.t0 = s.t
    def step(s, pwm, dt, t, ev):
        s.t = t; B = s.B; e = ev.pop('shot', None)
        if e: s.launch(e)
        if ev.pop('clear', None): s.ball = None; s.st = 0
        c = [max(-1, min(1, (p-1500)/500)) if p else 0 for p in pwm[:4]]
        for i in range(4): s.w[i] += (c[i]-s.w[i])*min(1, dt/.045)
        w = s.w; thr, str_, lat = sum(w)/4, (-w[0]-w[1]+w[2]+w[3])/4, (-w[0]+w[1]-w[2]+w[3])/4
        yaw = 2*math.atan2(B.q[3], B.q[0]); cy, sy = math.cos(yaw), math.sin(yaw); u, v = cy*B.v[0]+sy*B.v[1], -sy*B.v[0]+cy*B.v[1]
        ax, ay = 14*(thr*s.VX-u), 14*(lat*s.VY-v); m = math.hypot(ax/.95, ay/.8); lim = s.MU*G
        if m > lim: ax *= lim/m; ay *= lim/m
        al = max(-30, min(30, 14*(str_*5-B.w[2])))
        n, e_ = cy*ax-sy*ay, sy*ax+cy*ay; B.v[0] += n*dt; B.v[1] += e_*dt; B.p[0] += B.v[0]*dt; B.p[1] += B.v[1]*dt; B.w[2] += al*dt; yaw += B.w[2]*dt; B.q = qeul(0, 0, yaw); B.a = (ax, ay, -G); s.fr = (ax, ay)
        if s.ball: s.fly(dt, yaw)
        k = s.shm
        if s.ball: k[0], k[1], k[2], k[3], k[4], k[5], k[6] = *s.ball, s.bid, s.st, t, getattr(s, 'xc', 0)
        else: k[4] = 0
    def fly(s, dt, yaw):
        b, v = s.ball, s.bv; sp = math.sqrt(v[0]**2+v[1]**2+v[2]**2); h = math.hypot(v[0], v[1]) or 1; Fd = .5*RHO*AB*.22*sp/MB; Fm = .5*RHO*AB*s.cl*sp*sp/MB if s.st == 1 else 0
        a = [-Fd*v[0]+Fm*(-v[1]/h), -Fd*v[1]+Fm*(v[0]/h)*-1*-1, -Fd*v[2]-G]
        if s.st == 1: a[1] = -Fd*v[1]+Fm*1
        px = b[0]
        for i in range(3): v[i] += a[i]*dt; b[i] += v[i]*dt
        if b[2] < RB and v[2] < 0:
            b[2] = RB; v[2] *= -.55; v[0] *= .93; v[1] *= .93
            if abs(v[2]) < .3: v[2] = 0
        if b[2] <= RB+.005 and v[2] == 0: v[0] *= 1-.35*dt; v[1] *= 1-.35*dt
        B = s.B; fx = B.p[0]+s.FRONT+RB; hit = False
        if px >= fx > b[0]:
            off = b[1]-B.p[1]
            if abs(off) < s.HW+RB*.8 and b[2] < s.TALL+RB*.7:
                edge = max(0, abs(off)-s.HW)/(RB*.8); b[0] = fx; v[0] = -v[0]*(.42*(1-edge)-.0); v[1] = v[1]*.6+math.copysign(1, off)*(1.2*abs(off)/s.HW*abs(v[0])*.25+edge*3)+B.v[1]*.3; v[2] = v[2]*.5+.8; s.st = 2; s.xc = off; B.v[0] -= .02*sp
        if px >= 0 > b[0]:                                   # goal line
            if s.st == 1: s.xc = b[1]
            if s.st < 3 and abs(b[1]) < 1.5 and b[2] < 2: s.st = 3
        if b[0] < -.85 and s.st == 3: b[0] = -.85; v[0] = abs(v[0])*.06; v[1] *= .2; v[2] *= .3   # net
    def log(s): b = s.ball or (0, 0, -9); return (*b, s.bid, s.st, *s.fr, *s.w)
