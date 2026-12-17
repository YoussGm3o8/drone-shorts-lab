#!/usr/bin/env python3
"""Tiltrotor VTOL for ArduPlane QuadPlane + Gazebo Harmonic (ardupilot_gazebo plugin).
Model frame: x forward, y left, z up. Quad X motor numbering as ArduPilot:
M1 front-right CCW, M2 back-left CCW, M3 front-left CW, M4 back-right CW. Front pair tilts (Q_TILT_MASK 5)."""
import math, os, sys
NAME = sys.argv[1] if len(sys.argv) > 1 else "tiltrotor"
OUT = sys.argv[2] if len(sys.argv) > 2 else "models"
BLACK = (0.03, 0.03, 0.035); ORANGE = (1.0, 0.40, 0.0); GREY = (0.25, 0.25, 0.27)
def mat(c, metal=0.2, rough=0.45):
    r, g, b = c
    return (f"<material><ambient>{r} {g} {b} 1</ambient><diffuse>{r} {g} {b} 1</diffuse><specular>0.4 0.4 0.4 1</specular>"
            f"<pbr><metal><metalness>{metal}</metalness><roughness>{rough}</roughness></metal></pbr></material>")
def box(name, pose, size, c): return f"<visual name='{name}'><pose>{pose}</pose><geometry><box><size>{size}</size></box></geometry>{mat(c)}</visual>"
def cyl(name, pose, r, l, c): return f"<visual name='{name}'><pose>{pose}</pose><geometry><cylinder><radius>{r}</radius><length>{l}</length></cylinder></geometry>{mat(c)}</visual>"
def sph(name, pose, r, c): return f"<visual name='{name}'><pose>{pose}</pose><geometry><sphere><radius>{r}</radius></sphere></geometry>{mat(c)}</visual>"
def inertial(m, ixx, iyy, izz): return f"<inertial><mass>{m}</mass><inertia><ixx>{ixx}</ixx><iyy>{iyy}</iyy><izz>{izz}</izz><ixy>0</ixy><ixz>0</ixz><iyz>0</iyz></inertia></inertial>"
def liftdrag(link, cp, fwd, up, area, a0=0.0, cla=4.75, cda=0.06, stall=0.30, cj=None, cj_cl=None):
    s = ("<plugin filename='gz-sim-lift-drag-system' name='gz::sim::systems::LiftDrag'>"
         f"<a0>{a0}</a0><cla>{cla}</cla><cda>{cda}</cda><cma>0</cma><alpha_stall>{stall}</alpha_stall>"
         "<cla_stall>-3.85</cla_stall><cda_stall>-0.92</cda_stall><cma_stall>0</cma_stall>"
         f"<cp>{cp}</cp><area>{area}</area><air_density>1.2041</air_density><forward>{fwd}</forward><upward>{up}</upward>"
         f"<link_name>{link}</link_name>")
    if cj: s += f"<control_joint_name>{cj}</control_joint_name><control_joint_rad_to_cl>{cj_cl}</control_joint_rad_to_cl>"
    return s + "</plugin>"
def control(ch, joint, typ, mult, offset, smin, smax, p, d=0.0, cmax=None, slow=False):
    cm = f"<cmd_max>{cmax}</cmd_max><cmd_min>{-cmax}</cmd_min>" if cmax else ""
    sl = "<controlVelocitySlowdownSim>1</controlVelocitySlowdownSim>" if slow else ""
    return (f"<control channel='{ch}'><jointName>{joint}</jointName><useForce>1</useForce><multiplier>{mult}</multiplier>"
            f"<offset>{offset}</offset><servo_min>{smin}</servo_min><servo_max>{smax}</servo_max><type>{typ}</type>"
            f"<p_gain>{p}</p_gain><i_gain>0</i_gain><d_gain>{d}</d_gain><i_max>0</i_max><i_min>0</i_min>{cm}{sl}</control>")

D = math.radians(40)  # V-tail dihedral
XF, XR, YM = 0.30, -0.30, 0.40   # motor positions
L = []; w = L.append
w("<?xml version='1.0'?>\n<sdf version='1.9'>")
w(f"<model name='{NAME}'>")
# ---------------- airframe
w("<link name='base_link'>")
w("<inertial><pose>0.02 0 0.06 0 0 0</pose><mass>2.6</mass><inertia><ixx>0.22</ixx><iyy>0.16</iyy><izz>0.36</izz><ixy>0</ixy><ixz>0</ixz><iyz>0</iyz></inertia></inertial>")  # CG at wing level, just ahead of the wing lift
w("<collision name='fuse_col'><pose>0 0 0 0 1.5708 0</pose><geometry><cylinder><radius>0.06</radius><length>0.9</length></cylinder></geometry></collision>")
for i, (x, y) in enumerate([(0.15, 0.12), (0.15, -0.12), (-0.25, 0.12), (-0.25, -0.12)]):
    w(f"<collision name='skid_col_{i}'><pose>{x} {y} -0.13 0 0 0</pose><geometry><sphere><radius>0.015</radius></sphere></geometry>"
      "<surface><friction><ode><mu>0.8</mu><mu2>0.8</mu2></ode></friction></surface></collision>")
w(cyl("fuselage", "0 0 0 0 1.5708 0", 0.06, 0.80, BLACK))
w(sph("nose", "0.40 0 0 0 0 0", 0.06, BLACK))
w(cyl("tailcone", "-0.50 0 0.01 0 1.5708 0", 0.035, 0.25, BLACK))
w(sph("canopy", "0.22 0 0.045 0 0 0", 0.055, ORANGE))
w(box("wing", "-0.02 0 0.06 0 0 0", "0.22 1.30 0.022", BLACK))
for s in (1, -1):
    w(box(f"wingtip_{s}", f"-0.04 {s*0.70} 0.06 0 0 0", "0.17 0.10 0.02", ORANGE))
    w(box(f"boom_{s}", f"0 {s*YM} 0.035 0 0 0", "0.72 0.028 0.028", GREY))
    w(cyl(f"rear_pod_{s}", f"{XR} {s*YM} 0.055 0 0 0", 0.024, 0.04, BLACK))
    w(box(f"strut_{s}", f"0.12 {s*0.09} -0.07 0 {0.35} 0", "0.012 0.012 0.15", GREY))
    w(box(f"strut_r_{s}", f"-0.25 {s*0.09} -0.07 0 0 0", "0.012 0.012 0.12", GREY))
    w(box(f"skid_{s}", f"-0.05 {s*0.12} -0.13 0 1.5708 0", "0.012 0.012 0.48", GREY))
w("</link>")
# ---------------- IMU
w("<link name='imu_link'>" + inertial(0.15, 1e-5, 2e-5, 2e-5) +
  "<sensor name='imu_sensor' type='imu'><gz_frame_id>imu_link</gz_frame_id><pose degrees='true'>0 0 0 180 0 0</pose>"
  "<always_on>1</always_on><update_rate>1000</update_rate></sensor></link>")
w("<joint name='imu_joint' type='fixed'><parent>base_link</parent><child>imu_link</child></joint>")
# ---------------- tilting front pods (pivot at wing leading edge, motor 1 right, motor 3 left)
for side, y, m in (("right", -YM, 1), ("left", YM, 3)):
    w(f"<link name='tilt_{side}'><pose>{XF} {y} 0.06 0 0 0</pose>" + inertial(0.10, 1e-4, 1e-4, 1e-4) +
      cyl("nacelle", "0 0 0.02 0 0 0", 0.028, 0.07, ORANGE) + cyl("motor_bell", "0 0 0.06 0 0 0", 0.02, 0.02, GREY) + "</link>")
    w(f"<joint name='tilt_{side}_joint' type='revolute'><parent>base_link</parent><child>tilt_{side}</child>"
      "<axis><xyz>0 1 0</xyz><limit><lower>-0.05</lower><upper>1.62</upper><effort>50</effort></limit>"
      "<dynamics><damping>0.05</damping></dynamics></axis></joint>")
# ---------------- rotors
ROT = {1: ("tilt_right", f"{XF} {-YM} 0.13", "ccw"), 2: ("base_link", f"{XR} {YM} 0.085", "ccw"),
       3: ("tilt_left", f"{XF} {YM} 0.13", "cw"), 4: ("base_link", f"{XR} {-YM} 0.085", "cw")}
for i, (parent, pose, spin) in ROT.items():
    w(f"<link name='rotor_{i}'><pose>{pose} 0 0 0</pose>" + inertial(0.03, 1.2e-5, 2.2e-4, 2.2e-4) +
      "<collision name='col'><geometry><cylinder><length>0.005</length><radius>0.125</radius></cylinder></geometry></collision>"
      f"<visual name='prop'><geometry><mesh><scale>1.25 1.25 1.25</scale><uri>model://iris_with_standoffs/meshes/iris_prop_{spin}.dae</uri></mesh></geometry>{mat(BLACK if i in (2,4) else BLACK)}</visual></link>")
    w(f"<joint name='rotor_{i}_joint' type='revolute'><parent>{parent}</parent><child>rotor_{i}</child>"
      "<axis><xyz>0 0 1</xyz><limit><lower>-1e16</lower><upper>1e16</upper></limit><dynamics><damping>0.004</damping></dynamics></axis></joint>")
# ---------------- control surfaces
for side, s in (("left", 1), ("right", -1)):
    w(f"<link name='aileron_{side}'><pose>-0.155 {s*0.52} 0.06 0 0 0</pose>" + inertial(0.03, 1e-4, 1e-5, 1e-4) +
      box("surf", "-0.025 0 0 0 0 0", "0.05 0.30 0.008", ORANGE) + "</link>")
    w(f"<joint name='aileron_{side}_joint' type='revolute'><parent>base_link</parent><child>aileron_{side}</child>"
      "<axis><xyz>0 1 0</xyz><limit><lower>-0.55</lower><upper>0.55</upper></limit><dynamics><damping>0.1</damping></dynamics></axis></joint>")
for side, s in (("left", 1), ("right", -1)):
    roll = s * D
    cy, cz = s * 0.14 * math.cos(D), 0.02 + 0.14 * math.sin(D)
    w(f"<link name='vtail_{side}_fixed_dummy'><pose>-0.60 {cy:.4f} {cz:.4f} {roll:.4f} 0 0</pose>" + inertial(0.02, 1e-5, 1e-5, 1e-5) +
      box("fin", "0 0 0 0 0 0", "0.12 0.28 0.008", BLACK) + "</link>")
    w(f"<joint name='vtail_{side}_fix' type='fixed'><parent>base_link</parent><child>vtail_{side}_fixed_dummy</child></joint>")
    w(f"<link name='ruddervator_{side}'><pose>-0.66 {cy:.4f} {cz:.4f} {roll:.4f} 0 0</pose>" + inertial(0.02, 1e-5, 1e-5, 1e-5) +
      box("surf", "-0.025 0 0 0 0 0", "0.05 0.28 0.008", ORANGE) + "</link>")
    w(f"<joint name='ruddervator_{side}_joint' type='revolute'><parent>base_link</parent><child>ruddervator_{side}</child>"
      "<axis><xyz>0 1 0</xyz><limit><lower>-0.55</lower><upper>0.55</upper></limit><dynamics><damping>0.1</damping></dynamics></axis></joint>")
# ---------------- systems
w("<plugin filename='gz-sim-joint-state-publisher-system' name='gz::sim::systems::JointStatePublisher'/>")
# rotors: two blade elements each (same as iris, bigger area)
for i, (_, _, spin) in ROT.items():
    sgn = 1 if spin == "ccw" else -1
    for cp in (1, -1):
        w(liftdrag(f"rotor_{i}", f"{0.12*cp} 0 0", f"0 {sgn*cp} 0", "0 0 1", 0.0020, a0=0.3, cla=4.25, cda=0.10, stall=1.4))
    w(f"<plugin filename='gz-sim-apply-joint-force-system' name='gz::sim::systems::ApplyJointForce'><joint_name>rotor_{i}_joint</joint_name></plugin>")
# wing halves (roll damping comes from the split)
for s in (1, -1):
    w(liftdrag("base_link", f"-0.0 {s*0.35} 0.06", "1 0 0", "0 0 1", 0.15, a0=0.05))
    w(liftdrag("base_link", f"-0.10 {s*0.52} 0.06", "1 0 0", "0 0 1", 0.05, a0=0.05,
               cj=f"aileron_{'left' if s>0 else 'right'}_joint", cj_cl=-2.0))
# V-tail: each surface's normal is tilted by the dihedral
for side, s in (("left", 1), ("right", -1)):
    up = f"0 {-s*math.sin(D):.4f} {math.cos(D):.4f}"
    cy, cz = s * 0.14 * math.cos(D), 0.02 + 0.14 * math.sin(D)
    w(liftdrag("base_link", f"-0.62 {cy:.4f} {cz:.4f}", "1 0 0", up, 0.045, a0=-0.06, cla=4.0))
    w(liftdrag("base_link", f"-0.66 {cy:.4f} {cz:.4f}", "1 0 0", up, 0.02, cla=4.0,
               cj=f"ruddervator_{side}_joint", cj_cl=-3.0))
w("<plugin name='ArduPilotPlugin' filename='ArduPilotPlugin'>")
w("<fdm_addr>127.0.0.1</fdm_addr><fdm_port_in>9002</fdm_port_in><connectionTimeoutMaxCount>5</connectionTimeoutMaxCount>"
  "<lock_step>1</lock_step><no_time_sync>1</no_time_sync><have_32_channels>0</have_32_channels>")
w("<modelXYZToAirplaneXForwardZDown degrees='true'>0 0 0 180 0 0</modelXYZToAirplaneXForwardZDown>")
w("<gazeboXYZToNED degrees='true'>0 0 0 180 0 90</gazeboXYZToNED>")
w("<imuName>imu_link::imu_sensor</imuName>")
w("<!-- SERVO1 aileron, SERVO2/3 V-tail, SERVO4 front tilt, SERVO5-8 motors 1-4 -->")
w(control(0, "aileron_left_joint", "POSITION", -1.048, -0.5, 1100, 1900, 10))
w(control(0, "aileron_right_joint", "POSITION", 1.048, -0.5, 1100, 1900, 10))
w(control(1, "ruddervator_left_joint", "POSITION", 1.048, -0.5, 1100, 1900, 10))
w(control(2, "ruddervator_right_joint", "POSITION", 1.048, -0.5, 1100, 1900, 10))
w(control(3, "tilt_right_joint", "POSITION", 1.5708, 0, 1000, 2000, 20, 0.5))
w(control(3, "tilt_left_joint", "POSITION", 1.5708, 0, 1000, 2000, 20, 0.5))
for i, (_, _, spin) in ROT.items():
    w(control(3 + i, f"rotor_{i}_joint", "VELOCITY", 1100 if spin == "ccw" else -1100, 0, 1000, 2000, 0.20, cmax=2.5, slow=True))
w("</plugin>\n</model>\n</sdf>")
d = os.path.join(OUT, NAME); os.makedirs(d, exist_ok=True)
open(f"{d}/model.sdf", "w").write("\n".join(L) + "\n")
open(f"{d}/model.config", "w").write(f"<?xml version='1.0'?>\n<model><name>{NAME}</name><version>1.0</version><sdf version='1.9'>model.sdf</sdf></model>\n")
print("wrote", d)
