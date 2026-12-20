"""Round 7 model builders on top of sim.py: payloads, birds, tether, roofs, power lines, hill terrain."""
import math, numpy as np
import sim
from sim import mat, MODELS

def inertia(m, ix, iy=None, iz=None):
    iy = ix if iy is None else iy; iz = ix if iz is None else iz
    return f'<inertial><mass>{m}</mass><inertia><ixx>{ix}</ixx><iyy>{iy}</iyy><izz>{iz}</izz><ixy>0</ixy><ixz>0</ixz><iyz>0</iyz></inertia></inertial>'

def _append(name, xml):
    p = MODELS/name/'model.sdf'; s = p.read_text(); i = s.rfind('</model>'); p.write_text(s[:i] + xml + s[i:])

def add_fixed_payload(name, mass, size=0.16, col=(0.95, 0.55, 0.1)):
    """box bolted under the frame (fixed joint): an overloaded drone."""
    xml = f'''<link name="payload"><pose>0 0 -0.15 0 0 0</pose>{inertia(mass, mass*size*size/6)}
  <visual name="v"><geometry><box><size>{size} {size} {size*0.8}</size></box></geometry>{mat(col)}</visual></link>
<joint name="j_payload" type="fixed"><parent>iris_with_standoffs::base_link</parent><child>payload</child></joint>'''
    _append(name, xml)

def grip(name, lname='grip'):
    """top-level link fixed to the nested iris base_link (DetachableJoint can't name nested links)."""
    _append(name, f'''<link name="{lname}"><pose>0 0 -0.05 0 0 0</pose>{inertia(0.001, 1e-6)}</link>
<joint name="j_{lname}" type="fixed"><parent>iris_with_standoffs::base_link</parent><child>{lname}</child></joint>''')

def add_drop_payload(name, mass, size=0.18, L=0.0, topic='/drop'):
    """box held under the frame by a DetachableJoint; `gz topic -t /drop -m gz.msgs.Empty -p ''` releases it."""
    grip(name)
    _append(name, f'''<plugin filename="gz-sim-detachable-joint-system" name="gz::sim::systems::DetachableJoint">
  <parent_link>grip</parent_link><child_model>{name}_box</child_model><child_link>l</child_link>
  <detach_topic>{topic}</detach_topic></plugin>''')

def drop_box(name, pose, mass, size=0.18, col=(0.95, 0.55, 0.1)):
    s = size
    return (f'<model name="{name}"><pose>{" ".join(map(str, pose))}</pose><link name="l">{inertia(mass, mass*s*s/6)}'
            f'<collision name="c"><geometry><box><size>{s} {s} {s*0.8}</size></box></geometry><surface><friction><ode><mu>0.8</mu></ode></friction></surface></collision>'
            f'<visual name="v"><geometry><box><size>{s} {s} {s*0.8}</size></box></geometry>{mat(col)}</visual></link></model>')

def ball(name, pose, mass, r, col=(0.4, 0.4, 0.42), gravity=True):
    I = 0.4 * mass * r * r
    return (f'<model name="{name}"><pose>{" ".join(map(str, pose))}</pose><link name="l"><gravity>{str(gravity).lower()}</gravity>{inertia(mass, I)}'
            f'<collision name="c"><geometry><sphere><radius>{r}</radius></sphere></geometry><surface><contact><ode><kp>1e6</kp><kd>50</kd></ode></contact></surface></collision>'
            f'<visual name="v"><geometry><sphere><radius>{r}</radius></sphere></geometry>{mat(col)}</visual></link></model>')

def add_tether(name, other, L=4.0, rmass=0.05):
    """rigid line from this drone's belly (ball joint) to a hook that a DetachableJoint fixes to drone `other`.
    The hook is ball-jointed to the line, so neither drone's attitude is held by the line. Line lies along +x at spawn."""
    grip(other)
    xml = f'''
<link name="line"><pose>{L/2} 0 -0.05 0 1.5708 0</pose>{inertia(rmass, rmass*L*L/12, rmass*L*L/12, 1e-5)}
  <visual name="v"><geometry><cylinder><radius>0.008</radius><length>{L}</length></cylinder></geometry>{mat((0.95,0.85,0.2))}</visual></link>
<link name="hook"><pose>{L} 0 -0.05 0 0 0</pose>{inertia(0.01, 1e-5)}</link>
<joint name="j_a" type="ball"><parent>iris_with_standoffs::base_link</parent><child>line</child><pose>0 0 {-L/2} 0 0 0</pose></joint>
<joint name="j_b" type="ball"><parent>line</parent><child>hook</child></joint>
<plugin filename="gz-sim-detachable-joint-system" name="gz::sim::systems::DetachableJoint">
  <parent_link>hook</parent_link><child_model>{other}</child_model><child_link>grip</child_link><detach_topic>/untie</detach_topic></plugin>'''
    _append(name, xml)

def house_roof(name, x, y, pitch_deg, w=10.0, d=8.0, h=4.0, roof=(0.45, 0.2, 0.15), col=(0.85, 0.82, 0.76), mu=0.6):
    """house with a single-slope roof (pitch rises toward +y). Collision on walls and roof."""
    a = math.radians(pitch_deg); rl = d / math.cos(a); rz = h + d / 2 * math.tan(a)
    roofg = f'<geometry><box><size>{w + 0.6} {rl + 0.5} 0.2</size></box></geometry>'
    return (f'<model name="{name}"><static>true</static><pose>{x} {y} 0 0 0 0</pose><link name="l">'
            f'<collision name="w"><pose>0 0 {h/2} 0 0 0</pose><geometry><box><size>{w} {d} {h}</size></box></geometry></collision>'
            f'<visual name="wv"><pose>0 0 {h/2} 0 0 0</pose><geometry><box><size>{w} {d} {h}</size></box></geometry>{mat(col, "facade.png")}</visual>'
            f'<collision name="r"><pose>0 0 {rz} {a} 0 0</pose>{roofg}<surface><friction><ode><mu>{mu}</mu><mu2>{mu}</mu2></ode></friction></surface></collision>'
            f'<visual name="rv"><pose>0 0 {rz} {a} 0 0</pose>{roofg}{mat(roof, rough=0.75)}</visual>'
            f'</link></model>')

def roof_point(x, y, pitch_deg, d=8.0, h=4.0, along=0.0):
    """world xyz on the roof top surface at house-local y=along (centre line)."""
    a = math.radians(pitch_deg); rz = h + d / 2 * math.tan(a)
    return (x, y + along, rz + along * math.tan(a) + 0.1 / math.cos(a))

def power_line(name, x, y0, y1, z=8.0, r=0.012, n=3, sep=0.6):
    """two poles at (x,y0),(x,y1) and n wires along y at height z (static, with collision)."""
    L = abs(y1 - y0); yc = (y0 + y1) / 2; out = ''
    for i in range(n):
        zz = z - i * 0  ; xx = x + (i - (n - 1) / 2) * sep
        g = f'<geometry><cylinder><radius>{r}</radius><length>{L}</length></cylinder></geometry>'
        out += (f'<collision name="w{i}"><pose>{xx - x} {yc - y0} {zz} 1.5708 0 0</pose>{g}</collision>'
                f'<visual name="wv{i}"><pose>{xx - x} {yc - y0} {zz} 1.5708 0 0</pose>{g}{mat((0.12,0.12,0.13), rough=0.4, metal=0.6)}</visual>')
    for j, yy in enumerate((0.0, L)):
        out += (f'<visual name="p{j}"><pose>0 {yy} {(z+1)/2} 0 0 0</pose><geometry><cylinder><radius>0.14</radius><length>{z+1}</length></cylinder></geometry>{mat((0.42,0.33,0.24),"bark.png")}</visual>'
                f'<visual name="x{j}"><pose>0 {yy} {z+0.15} 0 1.5708 0</pose><geometry><box><size>0.15 0.15 {sep*(n-1)+0.6}</size></box></geometry>{mat((0.42,0.33,0.24),"bark.png")}</visual>')
        for i in range(n):
            out += f'<visual name="ins{j}{i}"><pose>{(i-(n-1)/2)*sep} {yy} {z+0.08} 0 0 0</pose><geometry><cylinder><radius>0.04</radius><length>0.14</length></cylinder></geometry>{mat((0.7,0.85,0.75), rough=0.2)}</visual>'
    return f'<model name="{name}"><static>true</static><pose>{x} {y0} 0 0 0 0</pose><link name="l">{out}</link></model>'

def hill_height(x, y, x0=60.0, H=28.0, sx=30.0, sy=80.0):
    """smooth ridge across the flight path (flight goes +x). Gaussian in x, wide in y."""
    return H * np.exp(-((x - x0) / sx) ** 2) * np.exp(-(y / sy) ** 2) + 1.2 * np.sin(x / 9.0) * np.cos(y / 11.0) * (1 - np.exp(-((x - x0) / sx) ** 2))

def hill_mesh(path, xr=(-60, 180), yr=(-90, 90), step=2.0, **kw):
    xs = np.arange(xr[0], xr[1] + step, step); ys = np.arange(yr[0], yr[1] + step, step)
    X, Y = np.meshgrid(xs, ys, indexing='ij'); Z = np.maximum(0, hill_height(X, Y, **kw))
    nx, ny = X.shape
    with open(path, 'w') as f:
        for i in range(nx):
            for j in range(ny): f.write(f'v {X[i,j]:.2f} {Y[i,j]:.2f} {Z[i,j]:.3f}\n')
        for i in range(nx):
            for j in range(ny): f.write(f'vt {X[i,j]/12:.3f} {Y[i,j]/12:.3f}\n')
        gx, gy = np.gradient(Z, step, step)   # vertex normals (DART needs them, and they light the slope smoothly)
        N = np.dstack([-gx, -gy, np.ones_like(Z)]); N /= np.linalg.norm(N, axis=2, keepdims=True)
        for i in range(nx):
            for j in range(ny): f.write(f'vn {N[i,j,0]:.4f} {N[i,j,1]:.4f} {N[i,j,2]:.4f}\n')
        for i in range(nx - 1):
            for j in range(ny - 1):
                a = i * ny + j + 1; b = (i + 1) * ny + j + 1; c = (i + 1) * ny + j + 2; d = i * ny + j + 2
                f.write(f'f {a}/{a}/{a} {b}/{b}/{b} {c}/{c}/{c}\nf {a}/{a}/{a} {c}/{c}/{c} {d}/{d}/{d}\n')
    return path

def hill_model(path, tex='grass.png'):
    return (f'<model name="hill"><static>true</static><link name="l">'
            f'<collision name="c"><geometry><mesh><uri>{path}</uri></mesh></geometry></collision>'
            f'<visual name="v"><geometry><mesh><uri>{path}</uri></mesh></geometry>'
            f'<material><diffuse>1 1 1 1</diffuse><ambient>1 1 1 1</ambient><specular>0.03 0.03 0.03 1</specular><pbr><metal><albedo_map>{sim.TEX}/{tex}</albedo_map><roughness>0.95</roughness><metalness>0</metalness></metal></pbr></material>'
            f'</visual></link></model>')
