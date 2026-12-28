from am import *
from ardumorph import export, frames
import inspect
HINGE, L = .06, .19; PROP = 7
def spec_(b, tw=0.):
    s = math.sqrt(.5); c, sn = math.cos(b), math.sin(b); r = HINGE+L*c; u = (s, s)
    P = [([u[0]*r, u[1]*r, -L*sn-.0], 'ccw', [-u[0]*sn, -u[1]*sn, -c])]
    R = HINGE+L; P += [([-s*R, -s*R, 0.], 'ccw', [0, 0, -1.]), ([s*R, -s*R, 0.], 'cw', [0, 0, -1.]), ([-s*R, s*R, 0.], 'cw', [0, 0, -1.])]
    return {'name': 'bend', 'mass': {'min_kg': 1.25, 'max_kg': 1.30, 'arm_kg': .05, 'body_size_m': [.16, .10, .05], 'payload_position_m': [0, 0, 0], 'payload_size_m': [.03, .03, .03]}, 'battery': {'cells': 6, 'mass_kg': .40, 'position_m': [0, 0, .0], 'size_m': [.10, .045, .045]},
        'motor': {'kv': 1300, 'mass_kg': .055, 'stator_diameter_mm': 28, 'stator_height_mm': 7}, 'prop': {'diameter_in': PROP, 'pitch_in': 4, 'blades': 3, 'mass_kg': .009}, 'motors': [{'position_m': list(map(float, p)), 'spin': sp, 'axis': list(map(float, a))} for p, sp, a in P]}
if __name__ == '__main__':
    for d in (0, 15, 30, 45, 60, 70, 75, 80, 85, 90, 100, 110, 120):
        try:
            p = predict(parse_spec(spec_(math.radians(d)))); v = p.values
            print(d, 'hov %.3f' % v.get('MOT_THST_HOVER', 0), {k: round(float(v[k]), 4) for k in ('ATC_RAT_RLL_P', 'ATC_RAT_PIT_P', 'ATC_RAT_YAW_P', 'ATC_ANG_RLL_P', 'ATC_ANG_YAW_P')}, flush=True)
        except Exception as e: print(d, 'ERR', str(e)[:300], flush=True)
    print([k for k in vars(p)]); import re; i = p.script.find('load_factors'); print(p.script[max(0, i-2500):i+400])
