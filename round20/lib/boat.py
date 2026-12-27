"""Twin screw work boat, planar, in water that can move (river current). Servo 1 left, 3 right."""
from phys import *
class Boat:
    M, IZ, L, W = 60.0, 14.0, 2.4, 1.1
    def __init__(s, start=(0, 0, 0), walls=(), z=0.0):
        s.B = Body(s.M, (6, 10, s.IZ), p=(start[0], start[1], z), yaw=start[2]); s.B.p[2] = z; s.n = [0.0, 0.0]; s.walls = walls; s.hit = 0.0; s.nh = 0; s.on = False
        s.hull = [(1.25, 0), (1.05, .3), (.7, .52), (.2, .55), (-.4, .55), (-1.0, .52), (-1.15, .3), (-1.15, -.3), (-1.0, -.52), (-.4, -.55), (.2, -.55), (.7, -.52), (1.05, -.3)]
    def step(s, pwm, dt, t, ev):
        B = s.B; cur = ev.get('cur', (0, 0)); sh = max(0, min(1, (-B.p[0]-6)/1.5+.5)); cur = (cur[0]*sh, cur[1]*sh);  # the pier shelters the berth
        gust = ev.get('wind', (0, 0)); yaw = math.atan2(2*(B.q[0]*B.q[3]+B.q[1]*B.q[2]), 1-2*(B.q[2]**2+B.q[3]**2)); c, sn = math.cos(yaw), math.sin(yaw)
        for i, k in enumerate((0, 2)): s.n[i] += ((max(-1, min(1, (pwm[k]-1500)/500)) if pwm[k] else 0)-s.n[i])*min(1, dt/.18)
        rx, ry = B.v[0]-cur[0], B.v[1]-cur[1]; u, v = c*rx+sn*ry, -sn*rx+c*ry; r = B.w[2]
        th = [70*n if n > 0 else 50*n for n in s.n]
        X = sum(th)-14*u*abs(u)-6*u; Y = -150*v*abs(v)-45*v; N = .38*(th[0]-th[1])-22*r*abs(r)-14*r+6*u*v*0-10*v*u
        wx, wy = gust[0]-B.v[0], gust[1]-B.v[1]; wu, wv = c*wx+sn*wy, -sn*wx+c*wy; X += .5*1.2*.5*wu*abs(wu); Y += .5*1.2*1.4*wv*abs(wv)
        fx, fy = c*X-sn*Y, sn*X+c*Y; s.hit = max(0, s.hit-dt*60)
        # added mass is in the masses. walls: solid boxes (n0, n1, e0, e1). hull points in a box, and box corners in the hull, are pushed out
        def push(px, py, nx, ny, d):
            nonlocal fx, fy, N
            vx, vy = B.v[0]-r*(py-B.p[1]), B.v[1]+r*(px-B.p[0]); vn = vx*nx+vy*ny; F = max(0, 16000*d-900*vn); s.hit = max(s.hit, F); vt = -vx*ny+vy*nx; Ff = -.3*F*max(-1, min(1, vt/.05)); gx, gy = F*nx-Ff*ny, F*ny+Ff*nx
            fx += gx; fy += gy; N += (px-B.p[0])*gy-(py-B.p[1])*gx
        H = s.hull; K = len(H)
        for (n0, n1, e0, e1) in s.walls:
            if B.p[0]+1.4 < n0 or B.p[0]-1.4 > n1 or B.p[1]+1.4 < e0 or B.p[1]-1.4 > e1: continue
            for hx, hy in H:
                px, py = B.p[0]+c*hx-sn*hy, B.p[1]+sn*hx+c*hy
                if n0 < px < n1 and e0 < py < e1:
                    d, nx, ny = min((px-n0, -1, 0), (n1-px, 1, 0) if n1 < 0 else (9, 1, 0), (py-e0, 0, -1), (e1-py, 0, 1)); push(px, py, nx, ny, d)
            for cn, ce in ((n0, e0), (n0, e1)):
                qx, qy = c*(cn-B.p[0])+sn*(ce-B.p[1]), -sn*(cn-B.p[0])+c*(ce-B.p[1]); best = (9, 0, 0)
                for i in range(K):   # hull goes bow, starboard, stern, port: outward normal of each edge
                    (x0, y0), (x1, y1) = H[i], H[(i+1) % K]; L = math.hypot(x1-x0, y1-y0); nx, ny = (y1-y0)/L, -(x1-x0)/L; d = -((qx-x0)*nx+(qy-y0)*ny); best = min(best, (d, nx, ny))
                if best[0] > 0: d, nx, ny = best; push(cn, ce, -(c*nx-sn*ny), -(sn*nx+c*ny), d)
        ax, ay = fx/s.M, fy/s.M; B.v[0] += ax*dt; B.v[1] += ay*dt; B.v[2] = 0; B.w[2] += N/s.IZ*dt; B.p[0] += B.v[0]*dt; B.p[1] += B.v[1]*dt; yaw += B.w[2]*dt
        s.shm[0], s.shm[1], s.shm[2], s.shm[3] = B.p[0], B.p[1], yaw, t; B.q = qeul(0, 0, yaw); a = qinv(B.q, (ax, ay, -G)); B.a = a; B.w[0] = B.w[1] = 0.0
    def log(s): return (s.n[0], s.n[1], s.hit)
