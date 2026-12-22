"""Runs ArduPilot's own walking robot physics (libraries/SITL/examples/JSON/pybullet/walking_robot.py, unmodified) without a
window, adds an obstacle course to its world and logs the body, the twelve leg joints and the loose props at 50 Hz.
args: out.json course(0/1)"""
import sys, os, json, math, runpy, atexit, signal, random
import pybullet as p
AP = os.environ.get('ARDUPILOT_DIR', '/root/ardupilot'); D = AP + '/libraries/SITL/examples/JSON/pybullet'
out, course = os.path.abspath(sys.argv[1]), int(sys.argv[2]); os.chdir(D)
R = random.Random(7); robot = None; props = []; boxes = []; rows = []; n = 0; dt = .001; t = 0.0; thrown = 0; t_reset = 0.0
J = [0, 1, 2, 4, 5, 6, 8, 9, 10, 12, 13, 14]
_step, _load, _ts, _con = p.stepSimulation, p.loadURDF, p.setTimeStep, p.connect
p.connect = lambda *a, **k: _con(p.DIRECT)
def box(c, h, rpy=(0, 0, 0), mu=1.0):
    b = p.createMultiBody(0, p.createCollisionShape(p.GEOM_BOX, halfExtents=h), -1, c, p.getQuaternionFromEuler(rpy)); p.changeDynamics(b, -1, lateralFriction=mu); boxes.append([c, h, rpy]); return b
def build():
    # x forward, y left, z up, metres. The robot is about 1.5 m long and stands about 1.3 m tall
    for i in range(30):
        h = R.uniform(.04, .12); box((R.uniform(4.5, 8.8), R.uniform(-1.9, 1.9), h / 2), (R.uniform(.2, .45), R.uniform(.2, .45), h / 2), (0, 0, R.uniform(0, 3)))
def load(f, *a, **k):
    global robot
    r = _load(f, *a, **k)
    if 'quadruped' in f:
        robot = r
        if course: build()
    return r
def setdt(x): globals().__setitem__('dt', x); _ts(x)
def throw(kind):
    """a ball aimed at the body from the side"""
    q, _ = p.getBasePositionAndOrientation(robot); v, _ = p.getBaseVelocity(robot); s = 1 if len(props) % 2 else -1; m, r = [(6, .22), (15, .28), (60, .4)][kind]
    T = .75; x0 = [q[0] + 1.5, q[1] + s * 7, 1.2]; tgt = [q[0] + v[0] * T + R.uniform(-.3, .3), q[1], q[2] + .1]
    b = p.createMultiBody(m, p.createCollisionShape(p.GEOM_SPHERE, radius=r), -1, x0); p.changeDynamics(b, -1, restitution=.6, rollingFriction=.02)
    p.resetBaseVelocity(b, [(tgt[0] - x0[0]) / T, (tgt[1] - x0[1]) / T, (tgt[2] - x0[2] + 5 * T * T) / T]); props.append((b, r, m))
def step():
    global n, t, thrown
    _step(); n += 1; t += dt; k = max(1, round(.02 / dt))
    if robot is not None and t - t_reset < 4:      # hold the body level, feet just touching, until the servos have real commands: otherwise it flips on spawn
        lo = min(p.getAABB(robot, l)[0][2] for l in range(-1, p.getNumJoints(robot))); q = p.getBasePositionAndOrientation(robot)[0]
        p.resetBasePositionAndOrientation(robot, [0, 0, q[2] - (lo - .02)], [0, 0, 0, 1]); p.resetBaseVelocity(robot, [0, 0, 0], [0, 0, 0])
    if robot is not None and n % k == 0:
        q, o = p.getBasePositionAndOrientation(robot)
        rows.append([round(t, 3), *[round(x, 4) for x in q], *[round(x, 5) for x in o], *[round(s[0], 4) for s in p.getJointStates(robot, J)], [[*[round(x, 3) for x in p.getBasePositionAndOrientation(b)[0]]] for b, _, _ in props]])
        TH = [(27.5, 0), (28.3, 0), (29.1, 1), (29.9, 1), (30.6, 0), (31.2, 1), (32.2, 2)]
        if course and thrown < len(TH) and q[0] > TH[thrown][0]: throw(TH[thrown][1]); thrown += 1
# the upstream reset() calls a pybullet name that doesn't exist, so give it one
def rst(r, pos, ori):
    global t_reset
    t_reset = t; p.resetBasePositionAndOrientation(r, [0, 0, 1.6], ori)
p.reset_Base_Position_And_Orientations = rst
p.loadURDF, p.setTimeStep, p.stepSimulation = load, setdt, step
def save(*_):
    json.dump(dict(rows=rows, boxes=boxes, balls=[[r, m] for _, r, m in props]), open(out, 'w')); os._exit(0)
signal.signal(signal.SIGTERM, save); signal.signal(signal.SIGINT, save)
sys.argv = ['walking_robot.py']; runpy.run_path(D + '/walking_robot.py', run_name='__main__')
