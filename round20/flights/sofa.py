"""Eight 60 inch motors in a coaxial X, bolted under a sofa, a bathtub and a piano. Drag race: full stick forward at the same 30 degree lean limit, full stick back at the 200 m line, then BRAKE.
python sofa.py sofa bath piano"""
from am import *; from multiprocessing import Pool; import traceback
# empty weight of the furniture (kg), its size as flown (length along the flight, width, height, m), drag area seen from the front (m2, frontal area times about 1.1 for a box, .8 for the tub's round nose, plus .35 for arms and motors)
F = {'sofa': (45, (.92, 2.05, .85), 2.05*.80*1.1+.35), 'bath': (120, (1.70, .75, .60), .75*.60*.8+.35), 'piano': (230, (.62, 1.50, 1.28), 1.50*1.28*1.1+.35)}
RIG, BAT = 58., 34.   # 8 motors with props and arms, battery
def spec_(n):
    kg, s, cda = F[n]; ax, ay = 1.25, max(1.25, s[1]/2+.86); P = [(ax, ay, 'ccw'), (ax, -ay, 'cw'), (-ax, -ay, 'ccw'), (-ax, ay, 'cw')]; U = [(ax, -ay, 'ccw'), (ax, ay, 'cw'), (-ax, ay, 'ccw'), (-ax, -ay, 'cw')]
    return {'name': n, 'frame': {'class': 4, 'type': 1}, 'mass': {'min_kg': kg+RIG+BAT, 'max_kg': (kg+RIG+BAT)*1.02, 'arm_kg': 1.9, 'body_size_m': list(s), 'payload_position_m': [0, 0, 0], 'payload_size_m': [.3, .3, .3]},
        'battery': {'cells': 14, 'mass_kg': BAT, 'position_m': [0, 0, s[2]/2], 'size_m': [.6, .5, .15]}, 'motor': {'kv': 50, 'mass_kg': 4.6, 'stator_diameter_mm': 180, 'stator_height_mm': 30}, 'prop': {'diameter_in': 60, 'pitch_in': 20, 'blades': 2, 'mass_kg': .75}, 'esc': {'telemetry': True},
        'aero': {'body_drag_area_m2': round(cda, 2)}, 'motors': [{'position_m': [x, y, -.12 if i < 1 else .12], 'spin': sp} for i, L in enumerate((P, U)) for x, y, sp in L]}
def fly(n):
    try:
        p = predict(parse_spec(spec_(n))); v = p.vehicle; m = sum(F[n][:1]) + RIG + BAT; print(n, 'mass', m, 'CdA', round(F[n][2], 2), 'ANGLE_MAX', p.values.get('ATC_ANGLE_MAX'), 'hover', p.values.get('MOT_THST_HOVER'), flush=True)
        with sitl.Sitl(v, R/'runs'/f'sofa_{n}', p.values | {'FENCE_ENABLE': 0, 'FS_CRASH_CHECK': 0, 'ATC_ANGLE_MAX': 30}, p.script, payload=0., speedup=4, instance=20+list(F).index(n), rough=sitl.Rough(seed=5, gust=.4)) as s:
            s.wait_ready(); s.mode('ALT_HOLD'); s.pump(3); s.arm(); r = Rec(s); r.mark('go'); T0 = s.airframe.time; t = lambda: s.airframe.time-T0; af = s.airframe; f0 = af.step; k = .5*1.225*F[n][2]/m
            def step(pwm, dt): sitl.LINEAR_DRAG = k*math.dist(af.vel, af.wind); f0(pwm, dt)   # the plant slows wingless craft by the same rate whatever they weigh; here it's air drag on the real front area
            af.step = step; s.rc[2] = 1500; s.pump(1.); s.rc[2] = 1800; s.pump(until=lambda: s.alt > 2.6 or t() > 20, timeout=30); s.rc[2] = 1500; s.mode('LOITER'); r.mark('hover')
            s.pump(until=lambda: t() > 14, timeout=20); s.mode('ALT_HOLD'); s.pump(.5); x0 = af.pos[0]; r.mark('race'); s.rc[1] = 1000; s.pump(until=lambda: af.pos[0]-x0 > 200, timeout=60); r.mark('line'); s.rc[1] = 2000; vm = np.linalg.norm(af.vel)
            s.pump(until=lambda: af.vel[0] < .8, timeout=40); s.rc[1] = 1500; s.mode('LOITER'); r.mark('stop'); x1 = af.pos[0]; s.pump(6); r.mark('end'); r.save(f'sofa_{n}')
            mk = {m[1]: m[0] for m in r.marks}; print(n, 'race %.2f s' % (mk['line']-mk['race']), 'top %.1f m/s %.0f km/h' % (vm, vm*3.6), 'stop %.0f m after the line' % (x1-x0-200), flush=True)
    except Exception: traceback.print_exc()
if __name__ == '__main__':
    with Pool(3) as po: po.map(fly, sys.argv[1:] or list(F), chunksize=1)
