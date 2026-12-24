"""AntennaTracker follows a plane: a slow far pass, a fast close pass, a circle and one pass straight over the top. Both talk over one MAVLink multicast link.
The simulated pan and tilt head is faster than the stock one, see fast_tracker_head.patch. -> runs/trk_plane, runs/trk_ant"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'lib'))
from sim import *
sitl.BIN['tracker'] = 'antennatracker'
def only(v, sid):
    f = v.c.recv_match
    def g(*a, **k):
        while True:
            m = f(*a, **k)
            if m is None or m.get_srcSystem() == sid: return m
    v.c.recv_match = g; v.c.target_system = sid; return v
def it(cmd, n, e, alt, p1=0, fr=3): la, lo = ll(n, e); return (cmd, p1, 0, 0, 0, la, lo, alt, fr)
MC = 'mcast:239.255.145.51:14561'
p = Sitl('trk_plane', 'plane', 'plane', [str(AP / 'Tools/autotest/models/plane.parm')], home=HOME, inst=9, extra=['--sysid', '1', '--serial1', MC]); v = only(p.launch(), 1)
la, lo = ll(150, 0); a = Sitl('trk_ant', 'tracker', 'tracker', [], home=f'{la},{lo},584,0', inst=10, extra=['--sysid', '2', '--serial1', MC]); w = only(a.launch(), 2)
try:
    setp_all(v, dict(LOG_BITMASK=65535, AIRSPEED_CRUISE=22, AIRSPEED_MAX=30, THR_MAX=100, WP_LOITER_RAD=45, ROLL_LIMIT_DEG=55, SERIAL1_PROTOCOL=2, NAVL1_PERIOD=14, WP_RADIUS=30))
    for k in ('MAV2_POSITION', 'SR1_POSITION', 'MAV2_EXTRA3', 'SR1_EXTRA3'): v.setp(k, 20, retries=1)
    setp_all(w, dict(SYSID_TARGET=1, SERVO_YAW_TYPE=2, SERVO_PITCH_TYPE=2, YAW2SRV_P=10, YAW2SRV_I=0, YAW2SRV_D=0, YAW2SRV_FLTE=0, YAW2SRV_FLTT=0, PITCH2SRV_P=10, PITCH2SRV_I=0, PITCH2SRV_D=0, PITCH2SRV_FLTE=0, PITCH2SRV_FLTT=0,
        PITCH_MIN=-90, PITCH_MAX=90, YAW_RANGE=360, MAV_UPDATE_RATE=20, ALT_SOURCE=2, LOG_BITMASK=65535, DISTANCE_MIN=1, SERIAL1_PROTOCOL=2, AHRS_EKF_TYPE=10, LOG_DISARMED=1, SERVO1_REVERSED=1, ARMING_CHECK=0, ARMING_SKIPCHK=-1))
    A = 40
    print('mission', mission(v, [it(16, 0, 0, 0, fr=0), it(22, 100, 60, 30, p1=14), it(16, 500, 120, A), it(16, 620, -20, A), it(16, 460, -50, 26), it(16, -150, -30, 26), it(16, -300, 40, A), it(16, -160, 60, A),
        it(18, 150, 0, 30, p1=2), it(16, 420, 60, 30), it(16, 560, 40, 30), it(16, 470, 0, 24), it(16, 330, 0, 24), it(16, -300, 0, 24), it(16, -500, 60, A), it(16, -1500, 60, A)]))
    print('v ready', v.ready(240)); w.pump(1); print('ant mode', w.mode('AUTO') if hasattr(w, 'mode') else None); w.cmd(400, 1, 21196); 
    v.mode('AUTO'); assert v.arm(120); mark(v, 'go'); t0 = now(v); lk = 0
    while now(v) - t0 < 170:
        v.pump(.02); w.pump(0)
        if now(v) - lk > 2:
            lk = now(v); n = v.ned(); m = w.get('ATTITUDE')
            nv = w.get('NAV_CONTROLLER_OUTPUT'); b = math.degrees(math.atan2(n[1], n[0] - 150)) % 360; el = math.degrees(math.atan2(-n[2], math.hypot(n[1], n[0] - 150)))
            print('%.1f  %.0f %.0f %.0f  bearing %.0f elev %.0f | antenna %.0f %.0f' % (now(v), n[0], n[1], -n[2], b, el, math.degrees(m.yaw) % 360 if m else -1, math.degrees(m.pitch) if m else -1), 'wants', (nv.nav_bearing, round(nv.nav_pitch), nv.wp_dist, round(nv.alt_error)) if nv else '', flush=True)
finally: a.finish(); p.finish()
