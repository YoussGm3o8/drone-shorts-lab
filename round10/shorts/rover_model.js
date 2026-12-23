// Rover, the robot puppy. Hips, knees and paws sit exactly where lib10/dogbot.py puts them, so the paws touch the ground where the physics says they do.
import { THREE, V, clamp, Q } from '../engine/kit.js';
const PI = Math.PI, HX = .5, HY = .2, D = .1, L1 = .4, L2 = .45, WHT = '#fffdf8', OR = '#ff9a3d', OD = '#f0802a', DK = '#3c445a', INKY = '#2a2230', PINK = '#ffa9b4', RED = '#f04a55', GOLD = '#ffd23e';
export function rover(tex1) {
  const dog = Q.grp(), legs = [], ears = [], open = [], shut = [], joy = [];
  { const b = new Q.Batch(); b.add(Q.sell(.67, .285, .25, .85, .9, 64, 40), (x, y, z) => z < -.1 ? '#ffe9cf' : WHT, { p: [0, 0, .07] });                    // tummy
    b.add(Q.sell(.33, .315, .225, .55, .6, 60, 40), OR, { p: [-.09, 0, .12] });                                                                             // coat
    for (const x of [-HX, HX]) for (const q of [-1, 1]) b.add(Q.ell(.16, .12, .15, 30), WHT, { p: [x, q * .19, .01] });                                          // shoulders
    b.add(Q.rod(V(.44, 0, .12), V(.7, 0, .36), .165, 28), WHT); b.add(Q.tor(.175, .042, 44, 16), RED, { p: [.585, 0, .255], r: [0, .75, 0] });                 // neck and collar
    b.add(Q.cyl(.062, .062, .025, 26), GOLD, { p: [.725, 0, .085], r: [0, PI / 2 + .1, 0] }); b.add(Q.tor(.02, .007, 14, 8), GOLD, { p: [.735, 0, .16], r: [PI / 2, 0, 0] });
    b.add(Q.rbox(.36, .3, .13, .055, 5), DK, { p: [-.12, 0, .375] }); b.add(Q.rbox(.2, .2, .03, .014), '#59647f', { p: [-.08, 0, .445] }); b.add(Q.sph(.018, 12), '#6df07a', { p: [.02, .06, .458] });     // backpack with the autopilot
    b.add(Q.cyl(.05, .034, .05, 22), '#59647f', { p: [-.23, 0, .43] }); b.add(Q.cyl(.013, .013, .24, 12), '#e9edf5', { p: [-.23, 0, .46] }); b.add(Q.sph(.045, 22), RED, { p: [-.23, 0, .71] });              // antenna: foot, rod and ball in one line
    dog.add(b.mesh({ rough: .32 })); }
  for (const q of [-1, 1]) { const m = new THREE.Mesh(new THREE.CircleGeometry(.125, 40), Q.toy('#fff', { map: tex1, rough: .5 })); m.position.set(-.09, q * .3185, .13); m.rotation.set(q > 0 ? -PI / 2 : PI / 2, 0, q > 0 ? PI : 0); dog.add(m); }
  const head = Q.grp(); head.position.set(.74, 0, .43); { const h = new Q.Batch(), ex = .275, ey = .148, ez = .035;
    h.add(Q.sell(.325, .355, .315, .95, .95, 128, 88), WHT, { p: [0, 0, .06] }); { const n = V(.845, -.52, .1).normalize().multiplyScalar(.0725); h.add(Q.sell(.325 * .8, .355 * .8, .315 * .8, .95, .95, 128, 88), OR, { p: [n.x, n.y, .06 + n.z] }); }
    h.add(Q.ell(.17, .175, .115, 36), '#fff3e2', { p: [.255, 0, -.065] }); h.add(Q.ell(.045, .062, .043, 22), INKY, { p: [.42, 0, -.005] }); h.add(Q.ell(.012, .02, .01, 10), '#fff', { p: [.45, -.012, .025] });
    for (const q of [-1, 1]) { h.add(Q.tube([V(.427, 0, -.06), V(.418, q * .03, -.09), V(.393, q * .068, -.088), V(.372, q * .092, -.062)], .0085, 24, 8), INKY); h.add(Q.ell(.022, .045, .03, 16), PINK, { p: [.232, q * .238, -.035], r: [0, 0, q * .75] }); }
    h.add(Q.ell(.022, .032, .034, 16), '#ff7f96', { p: [.4, 0, -.112], r: [0, .35, 0] }); head.add(h.mesh({ rough: .3 }));
    for (const q of [-1, 1]) { const o = Q.grp(), e = new Q.Batch(); e.add(Q.ell(.036, .049, .064, 28), INKY); e.add(Q.sph(.0185, 14), '#fff', { p: [.026, -.012, .027] }); e.add(Q.sph(.009, 10), '#fff', { p: [.032, .016, -.022] }); o.add(e.mesh({ rough: .15 })); o.position.set(ex, q * ey, ez + .03); o.rotation.set(0, 0, q * .42); head.add(o); open.push(o);
      for (const [L, s] of [[shut, -1], [joy, 1]]) { const g = new Q.Batch(); g.add(Q.tube([V(0, -.05, -s * .018), V(.012, -.026, s * .014), V(.015, 0, s * .025), V(.012, .026, s * .014), V(0, .05, -s * .018)], .0115, 28, 10), INKY); const m = g.mesh({ rough: .3 }); m.position.set(ex + .017, q * ey, ez + .03); m.rotation.set(0, 0, q * .42); m.visible = false; head.add(m); L.push(m); }
      const E = Q.grp(), eb = new Q.Batch(); eb.add(Q.sell(.118, .042, .195, .95, .95, 34, 26), OD, { p: [0, 0, -.15] }); E.add(eb.mesh({ rough: .4 })); E.position.set(-.01, q * .262, .285); E.userData.q = q; head.add(E); ears.push(E); }
    dog.add(head); }
  const tail = Q.grp(); tail.position.set(-.6, 0, .17); { const b = new Q.Batch(); b.add(Q.tube([V(.06, 0, -.04), V(-.08, 0, .04), V(-.16, 0, .15), V(-.17, 0, .27)], .048, 34, 16), WHT); b.add(Q.sph(.062, 20), OR, { p: [-.17, 0, .285] }); tail.add(b.mesh({ rough: .35 })); dog.add(tail); }
  for (const [x, s] of [[HX, -1], [HX, 1], [-HX, 1], [-HX, -1]]) { const c = Q.grp(), f = Q.grp(), g = Q.grp(), p = Q.grp(), b1 = new Q.Batch(), b2 = new Q.Batch(), b3 = new Q.Batch(), b4 = new Q.Batch(); c.position.set(x, s * HY, 0);
    b1.add(Q.ell(.118, .1, .118, 28), WHT, { p: [0, s * .06, 0] }); c.add(b1.mesh({ rough: .32 })); f.position.set(0, s * D, 0);
    b2.add(Q.slathe([[0, -.5], [.08, -.47], [.093, -.4], [.1, -.24], [.112, -.08], [.1, .05], [0, .115]], 30, 30), WHT); b2.add(Q.sph(.097, 30), WHT, { p: [0, 0, -L1] }); b2.add(Q.ell(.056, .03, .056, 26), DK, { p: [0, s * .083, -L1] }); b2.add(Q.ell(.022, .012, .022, 14), OR, { p: [0, s * .108, -L1] }); f.add(b2.mesh({ rough: .32 }));
    g.position.set(0, 0, -L1); b3.add(Q.slathe([[0, -L2 - .01], [.075, -L2 + .01], [.078, -L2 + .1], [.082, -.2], [.092, -.04], [.07, .04], [0, .075]], 28, 30), (a, b, z) => z < -L2 + .17 ? OR : WHT); g.add(b3.mesh({ rough: .32 }));
    p.position.set(0, 0, -L2); b4.add(Q.sell(.135, .118, .075, .9, .95, 34, 22), OR, { p: [.03, 0, .032] }); for (const k of [-1, 0, 1]) b4.add(Q.ell(.056, .042, .05, 18), OR, { p: [.128 - .022 * k * k, k * .068, .008] }); b4.add(Q.sell(.142, .118, .02, .8, .9, 34, 10), DK, { p: [.038, 0, -.036] }); p.add(b4.mesh({ rough: .5 }));
    c.add(f); f.add(g); g.add(p); dog.add(c); legs.push({ c, f, g, p }); }
  const E = new THREE.Euler(), q0 = new THREE.Quaternion(), w = V();
  // mood: 'open', 'shut' (asleep) or 'joy'
  const face = m => { open.forEach(o => (o.visible = m === 'open')); shut.forEach(o => (o.visible = m === 'shut')); joy.forEach(o => (o.visible = m === 'joy')); };
  // twelve joint angles straight from the physics; soles stay flat on the ground and droop a little when a paw is up
  const joints = (q, extra) => { legs.forEach((L, i) => { const e = extra && extra[i] || [0, 0, 0]; L.c.rotation.x = q(i * 3) + e[0]; L.f.rotation.y = q(i * 3 + 1) + e[1]; L.g.rotation.y = q(i * 3 + 2) + e[2]; }); dog.updateMatrixWorld(true);
    legs.forEach(L => { L.p.getWorldPosition(w); L.g.getWorldQuaternion(q0).invert(); E.setFromQuaternion(dog.quaternion, 'ZYX'); const yaw = E.z; L.p.quaternion.copy(q0.multiply(new THREE.Quaternion().setFromEuler(E.set(0, clamp((w.z - .14) * 2.6, 0, .55), yaw, 'ZYX')))); }); };
  return { dog, legs, head, ears, tail, face, joints };
}
