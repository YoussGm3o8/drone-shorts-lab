"""AutoTune from soft starting gains. Same stick test before and after. ArduCopter AUTOTUNE, roll axis then pitch. -> runs/autotune/flight.BIN"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'lib'))
from sim import *
s, v = copter('autotune', dict(LOG_BITMASK=65535 | 1 << 17 | 1 << 19, ATC_RAT_RLL_P=.04, ATC_RAT_RLL_I=.04, ATC_RAT_RLL_D=.0002, ATC_RAT_PIT_P=.04, ATC_RAT_PIT_I=.04, ATC_RAT_PIT_D=.0002, ATC_ANG_RLL_P=36, ATC_ANG_PIT_P=36,
    AUTOTUNE_AXES=3, AUTOTUNE_AGGR=.1, AUTOTUNE_MIN_D=.0004, AUTOTUNE_GMBK=0), speedup=1, inst=7)
def test(tag):
    v.mode('ALT_HOLD'); rc(v, ch1=1500, ch2=1500, ch3=1500, ch4=1500); sleep(v, 2); mark(v, tag)
    for p in (1900, 1100, 1500): rc(v, ch1=p); sleep(v, 1.2)
    sleep(v, 2)
try:
    rc(v, ch3=1000); up(v, 12); rc(v, ch3=1500); test('before'); v.mode('LOITER'); sleep(v, 4); mark(v, 'tune'); v.mode('AUTOTUNE')
    ok = v.wait(lambda: any('Success' in t or 'Failed' in t for _, t in v.texts), 700); print('ok', ok); mark(v, 'tuned')
    sleep(v, 1); rc(v, ch3=1300); v.wait(lambda: v.ned() and -v.ned()[2] < .15, 60, .05); rc(v, ch3=1000); v.wait(lambda: not v.armed(), 60); sleep(v, 1)
    for p in ('ATC_RAT_RLL_P', 'ATC_RAT_RLL_D', 'ATC_ANG_RLL_P', 'ATC_RAT_PIT_P', 'ATC_RAT_PIT_D'):
        v.c.param_fetch_one(p); m = v.c.recv_match(type='PARAM_VALUE', blocking=True, timeout=5); print(m.param_id, m.param_value)
    rc(v, ch3=1000); up(v, 12); rc(v, ch3=1500); test('after'); v.mode('LAND'); v.wait(lambda: not v.armed(), 60)
finally: s.finish()
