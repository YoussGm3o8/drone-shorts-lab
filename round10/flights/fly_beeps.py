"""Throw mode for the beep quiz: armed in the hand with the motors stopped, thrown up (the simulator's shove and twist, so it tumbles), catches itself, then the battery goes low and it lands itself."""
import sys; sys.path.insert(0, __file__.rsplit('/', 2)[0] + '/lib10')
from sim import *
S, v = copter('beeps', {'SIM_SHOVE_Z': -25, 'SIM_SHOVE_X': 2, 'SIM_TWIST_X': 14, 'SIM_TWIST_Y': 9, 'THROW_NEXTMODE': 17, 'THROW_MOT_START': 0, 'BATT_LOW_VOLT': 10.5, 'BATT_FS_LOW_ACT': 1, 'BATT_LOW_TIMER': 2}, inst=95, reboot=True)
v.mode('THROW'); sleep(v, 2); v.arm(); sleep(v, 3); mark(v, 'throw'); [v.c.mav.param_set_send(1, 1, k, 500, 9) for k in (b'SIM_SHOVE_TIME', b'SIM_TWIST_TIME')]
sleep(v, 8); mark(v, 'lowbatt'); v.c.mav.param_set_send(1, 1, b'SIM_BATT_VOLTAGE', 10.0, 9)
v.wait(lambda: not v.armed(), 60); S.finish()
