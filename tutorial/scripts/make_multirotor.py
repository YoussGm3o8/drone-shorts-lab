#!/usr/bin/env python3
"""Generate a Gazebo Harmonic multirotor model for ArduPilot SITL.

Rotor layout and spin follow ArduPilot's AP_MotorsMatrix tables, so motor N in
the model is motor N in ArduPilot. Props reuse the iris prop meshes from
ardupilot_gazebo, so that repo's models folder must be on GZ_SIM_RESOURCE_PATH.

  python3 make_multirotor.py --frame hexa-x --name hexa_orange --out ../models
"""
import argparse, math, os

# (angle deg clockwise from nose, spin) per motor number, from AP_MotorsMatrix.cpp
FRAMES = {
    "quad-x": dict(cls=1, typ=1, motors=[(45, "ccw"), (-135, "ccw"), (-45, "cw"), (135, "cw")]),
    "hexa-x": dict(cls=2, typ=1, motors=[(90, "cw"), (-90, "ccw"), (-30, "cw"), (150, "ccw"), (30, "ccw"), (-150, "cw")]),
    "octa-x": dict(cls=3, typ=1, motors=[(22.5, "cw"), (-157.5, "cw"), (67.5, "ccw"), (157.5, "ccw"),
                                         (-22.5, "ccw"), (-112.5, "ccw"), (-67.5, "cw"), (112.5, "cw")]),
}

def material(rgb, metal=0.3, rough=0.5):
    r, g, b = rgb
    return (f"<material><ambient>{r} {g} {b} 1</ambient><diffuse>{r} {g} {b} 1</diffuse>"
            f"<specular>0.3 0.3 0.3 1</specular><pbr><metal><metalness>{metal}</metalness>"
            f"<roughness>{rough}</roughness></metal></pbr></material>")

def build(name, frame, radius, mass, body_rgb, accent_rgb):
    f = FRAMES[frame]
    n = len(f["motors"])
    body, accent = material(body_rgb), material(accent_rgb, 0.1, 0.4)
    out = []
    w = out.append
    w("<?xml version='1.0'?>")
    w("<sdf version='1.9'>")
    w(f"  <model name='{name}'>")
    # ---- body: centre plate, arms, motor pods, legs
    ixx = iyy = 0.5 * mass * (radius * 0.6) ** 2
    izz = 2 * ixx
    w("    <link name='base_link'>")
    w(f"      <inertial><mass>{mass}</mass><inertia><ixx>{ixx:.5f}</ixx><iyy>{iyy:.5f}</iyy>"
      f"<izz>{izz:.5f}</izz><ixy>0</ixy><ixz>0</ixz><iyz>0</iyz></inertia></inertial>")
    w("      <collision name='plate_col'><geometry><cylinder><radius>0.11</radius><length>0.06</length></cylinder></geometry></collision>")
    w(f"      <visual name='plate'><geometry><cylinder><radius>0.11</radius><length>0.03</length></cylinder></geometry>{body}</visual>")
    w(f"      <visual name='canopy'><pose>0.02 0 0.025 0 0 0</pose><geometry><sphere><radius>0.07</radius></sphere></geometry>{accent}</visual>")
    for i, (ang, _) in enumerate(f["motors"], 1):
        a = math.radians(ang)
        x, y = radius * math.cos(a), -radius * math.sin(a)  # model frame: x forward, y left
        mx, my, yaw = x / 2, y / 2, math.atan2(y, x)
        w(f"      <visual name='arm_{i}'><pose>{mx:.4f} {my:.4f} 0 0 0 {yaw:.4f}</pose>"
          f"<geometry><box><size>{radius:.3f} 0.028 0.018</size></box></geometry>{accent}</visual>")
        w(f"      <visual name='pod_{i}'><pose>{x:.4f} {y:.4f} 0.005 0 0 0</pose>"
          f"<geometry><cylinder><radius>0.022</radius><length>0.035</length></cylinder></geometry>{body}</visual>")
    for i, (lx, ly) in enumerate([(0.08, 0.08), (0.08, -0.08), (-0.08, 0.08), (-0.08, -0.08)]):
        w(f"      <collision name='leg_col_{i}'><pose>{lx} {ly} -0.09 0 0 0</pose><geometry><cylinder>"
          f"<radius>0.006</radius><length>0.16</length></cylinder></geometry>"
          f"<surface><friction><ode><mu>1.0</mu><mu2>1.0</mu2></ode></friction></surface></collision>")
        w(f"      <visual name='leg_{i}'><pose>{lx} {ly} -0.09 0 0 0</pose><geometry><cylinder>"
          f"<radius>0.006</radius><length>0.16</length></cylinder></geometry>{body}</visual>")
    w("    </link>")
    # ---- IMU (same as iris)
    w("    <link name='imu_link'><inertial><mass>0.15</mass><inertia><ixx>0.00001</ixx><iyy>0.00002</iyy>"
      "<izz>0.00002</izz><ixy>0</ixy><ixz>0</ixz><iyz>0</iyz></inertia></inertial>")
    w("      <sensor name='imu_sensor' type='imu'><gz_frame_id>imu_link</gz_frame_id>"
      "<pose degrees='true'>0 0 0 180 0 0</pose><always_on>1</always_on><update_rate>1000</update_rate></sensor></link>")
    w("    <joint name='imu_joint' type='fixed'><parent>base_link</parent><child>imu_link</child></joint>")
    # ---- rotors
    for i, (ang, spin) in enumerate(f["motors"], 1):
        a = math.radians(ang)
        x, y = radius * math.cos(a), -radius * math.sin(a)
        r = f"rotor_{i}"
        w(f"    <link name='{r}'><pose>{x:.4f} {y:.4f} 0.03 0 0 0</pose>")
        w("      <inertial><mass>0.025</mass><inertia><ixx>9.75e-06</ixx><iyy>0.000166704</iyy>"
          "<izz>0.000167604</izz><ixy>0</ixy><ixz>0</ixz><iyz>0</iyz></inertia></inertial>")
        w("      <collision name='col'><geometry><cylinder><length>0.005</length><radius>0.1</radius></cylinder></geometry></collision>")
        w(f"      <visual name='prop'><geometry><mesh><uri>model://iris_with_standoffs/meshes/iris_prop_{spin}.dae</uri>"
          f"</mesh></geometry>{accent}</visual>")
        w("    </link>")
        w(f"    <joint name='{r}_joint' type='revolute'><parent>base_link</parent><child>{r}</child>"
          "<axis><xyz>0 0 1</xyz><limit><lower>-1e16</lower><upper>1e16</upper></limit>"
          "<dynamics><damping>0.004</damping></dynamics></axis></joint>")
    # ---- systems
    w("    <plugin filename='gz-sim-joint-state-publisher-system' name='gz::sim::systems::JointStatePublisher'/>")
    for i, (_, spin) in enumerate(f["motors"], 1):
        s = 1 if spin == "ccw" else -1
        for cp in (1, -1):
            w("    <plugin filename='gz-sim-lift-drag-system' name='gz::sim::systems::LiftDrag'>"
              "<a0>0.3</a0><alpha_stall>1.4</alpha_stall><cla>4.25</cla><cda>0.10</cda><cma>0.0</cma>"
              "<cla_stall>-0.025</cla_stall><cda_stall>0.0</cda_stall><cma_stall>0.0</cma_stall>"
              f"<area>0.002</area><air_density>1.2041</air_density><cp>{0.084*cp} 0 0</cp>"
              f"<forward>0 {s*cp} 0</forward><upward>0 0 1</upward><link_name>rotor_{i}</link_name></plugin>")
        w(f"    <plugin filename='gz-sim-apply-joint-force-system' name='gz::sim::systems::ApplyJointForce'>"
          f"<joint_name>rotor_{i}_joint</joint_name></plugin>")
    w("    <plugin name='ArduPilotPlugin' filename='ArduPilotPlugin'>")
    w("      <fdm_addr>127.0.0.1</fdm_addr><fdm_port_in>9002</fdm_port_in>"
      "<connectionTimeoutMaxCount>5</connectionTimeoutMaxCount><lock_step>1</lock_step>"
      "<no_time_sync>1</no_time_sync><have_32_channels>0</have_32_channels>")
    w("      <modelXYZToAirplaneXForwardZDown degrees='true'>0 0 0 180 0 0</modelXYZToAirplaneXForwardZDown>")
    w("      <gazeboXYZToNED degrees='true'>0 0 0 180 0 90</gazeboXYZToNED>")
    w("      <imuName>imu_link::imu_sensor</imuName>")
    for i, (_, spin) in enumerate(f["motors"], 1):
        m = 838 if spin == "ccw" else -838
        w(f"      <!-- ArduPilot motor {i} ({spin.upper()}) -->")
        w(f"      <control channel='{i-1}'><jointName>rotor_{i}_joint</jointName><useForce>1</useForce>"
          f"<multiplier>{m}</multiplier><offset>0</offset><servo_min>1100</servo_min><servo_max>1900</servo_max>"
          "<type>VELOCITY</type><p_gain>0.20</p_gain><i_gain>0</i_gain><d_gain>0</d_gain><i_max>0</i_max>"
          "<i_min>0</i_min><cmd_max>2.5</cmd_max><cmd_min>-2.5</cmd_min>"
          "<controlVelocitySlowdownSim>1</controlVelocitySlowdownSim></control>")
    w("    </plugin>")
    w("  </model>")
    w("</sdf>")
    return "\n".join(out) + "\n", f

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--frame", default="hexa-x", choices=FRAMES)
    p.add_argument("--name", default="hexa_orange")
    p.add_argument("--radius", type=float, default=0.30, help="motor distance from centre, m")
    p.add_argument("--mass", type=float, default=2.0, help="kg, without props")
    p.add_argument("--out", default="models")
    a = p.parse_args()
    sdf, f = build(a.name, a.frame, a.radius, a.mass, (0.04, 0.04, 0.045), (1.0, 0.42, 0.0))
    d = os.path.join(a.out, a.name)
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "model.sdf"), "w").write(sdf)
    open(os.path.join(d, "model.config"), "w").write(
        f"<?xml version='1.0'?>\n<model><name>{a.name}</name><version>1.0</version>"
        f"<sdf version='1.9'>model.sdf</sdf><description>{a.frame} made by make_multirotor.py</description></model>\n")
    print(f"wrote {d}/  (set FRAME_CLASS {f['cls']}, FRAME_TYPE {f['typ']} in ArduPilot)")

if __name__ == "__main__":
    main()
