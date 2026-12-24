"""A quad lands on the back of a flying plane. Try 1: it only gets told where the plane is. Try 2: position + velocity + acceleration. -> runs/deck_plane, runs/deck_quad
Both simulations run at real time side by side. The contact itself isn't simulated: the quad holds 5 cm above the deck point."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'lib'))
from sim import *
def it(cmd, n, e, alt, p1=0, fr=3): la, lo = ll(n, e); return (cmd, p1, 0, 0, 0, la, lo, alt, fr)
SPD, H = 13, .60    # plane speed, height of the quad's centre over the plane's centre when it stands on the deck
p = Sitl('deck_plane', 'plane', 'plane', [str(AP / 'Tools/autotest/models/plane.parm')], home=HOME, inst=11); v = p.launch()
c = Sitl('deck_quad', 'copter', 'quad:../../flights/slim_quad.json', ['copter.parm'], home=HOME, inst=12); q = c.launch()
try:
    setp_all(v, dict(LOG_BITMASK=65535, AIRSPEED_CRUISE=SPD, AIRSPEED_MIN=10, AIRSPEED_MAX=22, THR_MAX=100, TECS_SPDWEIGHT=1, SIM_WIND_TURB=0))
    setp_all(q, dict(LOG_BITMASK=65535 | 1 << 17, MOT_THST_HOVER=.22, ATC_RAT_RLL_P=.09, ATC_RAT_PIT_P=.09, ATC_RAT_RLL_I=.09, ATC_RAT_PIT_I=.09, ATC_RAT_RLL_D=.0018, ATC_RAT_PIT_D=.0018, INS_GYRO_FILTER=60, WP_SPD=28, WP_ACC=6, ATC_ANGLE_MAX=55, WP_SPD_UP=6, WP_SPD_DN=4, PILOT_SPD_UP=5, WP_ACC_Z=3, PSC_NE_JERK=20, FENCE_ENABLE=0, GUID_TIMEOUT=3))
    for x in (v, q):
        for mid in (M.MAVLINK_MSG_ID_LOCAL_POSITION_NED, M.MAVLINK_MSG_ID_ATTITUDE): x.cmd(M.MAV_CMD_SET_MESSAGE_INTERVAL, mid, 20000)
    print('mission', mission(v, [it(16, 0, 0, 0, fr=0), it(22, 100, 0, 30, p1=12), it(16, 3800, 0, 40), it(16, 6000, 0, 40)]))
    assert v.ready(240) and q.ready(240); up(q, 44)
    for _ in range(400):
        pva(q, [330, 0, -44], [0, 0, 0], [0, 0, 0], 0); q.pump(.05)
        if q.ned()[0] > 325 and abs(q.get('LOCAL_POSITION_NED').vx) < .5: break
    v.mode('AUTO'); assert v.arm(120); mark(v, 'go'); st = {'P': None, 'lp': 0}
    OFF = [0, 0, 0]
    def plane():
        """position, velocity, acceleration of the plane now (its last message moved forward by its age)"""
        v.pump(0); m = v.get('LOCAL_POSITION_NED'); 
        if m is not st['P']:
            if st['P'] is not None:
                o = st['P']; dt = max(.005, (m.time_boot_ms - o.time_boot_ms) / 1000); a = [(getattr(m, k) - getattr(o, k)) / dt for k in ('vx', 'vy', 'vz')]; st['A'] = [.85 * x + .15 * y for x, y in zip(st.get('A', [0, 0, 0]), a)]
            st['P'] = m; st['w'] = time.time()
        d = min(.2, time.time() - st['w'] + .02); a = st.get('A', [0, 0, 0]); return [m.x + m.vx * d, m.y + m.vy * d, m.z + m.vz * d], [m.vx, m.vy, m.vz], a
    def run(T, h, ff, stop=None, tag=''):
        t0 = time.time(); 
        while time.time() - t0 < T:
            P, W, A = plane(); hh = h(time.time() - t0); tg = [P[0], P[1], P[2] - hh]
            if ff: pva(q, tg, W, A)
            else: q.c.mav.set_position_target_local_ned_send(0, q.c.target_system, q.c.target_component, M.MAV_FRAME_LOCAL_NED, 0b100111111000, *tg, 0, 0, 0, 0, 0, 0, 0, 0)
            q.pump(.02); m = q.get('LOCAL_POSITION_NED'); at = q.get('ATTITUDE')
            if time.time() - st['lp'] > 1: st['lp'] = time.time(); print(tag, '%.1f N %.0f  err ahead %.2f side %.2f height %.2f want %.2f  pitch %.0f' % (now(q), P[0], m.x - P[0], m.y - P[1], P[2] - m.z, hh, math.degrees(at.pitch)), flush=True)
            if stop and stop(m, P): return True
    v.wait(lambda: v.ned() and v.ned()[0] > -5 and -v.ned()[2] > 25 and v.ned()[0] > 260, 90, .02); mark(q, 'chase'); mark(v, 'chase')
    run(20, lambda t: 4, False, tag='pos'); mark(q, 'ff'); mark(v, 'ff')
    run(16, lambda t: 4, True, tag='pva'); mark(q, 'down'); mark(v, 'down')
    run(14, lambda t: max(H + .05, 4 - t * .32), True, tag='down'); mark(q, 'deck'); mark(v, 'deck')
    run(8, lambda t: H + .05, True, tag='deck'); mark(q, 'off'); mark(v, 'off')
    run(6, lambda t: H + .05 + t * 1.5, True, tag='off')
finally: c.finish(); p.finish()
