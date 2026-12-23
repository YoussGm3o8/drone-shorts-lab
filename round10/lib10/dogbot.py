"""The dog's body for the physics engine: legs under the body like a real dog, soft rubber paws. Same twelve servos in the same order as
ArduPilot's walking robot example (hip, thigh, shin for front right, front left, back left, back right). Metres and kilograms.
flights/dogwalk.lua and shorts/dog.js use the same lengths."""
HX, HY, D, L1, L2, RF = .5, .2, .1, .4, .45, .05        # hip position, hip to leg offset, thigh, shin, paw radius
BODY, HIP, THIGH, SHIN, PAW = 60, 2, 3, 1.5, 1       # masses
def urdf(grip=1.0):
    def link(n, m, i, col='', o='0 0 0'):
        return f'<link name="{n}"><inertial><origin xyz="{o}"/><mass value="{m}"/><inertia ixx="{i[0]}" iyy="{i[1]}" izz="{i[2]}" ixy="0" ixz="0" iyz="0"/></inertial>{col}</link>'
    def joint(n, a, b, xyz, ax=None):
        return f'<joint name="{n}" type="{"revolute" if ax else "fixed"}"><parent link="{a}"/><child link="{b}"/><origin xyz="{xyz[0]} {xyz[1]} {xyz[2]}"/>' + (f'<axis xyz="{ax}"/><limit lower="-3" upper="3" effort="1000" velocity="20"/>' if ax else '') + '</joint>'
    w = [link('base_link', BODY, (2.2, 6.0, 6.8), '<collision><origin xyz="0 0 .08"/><geometry><box size="1.3 .5 .4"/></geometry></collision>')]
    for n, x, y in (('FR', HX, -HY), ('FL', HX, HY), ('BL', -HX, HY), ('BR', -HX, -HY)):
        s = 1 if y > 0 else -1
        w += [link('hip' + n, HIP, (.01, .01, .01)), link('thigh' + n, THIGH, (.05, .05, .01), '', f'0 0 {-L1/2}'), link('shin' + n, SHIN, (.025, .025, .005), '', f'0 0 {-L2/2}'),
              link('paw' + n, PAW, (.006, .006, .006), f'<contact><lateral_friction value="{grip}"/><stiffness value="20000"/><damping value="600"/></contact><collision><geometry><sphere radius="{RF}"/></geometry></collision>'),
              joint('j1' + n, 'base_link', 'hip' + n, (x, y, 0), '1 0 0'), joint('j2' + n, 'hip' + n, 'thigh' + n, (0, s * D, 0), '0 1 0'), joint('j3' + n, 'thigh' + n, 'shin' + n, (0, 0, -L1), '0 1 0'), joint('j4' + n, 'shin' + n, 'paw' + n, (0, 0, -L2))]
    return '<?xml version="1.0"?><robot name="dogbot">' + ''.join(w) + '</robot>'
