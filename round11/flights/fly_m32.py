"""32 motors, lose them one by one. args: tag seed|quad [gap s]. seed: random order. quad: always the same corner first."""
import sys, random; sys.path.insert(0, __file__.rsplit('/', 2)[0] + '/lib10')
from sim import *
import pathlib
tag, how = sys.argv[1], sys.argv[2]; gap = float(sys.argv[3]) if len(sys.argv) > 3 else 1.2; O = list(range(1, 33))
if how.isdigit(): random.Random(int(how)).shuffle(O)
else: O = [m for c in (1, 2, 3, 4) for m in O if (m - 1) % 4 == c - 1]
f = pathlib.Path(f'/tmp/{tag}'); f.mkdir(exist_ok=True); src = pathlib.Path(__file__).with_name('m32_fail.lua').read_text().replace('--ORDER--', ', '.join(map(str, O))); (f / 'm32_fail.lua').write_text(src)
AP_ = pathlib.Path(AP); S = Sitl(tag, 'copter', 'dotriaconta_octaquad_x', ['copter.parm', 'copter-dotriaconta_octaquad_x.parm'], home=HOME, speedup=float(os.environ.get('SPEED', 3)), inst=int(sys.argv[4]), scripts=[f / 'm32_fail.lua', AP_ / 'libraries/AP_Scripting/examples/MotorMatrix_dotriaconta_octaquad_x.lua'])
v = S.launch(); setp_all(v, {'SCR_ENABLE': 1, 'SERVO_32_ENABLE': 1, 'SCR_HEAP_SIZE': 400000, 'LOG_BITMASK': 65535 | 1 << 17, 'WP_YAW_BEHAVIOR': 0, 'ARMING_SKIPCHK': -1, 'FS_CRASH_CHECK': 0}); v = restart(S); assert v.ready(200)
up(v, float(os.environ.get('ALT', 25))); print('ORDER', O); sleep(v, 4); z = lambda: -v.ned()[2]
K = int(sys.argv[5]) if len(sys.argv) > 5 else 32
for n in range(1, K + 1):
    if K < 32: gap = 1.6 - .06 * n
    v.setp('KILL_N', n); mark(v, f'k{n}'); t0 = now(v)
    while now(v) - t0 < gap: v.pump(.02)
    a = v.get('ATTITUDE'); print(n, 'motor', O[n - 1], 'alt %.1f roll %.0f pitch %.0f yaw %.0f' % (z(), a.roll * 57.3, a.pitch * 57.3, a.yaw * 57.3), flush=True)
    if z() < 1: break
if K < 32:
    sleep(v, 5); mark(v, 'land'); v.mode('LAND'); t0 = now(v)
    while v.armed() and now(v) - t0 < 90: v.pump(.02)
    a = v.get('ATTITUDE'); mark(v, 'down'); print('landed', z(), a.roll * 57.3, a.pitch * 57.3)
sleep(v, 3); S.finish()
