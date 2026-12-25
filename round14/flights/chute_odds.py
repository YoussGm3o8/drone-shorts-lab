"""How often does the parachute open? One motor dies at 25 m, at a random moment, over and over. usage: chute_odds.py <instance> <trials> <stock|fixed>  -> runs/odds/<...>.json"""
import sys, os, json, random; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'lib'))
from sim import *
k, n, w = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]; R = []
P = dict(CHUTE_ENABLED=1, CHUTE_TYPE=10, SERVO9_FUNCTION=27, SIM_PARA_ENABLE=1, SIM_PARA_PIN=9, FS_CRASH_CHECK=1, FRAME_TYPE=1, SIM_PARA_CDA=1.8, SIM_PARA_TOPEN=.9, CHUTE_DELAY_MS=0, CHUTE_CRT_SINK=0)
s, v = copter(f'odds_{w}{k}', P, model='x', inst=20 + k, reboot=True, speedup=4)
try:
    for i in range(n):
        if i: setp_all(v, dict(SIM_ENGINE_FAIL=0)); v = restart(s); assert v.ready(240)
        up(v, 25); sleep(v, random.uniform(.5, 2)); m = len(v.texts); setp_all(v, dict(SIM_ENGINE_FAIL=1)); t = now(v)
        v.wait(lambda: v.ned()[2] > -.3 and now(v) - t > 1, 40); y = v.ned(); sleep(v, 1)
        T = [str(q) for q in v.texts[m:]]; o = any('Released' in q for q in T); h = [q for q in T if 'Hit ground' in q]; R.append((o, round(now(v) - t, 2), h[:1])); print(w, k, i, R[-1], flush=True); json.dump(R, open(R10 / 'runs' / f'odds_{w}{k}.json', 'w'))
finally: s.finish()
