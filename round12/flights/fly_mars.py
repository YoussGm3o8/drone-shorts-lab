"""ArduCopter on Mars: gravity 3.71, air of 0.020 kg/m3 (ArduMorph's plant, two constants changed).
fly_mars.py earth  the normal 10 inch quad at full throttle
fly_mars.py stock  44 inch rotors, unmodified ArduCopter
fly_mars.py mars   44 inch rotors, ArduCopter with GRAVITY_MSS = 3.71: out to a rock, a hard stop, back, land"""
import sys, marsair
w = sys.argv[1]
from am import *
from fly_fewest import goto
if w == 'earth':   # tuned and modelled in our air, then its propellers get the thin air: thrust and torque scale with density
    from dataclasses import replace
    d = spec('quad10'); G, RHO = marsair.P.G, marsair.P.RHO
    try: predict(parse_spec(d))
    except Exception as e: print('ArduMorph says:', e)
    marsair.A.G = marsair.P.G = 9.80665; marsair.A.RHO = marsair.P.RHO = 1.225; p = predict(parse_spec(d)); vals, scr, veh = p.values, p.script, p.vehicle; k = RHO/1.225
    marsair.A.G = marsair.P.G = G; marsair.A.RHO = marsair.P.RHO = RHO
    print([f for f in dir(veh) if 'prop' in f]); veh = replace(veh, prop=replace(veh.prop, k_t=veh.prop.k_t*k, k_q=veh.prop.k_q*k)) if hasattr(veh, 'prop') else veh
else: p = predict(parse_spec(spec(str(R/'flights/mars.toml')))); veh, vals, scr = p.vehicle, p.values, p.script
print({k: v for k, v in vals.items() if 'HOVER' in k or 'RAT_RLL' in k}); x = p.low; print(p.report[:600] if isinstance(p.report, str) else '')
with sitl.Sitl(veh, R/f'runs/mars_{w}', vals, scr, payload=0.0, speedup=float(os.environ.get('SPEED', 3)), instance=dict(earth=24, stock=25, mars=26)[w], rough=None) as s:
    r = Rec(s)
    if w == 'earth':
        s.wait_ready(); s.mode('STABILIZE'); s.arm(); r.mark('armed'); s.pump(2); r.mark('full'); s.rc[2] = 2000; s.pump(8); r.mark('end'); s.rc[2] = 1000; s.pump(2)
    elif w == 'stock':
        s.pump(40); r.mark('ready?'); m = s.mav.messages.get('EKF_STATUS_REPORT'); print('ekf', m); s.mode('ALT_HOLD'); s.mav.mav.command_long_send(1, 1, 400, 0, 1, 0, 0, 0, 0, 0, 0); s.pump(3); print(s.texts); 
        try: s.arm(); r.mark('forced'); s.rc[2] = 1700; s.pump(12)
        except Exception as e: print('arm', e)
    else:
        s.takeoff(5); r.mark('hover'); s.pump(2); s.mode('GUIDED'); r.mark('go'); goto(s, 40, 0, 6, 1, 60); r.mark('rock'); s.pump(4); goto(s, 40, 22, 6, 1, 60); goto(s, 0, 22, 6, 1, 60); r.mark('back'); s.mode('ALT_HOLD'); s.pump(1); touchdown(s, r)
    print(s.texts[-14:]); r.save(f'mars_{w}')
