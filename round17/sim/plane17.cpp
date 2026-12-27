// Fixed wing physics for ArduPilot SITL's JSON link, in lock step. Strip theory: every bit of wing, tail and fuselage feels the air at its own place.
// g++ -O2 -o plane17 plane17.cpp ; ./plane17 <sport|glider|paper> <instance> <out.bin> [name=value ...]   (the same names can be sent later as text to UDP port 9100+instance)
// North east down, body forward right down. Rows of doubles in the log, see row().
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cmath>
#include <cstdint>
#include <vector>
#include <map>
#include <string>
#include <algorithm>
#include <arpa/inet.h>
#include <sys/socket.h>
#include <fcntl.h>
#include <unistd.h>
#include <signal.h>
using namespace std; typedef double D; const D PI = M_PI, G = 9.80665, RHO = 1.2;
struct V { D x, y, z; }; static V operator+(V a, V b) { return {a.x+b.x, a.y+b.y, a.z+b.z}; } static V operator-(V a, V b) { return {a.x-b.x, a.y-b.y, a.z-b.z}; } static V operator*(V a, D k) { return {a.x*k, a.y*k, a.z*k}; }
static D dot(V a, V b) { return a.x*b.x+a.y*b.y+a.z*b.z; } static V cr(V a, V b) { return {a.y*b.z-a.z*b.y, a.z*b.x-a.x*b.z, a.x*b.y-a.y*b.x}; } static D len(V a) { return sqrt(dot(a, a)); }
struct Q { D w, x, y, z; }; static Q mul(Q a, Q b) { return {a.w*b.w-a.x*b.x-a.y*b.y-a.z*b.z, a.w*b.x+a.x*b.w+a.y*b.z-a.z*b.y, a.w*b.y-a.x*b.z+a.y*b.w+a.z*b.x, a.w*b.z+a.x*b.y-a.y*b.x+a.z*b.w}; }
static V rot(Q q, V v) { V u{q.x, q.y, q.z}, t = cr(u, v)*2; return v+t*q.w+cr(u, t); } static V inv(Q q, V v) { return rot({q.w, -q.x, -q.y, -q.z}, v); }
static Q eul(D r, D p, D y) { D cr=cos(r/2), sr=sin(r/2), cp=cos(p/2), sp=sin(p/2), cy=cos(y/2), sy=sin(y/2); return {cr*cp*cy+sr*sp*sy, sr*cp*cy-cr*sp*sy, cr*sp*cy+sr*cp*sy, cr*cp*sy-sr*sp*cy}; }
static D cl(D x, D a, D b) { return x < a ? a : x > b ? b : x; } static D sm(D a, D b, D x) { D t = cl((x-a)/(b-a), 0, 1); return t*t*(3-2*t); }
struct Strip { V r, c, n; D S, ch, a, inc, cd0, k, st, tau; int ax; D sg, wash; int part; };       // part 0 body 1 wing 2 tailplane 3 fin; ax control axis 0 none 1 ail 2 ele 3 rud 4 elevon left 5 elevon right
struct Wheel { V r; D R, I, ks, kd, mu, roll; int steer; D w = 0; };
struct Pt { V r; };
map<string, D> E; static D ev(const char *n, D d) { auto i = E.find(n); return i == E.end() ? d : i->second; }
vector<Strip> S; vector<Wheel> W; vector<Pt> P; D m, Tmax, Vp, Dp, Smax[3] = {.44, .44, .44}, cgx = 0; V I; string kind; bool elevon = false;
D half = 1, wingAR = 8;
static void wing(D Y, D c0, D c1, D x0, D x1, D z0, D dih, D inc, D a, D cd0, D k, D st, D f0, D f1, D tau, int n = 12) { half = Y; for (int s = -1; s <= 1; s += 2) for (int i = 0; i < n; i++) { D u = (i+.5)/n, y = u*Y, c = c0+(c1-c0)*u; V nn{0, -s*sin(dih), -cos(dih)}; int on = u > f0 && u < f1; if (elevon) S.push_back({{x0+(x1-x0)*u, s*y, z0-y*tan(dih)}, {1, 0, 0}, nn, c*Y/n, c, a, inc, cd0, k, st, on ? tau : 0, on ? (s < 0 ? 4 : 5) : 0, 1, 0, 1}); else S.push_back({{x0+(x1-x0)*u, s*y, z0-y*tan(dih)}, {1, 0, 0}, nn, c*Y/n, c, a, inc, cd0, k, st, on ? tau : 0, on ? 1 : 0, (D)-s, y < .16 ? .6 : 0, 1}); } }
static void build() {
  if (kind == "sport") { m = ev("m", 2.8); I = {.17, .27, .41}; Tmax = ev("T", 34); Vp = 38; Dp = .40;
    wing(1.0, .30, .20, .035, .015, .035, .035, .035, 4.9, .012, .045, .26, .42, .92, .50);
    for (int s = -1; s <= 1; s += 2) for (int i = 0; i < 3; i++) S.push_back({{-.81, s*(.06+.12*i), -.045}, {1, 0, 0}, {0, 0, -1}, .12*.165, .165, 3.7, 0, .012, .08, .28, .62, 2, 1, i < 2 ? .8 : 0, 2});   // elevator: + gives nose up, so less lift at the tail
    for (int i = 0; i < 3; i++) S.push_back({{-.84, 0, -(.06+.10*i)}, {1, 0, 0}, {0, 1, 0}, .10*.19, .19, 3.0, 0, .012, .10, .35, .62, 3, 1, i < 2 ? .8 : .3, 3});
    D fx[5] = {.42, .18, -.05, -.32, -.62}, fa[5] = {.030, .038, .040, .032, .020}; for (int i = 0; i < 5; i++) { S.push_back({{fx[i], 0, -.01}, {1, 0, 0}, {0, 1, 0}, fa[i], .24, 1.9, 0, .010, .22, .60, 0, 0, 0, i < 3 ? .5 : .3, 0}); S.push_back({{fx[i], 0, -.01}, {1, 0, 0}, {0, 0, -1}, fa[i]*.8, .24, 1.2, 0, .008, .3, .70, 0, 0, 0, 0, 0}); }
    for (int s = -1; s <= 1; s += 2) W.push_back({{.12, s*.20, .235}, .042, 4.5e-5, 1500, 38, .9, .035, 0}); W.push_back({{-.97, 0, .06}, .016, 1e-6, 700, 12, .6, .05, 1});
    for (V r : {V{.6, 0, 0}, V{0, 1, 0}, V{0, -1, 0}, V{-.95, 0, -.3}, V{.1, 0, .1}, V{0, 0, -.12}, V{-.85, .35, -.04}, V{-.85, -.35, -.04}}) P.push_back({r}); }
  if (kind == "car") { m = 4.2; W.push_back({{0, 0, 0}, .055, 1, 1, 1, 1, 1, 0}); }
  if (kind == "glider") { m = ev("m", 6.5); I = {.75, .42, 1.12}; Tmax = 0; Vp = 100; Dp = .3; Smax[0] = Smax[1] = Smax[2] = .35;
    wing(1.5, .235, .13, .015, .0, .02, .05, .025, 5.6, .0075, .021, .20, .45, .95, .42, 14);
    for (int s = -1; s <= 1; s += 2) for (int i = 0; i < 2; i++) S.push_back({{-.98, s*(.07+.13*i), -.12}, {1, 0, 0}, {0, 0, -1}, .13*.12, .12, 4.0, 0, .008, .06, .26, .8, 2, 1, 0, 2});
    for (int i = 0; i < 2; i++) S.push_back({{-1.0, 0, -(.05+.12*i)}, {1, 0, 0}, {0, 1, 0}, .12*.17, .17, 3.2, 0, .008, .09, .3, .5, 3, 1, 0, 3});
    D fx[4] = {.38, .12, -.2, -.6}, fa[4] = {.022, .026, .018, .012}; for (int i = 0; i < 4; i++) { S.push_back({{fx[i], 0, 0}, {1, 0, 0}, {0, 1, 0}, fa[i], .24, 1.7, 0, .006, .2, .6, 0, 0, 0, 0, 0}); S.push_back({{fx[i], 0, 0}, {1, 0, 0}, {0, 0, -1}, fa[i]*.8, .24, 1.2, 0, .004, .3, .7, 0, 0, 0, 0, 0}); } }
  if (kind == "paper") { m = ev("m", .26); I = {.0028, .0125, .0145}; Tmax = 0; Vp = 30; Dp = .1; elevon = true;
    // a dart: long root chord, pointed tips. quarter chord line swept back, CG at the origin
    wing(.33, .80, .10, .115, -.29, 0, .05, .0, 2.35, .018, .22, .42, .12, .95, .30, 10);
    for (int i = 0; i < 4; i++) S.push_back({{.30-.21*i, 0, .035}, {1, 0, 0}, {0, 1, 0}, .012+.006*i, .8, 1.6, 0, .012, .3, .5, 0, 0, 0, 0, 0});
    for (int k = -1; k <= 1; k += 2) S.push_back({{-.37, k*.31, -.035}, {1, 0, 0}, {0, 1, 0}, .010, .14, 2.6, 0, .012, .15, .4, 0, 0, 0, 0, 0}); }   // the folded up wing tips
}
struct St { V p, v, w; Q q; V a; } b; D del = 0, sv[5] = {0}, thr = 0, tnow = 0, clw = 0, gl = 1, as_ = 0, alp = 0, beltv = 0, beltx = 0, wsN = 0, Thr = 0, lit = 0, dist_ = 0; bool held = true, dead = false, both = false, doorDone = false; D tdead = 0, gmax = 0; uint16_t pw[16];
// the wind at a place, by wm: 0 the same everywhere, 1 behind a ridge (nothing under the sloped layer, the full wind above it), 2 a street between tall buildings
static V wind(V p) { int md = (int)ev("wm", 0); D n = ev("wn", 0), e = ev("we", 0); if (md == 1) { // ridge line along east at north 0, wind from the south (towards +n). Behind it the layer drops slowly
    D h = -p.z, z0 = -p.x*ev("lay", .08); D k = sm(-ev("lt", 3), ev("lt", 3), h-z0); if (p.x < 0) k = 1; D up = p.x < 0 ? .25*n*sm(-60, -5, p.x) : 0; return {n*k-(p.x > 0 ? .10*n*(1-k) : 0), 0, -up}; }
  if (md == 2) { D h = -p.z, k = .35+.65*sm(10, 70, h); D g = 1+.25*sin(tnow*.9+p.x*.03)+.18*sin(tnow*2.3+1+p.y*.05); return {n*k*g, e*k*(1+.3*sin(tnow*1.3+2)+.2*sin(tnow*3.1)), -.6*sin(p.x*.05+tnow*.5)*k}; }
  return {n, e, 0}; }
static D beltAt(V p) { D L = ev("bL", 0), Wd = ev("bW", 1.6); return L > 0 && p.x > ev("bx", 0) && p.x < ev("bx", 0)+L && fabs(p.y-ev("by", 0)) < Wd ? beltv : 0; }
static D floorAt(V p) { D L = ev("bL", 0); if (L > 0) { bool on = p.x > ev("bx", 0) && p.x < ev("bx", 0)+L && fabs(p.y-ev("by", 0)) < ev("bW", 1.6); return on ? 0 : ev("bh", 0); } return ev("fl", 0); }   // height of the floor in z down
static void carstep(D dt) { D m = 4.2, thr_ = cl((pw[2]-1500)/500.0, -1, 1), vm = 20; static D bv = 0; bv += cl(-ev("bv", 0)-bv, -ev("ba", 60)*dt, ev("ba", 60)*dt); beltv = bv; beltx += bv*dt; D rel = b.v.x-beltAt(b.p); D tq = 34*(thr_-rel/vm); D f = cl(tq, -.8*m*G, .8*m*G); if (thr_ == 0) f = -cl(rel*4, -12, 12); f -= cl(rel/.1, -1, 1)*.02*m*G; b.a = {f/m, 0, -G}; b.v.x += f/m*dt; b.p.x += b.v.x*dt; thr = fabs(thr_); wsN += rel*dt; W[0].w = rel/.055; as_ = rel; }
static void step(D dt) {
  if (kind == "car") return carstep(dt);
  D k = 1-exp(-dt/.025); D cmd[5]; auto sp = [&](int i) { return pw[i] ? cl((pw[i]-1500)/500.0, -1, 1) : 0.0; }; cmd[0] = sp(0)*Smax[0]; cmd[1] = sp(1)*Smax[1]; cmd[2] = sp(3)*Smax[2]; cmd[3] = sp(0)*Smax[0]; cmd[4] = sp(1)*Smax[1];
  for (int i = 0; i < 5; i++) sv[i] += cl((cmd[i]-sv[i])*k, -9*dt, 9*dt);
  D th = dead || ev("mot", 1) < .5 || !pw[2] ? 0 : cl((pw[2]-1000)/1000.0, 0, 1); thr += (sqrt(th)-thr)*min(1.0, dt/.09);
  D cut = ev("cut", 9), dm = 0; V cg{0, 0, 0}; if (cut < half) { D y0 = cut; dm = .42*(half-y0)/half; cg.y = both ? 0 : -dm*(y0+half)/2/(m-dm); if (both) dm *= 2; } D M = m-dm;       // the right wing ends at y = cut
  V vb = inv(b.q, b.v), wb = b.w; V F{0, 0, 0}, Mo{0, 0, 0}; auto add = [&](V r, V f) { F = F+f; Mo = Mo+cr(r-cg, f); };
  V wc = wind(b.p); V va = vb-inv(b.q, wc); as_ = va.x; alp = atan2(va.z, va.x); D u = max(0.0, va.x);
  Thr = Tmax*thr*(thr-u/Vp); if (Thr < -.04*Tmax) Thr = -.04*Tmax; if (thr < .02) Thr = 0; D A = PI*Dp*Dp/4; D vw = Thr > 0 ? sqrt(u*u+2*Thr/(RHO*A))-u : 0; if (Tmax > 0) { add({.58, 0, 0}, {Thr, 0, 0}); Mo.x -= .028*Thr*Dp/.4; }
  D dw = 2*clw/(PI*wingAR); D cs = 0, cS = 0; lit = 0;
  for (auto &s : S) { if (s.part == 1 && cut < 9 && (both ? fabs(s.r.y) : s.r.y) > cut) continue; V r = s.r; V v = va+cr(wb, r-cg); if (ev("wm", 0) == 1) { V pw_ = b.p+rot(b.q, r); v = vb+cr(wb, r-cg)-inv(b.q, wind(pw_)); }
    D uu = dot(v, s.c)+s.wash*vw, vn = dot(v, s.n), Vl2 = uu*uu+vn*vn; if (Vl2 < 1e-6) continue; D Vl = sqrt(Vl2); D al = atan2(-vn, uu); D df = 0; switch (s.ax) { case 1: df = sv[0]*s.sg; break; case 2: df = -sv[1]; break; case 3: df = -sv[2]; break; case 4: df = -sv[3]; break; case 5: df = -sv[4]; break; }
    if (s.part == 2) al -= dw; D ae = al+s.inc+s.tau*df; if (ae > PI) ae -= 2*PI; if (ae < -PI) ae += 2*PI; D aa = fabs(ae), z = 1/(1+exp(-(aa-s.st)*32)); D si = sin(ae), co = cos(ae); D CL = (1-z)*s.a*si*co+z*2*(ae > 0 ? 1 : -1)*si*si*co, CD = s.cd0+(1-z)*s.k*CL*CL*(s.part == 1 ? 1 : 1)+z*(2*pow(fabs(si), 3)); CD += .02*df*df;
    D q = .5*RHO*Vl2*s.S; V L = s.n*(uu/Vl)+s.c*(-vn/Vl), Dr = s.c*(-uu/Vl)+s.n*(-vn/Vl); V f = L*(q*CL)+Dr*(q*CD); add(r, f); if (s.part == 1) { cs += CL*s.S; cS += s.S; Mo.y += q*s.ch*(kind == "paper" ? .012-.45*df : -.035); lit += -f.z; } }
  clw += (cs/max(cS, 1e-6)-clw)*min(1.0, dt/.03); F = F+va*(-.5*RHO*len(va)*(kind == "sport" ? .010 : kind == "glider" ? .0016 : .0006));
  Mo = Mo+V{-wb.x*.004, -wb.y*.006, -wb.z*.006}*(kind == "paper" ? .15 : 1.0);
  // a barn wall across the way at north = dx with an opening dw wide (centre e = dy) and dh tall. Wings that don't fit come off at the posts
  if (E.count("dx") && !doorDone && b.p.x+.10 > ev("dx", 0)) { doorDone = true; D c = ev("dw", 1.2)/2, y0 = ev("dy", 0), worst = 0, top = 0; for (auto &p : P) { V pe = b.p+rot(b.q, p.r); worst = max(worst, fabs(pe.y-y0)); top = max(top, -pe.z); } printf("DOOR %.2f widest %.2f top %.2f gap %.2f\n", tnow, worst, top, c-worst); fflush(stdout);
    if (worst > c) { both = true; E["cut"] = c; dead = true; tdead = tnow; b.v = b.v*.78; b.w = b.w+V{.4, -1.2, .5}; } }
  // wheels and hard points
  beltv = ev("belt", 0) == 2 ? -max(0.0, b.v.x)*ev("bk", 1) : ev("belt", 0) == 1 ? -ev("bv", 0) : 0; { D tgt = beltv; static D bv = 0; bv += cl(tgt-bv, -ev("ba", 60)*dt, ev("ba", 60)*dt); beltv = bv; } beltx += beltv*dt;
  for (auto &w : W) { V r = w.r; V pe = b.p+rot(b.q, r); D d = pe.z+w.R-floorAt(pe); if (d <= 0) { w.w *= exp(-dt/2.5); continue; } V vc = b.v+rot(b.q, cr(wb, r-cg)); D N = cl(w.ks*d+w.kd*vc.z, 0, 400); V f3 = rot(b.q, {1, 0, 0}); D st = w.steer ? sv[2]*ev("ts", .3) : 0; D hd = atan2(f3.y, f3.x)+st; V fw{cos(hd), sin(hd), 0}, sd{-sin(hd), cos(hd), 0}; D vx = dot(vc, fw)-beltAt(pe)*cos(hd), vy = dot(vc, sd)+beltAt(pe)*sin(hd);
    D Fx, kk = w.mu*N/.12; if (ev("brake", 0) > .5) { w.w = 0; Fx = -cl(vx/.12, -1, 1)*w.mu*N; } else { D wn = (w.w+dt*kk*w.R*vx/w.I)/(1+dt*kk*w.R*w.R/w.I); Fx = -kk*(vx-wn*w.R); if (fabs(Fx) > w.mu*N) { Fx = Fx > 0 ? w.mu*N : -w.mu*N; wn = w.w-Fx*w.R/w.I*dt; } w.w = wn; D rr = w.roll*N*w.R/w.I*dt; w.w = fabs(w.w) < rr ? 0 : w.w-(w.w > 0 ? rr : -rr); }
    D Fy = -cl(vy/.10, -1, 1)*w.mu*N; V fe = fw*Fx+sd*Fy+V{0, 0, -N}; add(r+inv(b.q, {0, 0, w.R}), inv(b.q, fe)); }
  for (auto &p : P) { if (both && p.r.y < -.9) p.r.y = -max(cut, .08); if (p.r.y > .9 && cut < 9) { p.r.y = min(1.0, max(cut, .08)); } V pe = b.p+rot(b.q, p.r); D d = pe.z-floorAt(pe); if (d <= 0) continue; V vc = b.v+rot(b.q, cr(wb, p.r-cg)); if (vc.z > 3.0 && !dead) { dead = true; tdead = tnow; printf("CRASH %.2f vz %.1f\n", tnow, vc.z); fflush(stdout); } D N = cl(2500*d+30*vc.z, 0, 600); D h = hypot(vc.x, vc.y); D mu = .5*N*min(1.0, h/.1)/max(h, 1e-6); add(p.r, inv(b.q, {-mu*vc.x, -mu*vc.y, -N})); }
  if (E.count("stop")) { V r{-.98, 0, -.05}, pe = b.p+rot(b.q, r); D x = ev("stop", 0)-pe.x; V vc = b.v+rot(b.q, cr(wb, r-cg)); if (x > 0 && x < .5) add(r, inv(b.q, {max(0.0, 600*x-25*vc.x), -8*vc.y, 0})); }   // a padded bar behind the tail
  if (kind != "sport" && b.p.z > floorAt(b.p) && !held) { if (!dead) { dead = true; tdead = tnow; } b.v = b.v*exp(-dt*20); b.w = b.w*exp(-dt*20); b.p.z = floorAt(b.p); }
  if (held && E.count("lv")) { D A = ev("la", 30); V f = rot(b.q, {1, 0, 0}); b.v = b.v+f*(A*dt); b.p = b.p+b.v*dt; b.w = {0, 0, 0}; b.a = inv(b.q, {0, 0, -G})+V{A, 0, 0}; if (len(b.v) >= ev("lv", 8)) held = false; return; }   // the throw: a steady push along the nose
  if (held) { b.v = {0, 0, 0}; b.w = {0, 0, 0}; b.a = inv(b.q, {0, 0, -G}); gl = 1; return; }
  b.a = F*(1/M); gl = -b.a.z/G; V ae = rot(b.q, b.a); ae.z += G; b.v = b.v+ae*dt; b.p = b.p+b.v*dt; V h = cr(wb, {I.x*wb.x, I.y*wb.y, I.z*wb.z}); b.w = {wb.x+(Mo.x-h.x)/I.x*dt, wb.y+(Mo.y-h.y)/I.y*dt, wb.z+(Mo.z-h.z)/I.z*dt}; D wl = len(b.w); if (wl > 60) b.w = b.w*(60/wl);
  Q dq = mul(b.q, {0, b.w.x*dt/2, b.w.y*dt/2, b.w.z*dt/2}); b.q = {b.q.w+dq.w, b.q.x+dq.x, b.q.y+dq.y, b.q.z+dq.z}; D nn = sqrt(b.q.w*b.q.w+b.q.x*b.q.x+b.q.y*b.q.y+b.q.z*b.q.z); b.q = {b.q.w/nn, b.q.x/nn, b.q.y/nn, b.q.z/nn}; }
static void row(FILE *f) { V w = wind(b.p); D r[] = {tnow, b.p.x, b.p.y, b.p.z, b.q.w, b.q.x, b.q.y, b.q.z, b.v.x, b.v.y, b.v.z, b.w.x, b.w.y, b.w.z, /*14*/ as_, alp, Thr, thr, gl, /*19*/ sv[0], sv[1], sv[2], sv[3], sv[4], /*24*/ W.size() ? W[0].w : 0, beltv, beltx, w.x, w.y, w.z, /*30*/ ev("cut", 9), (D)dead, (D)held, lit, clw, /*35*/ (D)pw[0], (D)pw[1], (D)pw[2], (D)pw[3], (D)both}; fwrite(r, 8, 40, f); }
static void set(string n, D x) { E[n] = x; if (n == "go") { held = false; } if (n == "vx") { b.v = rot(b.q, {x, 0, 0}); held = false; } if (n == "m") m = x; }
static volatile bool run = true; static void bye(int) { run = false; }
int main(int c, char **a) { kind = a[1]; int inst = atoi(a[2]); FILE *f = fopen(a[3], "wb"); signal(SIGTERM, bye); signal(SIGINT, bye); for (int i = 4; i < c; i++) { char *e = strchr(a[i], '='); if (e) E[string(a[i], e-a[i])] = atof(e+1); } build(); if (kind == "sport") wingAR = 8; else if (kind == "glider") wingAR = 16; else wingAR = 1.6;
  b.p = {ev("n0", 0), ev("e0", 0), ev("d0", 0)}; b.q = eul(ev("r0", 0)*PI/180, ev("p0", 0)*PI/180, ev("y0", 0)*PI/180); b.v = b.w = {0, 0, 0}; b.a = {0, 0, -G}; held = ev("held", 0) > .5; if (kind == "sport" && !held) { b.p.z += -.235; b.q = eul(0, .19, ev("y0", 0)*PI/180); }
  int k = socket(AF_INET, SOCK_DGRAM, 0), j = socket(AF_INET, SOCK_DGRAM, 0); sockaddr_in s{}; s.sin_family = AF_INET; s.sin_addr.s_addr = inet_addr("127.0.0.1"); s.sin_port = htons(9002+10*inst); if (bind(k, (sockaddr *)&s, sizeof s)) { perror("bind"); return 1; } s.sin_port = htons(9100+inst); bind(j, (sockaddr *)&s, sizeof s); fcntl(j, F_SETFL, O_NONBLOCK); timeval tv{0, 300000}; setsockopt(k, SOL_SOCKET, SO_RCVTIMEO, &tv, sizeof tv);
  uint32_t last = 0; bool any = false; D nextlog = 0; char bf[1024];
  while (run) { int g; while ((g = recv(j, bf, 1000, 0)) > 0) { bf[g] = 0; char *q = strtok(bf, " \n="); while (q) { char *z = strtok(0, " \n="); if (!z) break; set(q, atof(z)); q = strtok(0, " \n="); } }
    sockaddr_in fr; socklen_t fl = sizeof fr; g = recvfrom(k, bf, 1000, 0, (sockaddr *)&fr, &fl); if (g < 40) continue; uint16_t rate; uint32_t fc; memcpy(&rate, bf+2, 2); memcpy(&fc, bf+4, 4); memcpy(pw, bf+8, 32);
    if (!any || fc != last) { any = true; last = fc; D dt = 1.0/max<int>(rate, 50); int n = max(1, (int)ceil(dt*1600-1e-6)); for (int i = 0; i < n; i++) { tnow += dt/n; step(dt/n); } if (tnow >= nextlog) { row(f); fflush(f); nextlog = tnow+.005; } }
    V w = wind(b.p); int L = snprintf(bf, 1000, "\n{\"timestamp\":%.6f,\"imu\":{\"gyro\":[%.6f,%.6f,%.6f],\"accel_body\":[%.5f,%.5f,%.5f]},\"position\":[%.4f,%.4f,%.4f],\"quaternion\":[%.7f,%.7f,%.7f,%.7f],\"velocity\":[%.4f,%.4f,%.4f],\"airspeed\":%.3f}\n", tnow, b.w.x, b.w.y, b.w.z, b.a.x, b.a.y, b.a.z, b.p.x, b.p.y, b.p.z, b.q.w, b.q.x, b.q.y, b.q.z, b.v.x, b.v.y, b.v.z, max(0.0, as_)); sendto(k, bf, L, 0, (sockaddr *)&fr, fl); (void)w; }
  fclose(f); printf("END t %.1f\n", tnow); return 0; }
