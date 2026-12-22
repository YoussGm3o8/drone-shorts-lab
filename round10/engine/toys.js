// the cast: mascot drone, helicopter, peg people, plus sky, clouds, trees, particles and confetti
import * as THREE from 'three';
import { V, clamp, lerp, rng, wob, ss, ease } from './util.js';
import { sph, ell, cyl, cap, rbox, box, tor, lathe, slathe, tube, rod, extr, plane, disc, poly, star, sell, toy, glow, mesh, grp, Batch, canvasTex, T } from './geo.js';
const PI = Math.PI;

// ---------- faces ----------
export function drawFace(g, w, h, mood, look = [0, 0], col = '#9df3ff') {
  g.fillStyle = '#10141f'; g.fillRect(0, 0, w, h); g.save(); g.translate(w / 2 + look[0] * w * .1, h / 2 - look[1] * h * .14); g.strokeStyle = g.fillStyle = col; g.lineCap = g.lineJoin = 'round'; g.shadowColor = col; g.shadowBlur = w * .03; g.lineWidth = w * .045;
  const dx = w * .19, ln = (...p) => { g.beginPath(); p.forEach((q, i) => i ? g.lineTo(...q) : g.moveTo(...q)); g.stroke(); }, rr = (x, y, a, b, r) => { g.beginPath(); g.roundRect(x - a / 2, y - b / 2, a, b, r); g.fill(); };
  const eye = f => { for (const s of [-1, 1]) { g.save(); g.translate(s * dx, 0); f(s); g.restore(); } }, k = w * .001, mouth = f => { g.save(); g.translate(0, h * .25); f(); g.restore(); };
  const smile = (a = 60, up = 1) => mouth(() => { g.beginPath(); g.arc(0, -up * 22 * k, a * k, up > 0 ? .25 * PI : 1.25 * PI, up > 0 ? .75 * PI : 1.75 * PI); g.stroke(); });
  if (mood === 'open') { eye(() => rr(0, -h * .04, 92 * k, 150 * k, 46 * k)); smile(); }
  else if (mood === 'blink') { eye(() => ln([-48 * k, 0], [48 * k, 0])); smile(); }
  else if (mood === 'happy') { eye(() => { g.beginPath(); g.arc(0, 26 * k, 56 * k, 1.1 * PI, 1.9 * PI); g.stroke(); }); mouth(() => { g.beginPath(); g.arc(0, -26 * k, 62 * k, .05 * PI, .95 * PI); g.closePath(); g.fill(); }); }
  else if (mood === 'grr') { eye(s => { g.beginPath(); g.moveTo(-s * 58 * k, 10 * k); g.lineTo(s * 52 * k, -62 * k); g.lineTo(s * 46 * k, 46 * k); g.quadraticCurveTo(0, 74 * k, -s * 50 * k, 44 * k); g.closePath(); g.fill(); }); mouth(() => ln([-46 * k, 0], [46 * k, 0])); }
  else if (mood === 'squint') { eye(s => ln([-s * -44 * k, -46 * k], [-s * 40 * k, 0], [-s * -44 * k, 46 * k])); mouth(() => ln([-52 * k, 6 * k], [-18 * k, -14 * k], [18 * k, 6 * k], [52 * k, -14 * k])); }
  else if (mood === 'wow') { eye(() => { g.beginPath(); g.arc(0, -h * .04, 66 * k, 0, 7); g.fill(); g.fillStyle = '#10141f'; g.shadowBlur = 0; g.beginPath(); g.arc(0, -h * .04, 26 * k, 0, 7); g.fill(); g.fillStyle = col; }); mouth(() => { g.beginPath(); g.ellipse(0, 0, 26 * k, 36 * k, 0, 0, 7); g.stroke(); }); }
  else if (mood === 'dizzy') { eye(() => { g.lineWidth = w * .032; g.beginPath(); for (let a = 0; a < 5 * PI; a += .2) { const r = a * 4.6 * k; g.lineTo(Math.cos(a) * r, Math.sin(a) * r); } g.stroke(); }); g.lineWidth = w * .04; mouth(() => ln([-60 * k, 0], [-30 * k, -18 * k], [0, 0], [30 * k, -18 * k], [60 * k, 0])); }
  else if (mood === 'sad') { eye(s => rr(0, 0, 80 * k, 104 * k, 40 * k)); g.fillStyle = '#10141f'; g.shadowBlur = 0; eye(s => { g.rotate(s * .32); g.fillRect(-90 * k, -120 * k, 180 * k, 80 * k); }); g.fillStyle = col; smile(56, -1); }
  else if (mood === 'love') { g.fillStyle = g.shadowColor = '#ff7aa8'; eye(() => { g.beginPath(); g.moveTo(0, 58 * k); g.bezierCurveTo(-110 * k, -20 * k, -50 * k, -92 * k, 0, -34 * k); g.bezierCurveTo(50 * k, -92 * k, 110 * k, -20 * k, 0, 58 * k); g.fill(); }); g.strokeStyle = '#ff7aa8'; smile(); }
  g.restore();
}
const blinkMood = (mood, t, s = 0) => (mood === 'open' && ((t + s * 1.37) % 3.1) < .12) ? 'blink' : mood;

// ---------- the mascot: a 60 cm toy quad with prop guards and a screen for a face ----------
export class Drone {
  constructor({ body = '#ffffff', accent = '#ff8a1e', dark = '#3a4252', guard = null, prop = '#40b8f0', eye = '#9df3ff', scale = 1, antenna = true } = {}) {
    this.root = new THREE.Group(); this.root.name = 'drone'; const tilt = this.tiltG = new THREE.Group(); this.root.add(tilt); this.H = .115; tilt.position.z = this.H; const b = new Batch(); const z0 = -this.H; this.eye = eye;
    // body: pebble with a coloured belly
    b.add(sell(.15, .125, .078, .75, .8), (x, y, z) => z < -.012 ? accent : body, { p: [0, 0, .012] }); { const L = []; for (let k = 0; k <= 56; k++) { const a = 1.0 + k / 56 * (2 * PI - 2), f = (w, e) => Math.sign(w) * Math.pow(Math.abs(w), e); L.push(V(.1505 * f(Math.cos(a), .8), .1255 * f(Math.sin(a), .8), -.004)); } b.add(tube(L, .0065, 128, 8), dark); }
    b.add(sell(.06, .05, .02, .7, .8, 28, 14), accent, { p: [-.03, 0, .087] }); b.add(ell(.012, .012, .008), '#ffffff', { p: [-.03, 0, .107] });
    const Rg = .118, D = .19; this.D = D; this.Rg = Rg; this.rotors = [];
    for (const [sx, sy, dir] of [[1, 1, 1], [-1, 1, -1], [-1, -1, 1], [1, -1, -1]]) {
      const x = sx * D, y = sy * D, a = Math.atan2(sy, sx);
      b.add(tube([V(.07 * sx, .07 * sy, .02), V(.12 * sx, .12 * sy, .034), V(x, y, .058)], .016, 16, 12), body); b.add(cyl(.027, .024, .046, 20), dark, { p: [x, y, .034] }); b.add(ell(.027, .027, .014), accent, { p: [x, y, .034] });
      b.add(tor(Rg, .0105, 44, 10), guard || accent, { p: [x, y, .08] }); b.add(tor(Rg, .006, 44, 8), guard || accent, { p: [x, y, .106] });
      for (let k = 0; k < 3; k++) { const q = a + PI + (k - 1) * 2.09; b.add(rod(V(x + Math.cos(q) * .02, y + Math.sin(q) * .02, .046), V(x + Math.cos(q) * Rg, y + Math.sin(q) * Rg, .077), .0045, 8), dark); }
      for (let k = 0; k < 8; k++) { const q = k * PI / 4; b.add(cyl(.0045, .0045, .026, 6), guard || accent, { p: [x + Math.cos(q) * Rg, y + Math.sin(q) * Rg, .08] }); }
      // leg and rubber foot
      b.add(rod(V(sx * .075, sy * .066, -.03), V(sx * .098, sy * .088, z0 + .018), .0085, 10), dark); b.add(ell(.022, .022, .018), '#59627a', { p: [sx * .1, sy * .09, z0 + .018] });
      // prop: two blades + blur disc
      const pg = new THREE.Group(); pg.position.set(x, y, .092); const bl = new Batch(); for (const s of [0, PI]) bl.add(sell(.052, .0125, .0028, 1, 1, 18, 8), prop, { p: [Math.cos(s) * .054, Math.sin(s) * .054, 0], r: [s ? -.18 : .18, 0, s] }); bl.add(ell(.014, .014, .012), '#ffffff', { p: [0, 0, .003] });
      const bm = bl.mesh(); bm.castShadow = false; const dm = mesh(disc(.107, 36), toy(prop, { op: .26, side: THREE.DoubleSide, rim: 0 }), { cast: true }); pg.add(bm, dm); tilt.add(pg); this.rotors.push({ pg, bm, dm, dir });
    }
    // antenna
    if (antenna) b.add(rod(V(-.1, .03, .06), V(-.125, .036, .14), .0045, 8), dark); if (antenna) b.add(sph(.0125, 14), accent, { p: [-.127, .0365, .148] });
    tilt.add(b.mesh({ rough: .34 }));
    // face
    this.fc = document.createElement('canvas'); this.fc.width = 320; this.fc.height = 170; this.fx = this.fc.getContext('2d'); this.ft = new THREE.CanvasTexture(this.fc); this.ft.colorSpace = THREE.SRGBColorSpace; this.fk = '';
    const vg = sell(.1545, .1295, .081, .75, .8, 30, 16, [-.98, .98], [-.56, .62]); const uv = vg.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setX(i, uv.getX(i));
    this.visor = mesh(vg, toy('#0c0f18', { rough: .12, emi: '#ffffff', emap: this.ft, rim: .8 }), { p: [0, 0, .012] }); tilt.add(this.visor);
    const rimv = []; for (let k = 0; k < 60; k++) { const u = k / 60, q = u * 4; let az, el; if (q < 1) { az = lerp(-.98, .98, q); el = -.56; } else if (q < 2) { az = .98; el = lerp(-.56, .62, q - 1); } else if (q < 3) { az = lerp(.98, -.98, q - 2); el = .62; } else { az = -.98; el = lerp(.62, -.56, q - 3); }
      const s = (w, e) => Math.sign(w) * Math.pow(Math.abs(w), e); rimv.push(V(.155 * s(Math.cos(el), .75) * s(Math.cos(az), .8), .13 * s(Math.cos(el), .75) * s(Math.sin(az), .8), .012 + .0815 * s(Math.sin(el), .75))); }
    tilt.add(mesh(tube(rimv, .006, 120, 8, true), toy(accent)));
    this.led = [mesh(sph(.009, 10), glow('#ff4a4a', 1.4), { p: [-.145, .04, .02], cast: false }), mesh(sph(.009, 10), glow('#ff4a4a', 1.4), { p: [-.145, -.04, .02], cast: false })]; tilt.add(...this.led);
    this.hat = new THREE.Group(); tilt.add(this.hat); this.root.scale.setScalar(scale); this.scale = scale; this.seed = 0; this.face('open');
  }
  face(mood, look = [0, 0], t = 0) { mood = blinkMood(mood, t, this.seed); const k = mood + look.map(x => x.toFixed(2)); if (k === this.fk) return; this.fk = k; drawFace(this.fx, 320, 170, mood, look, this.eye); this.ft.needsUpdate = true; }
  // u from the track; spin 0..1 how fast the props look
  pose(p, q, t, spin = 1) { this.root.position.copy(p); this.tiltG.quaternion.copy(q); this.rotors.forEach((r, i) => { r.pg.rotation.z = r.dir * (t * (spin > .05 ? 31 : 0) + i * .7); r.dm.visible = spin > .25; r.dm.material.opacity = .3 * clamp(spin); r.bm.visible = true; }); }
  fly(tr, t, spin = 1) { this.pose(tr.pos(t), tr.quat(t), t, spin); }
  // highest and lowest point above the feet plane for an attitude (guards included), metres
  static span(q) { let lo = 9, hi = -9; const D = .19, R = .118; for (const sx of [1, -1]) for (const sy of [1, -1]) { for (let k = 0; k < 12; k++) { const p = V(sx * D + Math.cos(k * PI / 6) * R, sy * D + Math.sin(k * PI / 6) * R, .112).applyQuaternion(q); hi = Math.max(hi, p.z); lo = Math.min(lo, p.z); } const f = V(sx * .1, sy * .09, -.115).applyQuaternion(q); lo = Math.min(lo, f.z); } return [.115 + lo, .115 + hi]; }
}

// clip-on sunglasses for the mascot (body frame), sit on the visor without adding height
export const shades = (frame = '#ff4f7b') => { const b = new Batch(); for (const s of [-1, 1]) { b.add(rbox(.016, .088, .062, .02, 5), frame, { p: [.158, s * .051, .026], r: [0, 0, s * .2] }); b.add(rbox(.012, .07, .045, .018, 5), '#141824', { p: [.1625, s * .052, .026], r: [0, 0, s * .2] }); b.add(ell(.003, .013, .006), '#dff4ff', { p: [.1685, s * .052 + .014, .037], r: [.35, 0, s * .2] }); b.add(rod(V(.148, s * .092, .034), V(.06, s * .127, .034), .0055), frame); } b.add(rod(V(.166, -.014, .034), V(.166, .014, .034), .0065), frame); return b.mesh({ rough: .2 }); };

// ---------- peg people (instanced) ----------
const SKIN = ['#ffd9b8', '#f2bd92', '#d99a6c', '#a86f47', '#7a4c30', '#ffe3cb'], HAIR = ['#3b2a20', '#1f1a1c', '#8a5a2b', '#e0b050', '#c2512e', '#6b6f7a'], SHIRT = ['#ff5a5a', '#ffb020', '#3fb6f0', '#58c45a', '#a678e8', '#ff7fb0', '#ffffff', '#2f6fd0'];
export class Pegs {
  // people: [{p:[x,y,z], yaw, shirt, hat, scale}], all facing +x at yaw 0. ~1.35 m tall
  constructor(people, { shirts = SHIRT, seed = 5 } = {}) {
    const R = rng(seed); this.P = people.map((q, i) => ({ yaw: 0, scale: 1, z: 0, ph: R() * 6.28, sp: .85 + R() * .4, shirt: shirts[Math.floor(R() * shirts.length)], skin: SKIN[Math.floor(R() * SKIN.length)], hair: HAIR[Math.floor(R() * HAIR.length)], hs: Math.floor(R() * 3), e: 0, ...q }));
    const n = this.P.length, body = slathe([[0, 0], [.19, .005], [.215, .06], [.2, .3], [.155, .6], [.115, .76], [.05, .83], [0, .835]], 16, 13), head = ell(.205, .205, .195, 18).translate(0, 0, .995);
    const hair = [T(sell(.216, .216, .2, 1, 1, 18, 6, [-PI, PI], [.12, PI / 2]), { p: [-.012, 0, 1.0], r: [0, -.32, 0] }), T(sell(.222, .222, .205, 1, 1, 18, 9, [.75, 2 * PI - .75], [-.75, PI / 2]), { p: [-.004, 0, 1.005] }), T(sell(.216, .216, .2, 1, 1, 18, 6, [-PI, PI], [.35, PI / 2]), { p: [0, 0, 1.0], r: [0, -.1, 0] })];
    const eye = ell(.014, .021, .034, 8), hand = sph(.062, 9), nose = ell(.022, .024, .02, 7).translate(.205, 0, .985), arm = new THREE.CapsuleGeometry(.042, 1, 3, 7).rotateX(PI / 2).translate(0, 0, .5), mouth = tor(.055, .0105, 12, 6, PI).rotateZ(PI).rotateY(PI / 2).rotateX(PI / 2 + PI / 2);
    const mk = (g, m, k = 1, cast = true) => { const o = new THREE.InstancedMesh(g, m, n * k); o.castShadow = cast; o.receiveShadow = true; o.frustumCulled = false; return o; };
    this.m = { body: mk(body, toy('#fff', { rough: .5 })), head: mk(head, toy('#fff', { rough: .5 })), nose: mk(nose, toy('#fff', { rough: .5 }), 1, false), eye: mk(eye, toy('#2a2320', { rough: .2, rim: 0 }), 2, false), arm: mk(arm, toy('#fff', { rough: .5 }), 2), hand: mk(hand, toy('#fff', { rough: .5 }), 2), mouth: mk(T(tor(.05, .0095, 9, 5, PI), { r: [PI / 2, 0, 0] }).applyMatrix4(new THREE.Matrix4().makeRotationZ(PI / 2)).scale(1, 1, -1).applyMatrix4(new THREE.Matrix4()), toy('#8c3b2e', { rim: 0, side: THREE.DoubleSide }), 1, false) };
    this.hi = this.P.map(q => 0); { const c = [0, 0, 0]; this.P.forEach((q, i) => { this.hi[i] = c[q.hs]++; }); this.hc = c; } this.hair = hair.map((g, k) => Object.assign(mk(g, toy('#fff', { rough: .55, side: THREE.DoubleSide })), { count: this.hc[k], visible: this.hc[k] > 0 })); this.root = grp(...Object.values(this.m), ...this.hair);
    const c = new THREE.Color(); this.P.forEach((q, i) => { this.m.body.setColorAt(i, c.set(q.shirt)); for (const k of ['head', 'nose']) this.m[k].setColorAt(i, c.set(q.skin)); for (const s of [0, 1]) { this.m.arm.setColorAt(i * 2 + s, c.set(q.shirt)); this.m.hand.setColorAt(i * 2 + s, c.set(q.skin)); } this.hair[q.hs].setColorAt(this.hi[i], c.set(q.hair)); });
  }
  // cheer 0..1 (number or fn(person, i)), lookAt: world point or null
  update(t, cheer = 0, lookAt = null) {
    const M = new THREE.Matrix4(), A = new THREE.Matrix4(), B = new THREE.Matrix4(), q = new THREE.Quaternion(), Z = V(0, 0, 1), O = V(1, 1, 1), z0 = new THREE.Matrix4().makeScale(0, 0, 0);
    this.P.forEach((p, i) => { const c = typeof cheer === 'function' ? cheer(p, i) : cheer, w = t * 9 * p.sp + p.ph, hop = c * Math.abs(Math.sin(w)) * .2, sq = 1 - c * .07 * Math.cos(2 * w); let yaw = p.yaw; if (lookAt) yaw = Math.atan2(lookAt.y - p.p[1], lookAt.x - p.p[0]);
      M.compose(V(p.p[0], p.p[1], (p.p[2] || 0) + hop * p.scale), q.setFromEuler(new THREE.Euler(wob(t * .8, p.ph) * .05 + c * Math.sin(w) * .06, p.lean || 0, yaw, 'ZYX')), V(p.scale / Math.sqrt(sq), p.scale / Math.sqrt(sq), p.scale * sq));
      this.m.body.setMatrixAt(i, M); let H = M; const pit = lookAt ? clamp(Math.atan2(lookAt.z - (p.p[2] || 0) - 1, Math.hypot(lookAt.x - p.p[0], lookAt.y - p.p[1])), -.4, .9) * .7 : (p.pit || 0) + wob(t, p.ph * 2) * .06;
      A.makeTranslation(0, 0, .86).multiply(B.makeRotationY(-pit)).multiply(B.makeTranslation(0, 0, -.86)); H = M.clone().multiply(A);
      this.m.head.setMatrixAt(i, H); this.m.nose.setMatrixAt(i, H); this.hair[p.hs].setMatrixAt(this.hi[i], H);
      for (const s of [0, 1]) { const sg = s ? 1 : -1; A.makeTranslation(.186, sg * .072, 1.03); this.m.eye.setMatrixAt(i * 2 + s, B.multiplyMatrices(H, A)); }
      A.makeTranslation(.192, 0, .95); this.m.mouth.setMatrixAt(i, B.multiplyMatrices(H, A));
      for (const s of [0, 1]) { const sg = s ? 1 : -1, up = clamp(c * 1.6 + (p.arms || 0)), sh = V(0, sg * .125, .68), hd = V(lerp(.06, .05, up) + .05 * Math.sin(w + s), sg * lerp(.27, .3 + .06 * Math.sin(w * 1.3 + s * 2), up), lerp(.4, 1.24, up)); if (p.hands) hd.set(...p.hands[s]);
        const d = hd.clone().sub(sh), L = d.length(); A.compose(sh, q.setFromUnitVectors(Z, d.normalize()), V(1, 1, L)); this.m.arm.setMatrixAt(i * 2 + s, B.multiplyMatrices(M, A)); A.makeTranslation(hd.x, hd.y, hd.z); this.m.hand.setMatrixAt(i * 2 + s, B.multiplyMatrices(M, A)); } });
    for (const o of [...Object.values(this.m), ...this.hair]) o.instanceMatrix.needsUpdate = true;
  }
}

// ---------- sky and clouds ----------
export function sky(top = '#3fa9f5', mid = '#9edcff', hor = '#eafaff', { sun = null, sunCol = '#fff6d8', stars = 0, R = 420 } = {}) {
  const u = { a: { value: new THREE.Color(top) }, b: { value: new THREE.Color(mid) }, c: { value: new THREE.Color(hor) }, sd: { value: sun ? sun.clone().normalize() : V(0, 0, -1) }, sc: { value: new THREE.Color(sunCol) }, st: { value: stars } };
  const m = new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, fog: false, uniforms: u, vertexShader: 'varying vec3 d; void main(){ d = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
    fragmentShader: `varying vec3 d; uniform vec3 a,b,c,sd,sc; uniform float st; float h(vec2 p){ return fract(sin(dot(p, vec2(12.98,78.23))) * 43758.5); }
    void main(){ vec3 n = normalize(d); float z = n.z; vec3 k = z < .22 ? mix(c, b, smoothstep(-.02, .22, z)) : mix(b, a, smoothstep(.22, .85, z)); float s = max(dot(n, sd), 0.); k += sc * (pow(s, 14.) * .22 + pow(s, 90.) * .35 + smoothstep(.9965, .9975, s) * .9);
    if (st > 0. && z > .02) { vec2 g = vec2(atan(n.y, n.x) * 28., asin(z) * 30.); vec2 f = fract(g) - .5, i = floor(g); float r = h(i); vec2 o = (vec2(h(i + 3.), h(i + 7.)) - .5) * .7; k += st * step(.72, r) * smoothstep(.06 + .06 * r, 0., length(f - o)) * vec3(1., .97, .85); } gl_FragColor = linearToOutputTexel(vec4(k, 1.)); }` });
  const o = new THREE.Mesh(new THREE.SphereGeometry(R, 40, 28).rotateX(PI / 2), m); o.frustumCulled = false; o.renderOrder = -10; return o;
}
export function cloud(seed = 1, col = '#ffffff', shade = '#d8ecfb') { const R = rng(seed), b = new Batch(), n = 5 + Math.floor(R() * 3); for (let i = 0; i < n; i++) { const u = i / (n - 1) - .5, r = (1 - Math.abs(u) * 1.1) * (1.1 + R() * .5) + .35; b.add(sph(r, 18), (x, y, z) => z < -.12 ? shade : col, { p: [u * 5.6, (R() - .5) * .9, r * .55 - .3], s: [1, .8, .82] }); } return b.mesh({ rough: .9, rim: .6, env: .7, cast: false }); }
export function clouds(list, col, shade) { const g = new THREE.Group(); list.forEach(([x, y, z, s, sp = .4], i) => { const c = cloud(i + 3, col, shade); c.position.set(x, y, z); c.scale.setScalar(s); c.rotation.z = Math.atan2(-x, y) ; c.userData = { x, y, sp }; c.material.fog = false; g.add(c); }); g.tick = t => g.children.forEach(c => { c.position.x = c.userData.x + t * c.userData.sp; }); return g; }

// ---------- plants ----------
export const tree = (h = 2.2, c1 = '#46b04a', c2 = '#6fd062', trunk = '#a8683a', seed = 1) => { const R = rng(seed), b = new Batch(); b.add(slathe([[.17, 0], [.13, .12], [.1, h * .3], [.1, h * .55]], 14, 10), trunk); const top = h * .72; for (const [x, y, z, r] of [[0, 0, top, h * .34], [h * .2, .05, top - h * .1, h * .23], [-h * .19, -.05, top - h * .08, h * .24], [.02, h * .19, top - h * .09, h * .22], [0, -h * .19, top - h * .12, h * .22], [0, 0, top + h * .2, h * .22]]) b.add(sph(r * (.93 + R() * .14), 18), (a, c, zz) => zz > z + r * .15 ? c2 : c1, { p: [x, y, z] }); return b; };
export const pine = (h = 3, c1 = '#2f9a55', c2 = '#4fc06c', trunk = '#9a5f38') => { const b = new Batch(); b.add(cyl(.13, .1, h * .3, 12), trunk); for (let k = 0; k < 3; k++) { const z = h * (.2 + k * .24), r = h * (.3 - k * .065), H = h * .36; b.add(slathe([[0, z], [r * .9, z], [r, z + .06], [r * .55, z + H * .5], [r * .12, z + H * .95], [0, z + H]], 20, 20), k % 2 ? c2 : c1); } return b; };
export const bush = (r = .5, c1 = '#46b04a', c2 = '#74d567', seed = 2) => { const R = rng(seed), b = new Batch(); for (let i = 0; i < 5; i++) { const a = i * 1.256, k = i ? r * .55 : 0; b.add(sph(r * (.6 + R() * .16), 16), (x, y, z) => z > r * .55 ? c2 : c1, { p: [Math.cos(a) * k, Math.sin(a) * k, r * .38 + (i ? 0 : r * .25)] }); } return b; };
export const flower = (col = '#ff7fb0', h = .3) => { const b = new Batch(); b.add(cyl(.012, .012, h, 6), '#4fae4a'); for (let k = 0; k < 5; k++) b.add(ell(.05, .036, .018, 10), col, { p: [Math.cos(k * 1.256) * .055, Math.sin(k * 1.256) * .055, h], r: [0, -.3, k * 1.256] }); b.add(sph(.034, 10), '#ffd640', { p: [0, 0, h + .012] }); return b; };
export const palm = (h = 5, bend = .9, seed = 1) => { const b = new Batch(), R = rng(seed), P = u => V(bend * u * u, 0, h * u); const n = 13; for (let i = 0; i < n; i++) { const a = P(i / n), c = P((i + 1) / n), d = c.clone().sub(a); b.add(lathe([[.17 - .006 * i, 0], [.145 - .006 * i, .02], [.12 - .005 * i, d.length() * 1.02]], 12).applyQuaternion(new THREE.Quaternion().setFromUnitVectors(V(0, 0, 1), d.normalize())), i % 2 ? '#b9824a' : '#a8713c', { p: a }); }
  const T0 = P(1); for (let k = 0; k < 9; k++) { const a = k * .698 + R() * .2, L = 1.9 + R() * .4, dr = .75 + R() * .5, lf = new THREE.BufferGeometry(), Ps = [], I = [], m = 12; for (let i = 0; i <= m; i++) { const u = i / m, r = L * u, z = .55 * Math.sin(u * 1.5) - dr * u * u * 1.35, w = .3 * Math.pow(Math.sin(PI * Math.min(1, u * .93 + .06)), .7) * (i % 2 ? 1 : .72); Ps.push(r, -w, z - .1 * (w > 0), r, 0, z + .04, r, w, z - .1); if (i) { const q = i * 3; I.push(q - 3, q, q - 2, q, q + 1, q - 2, q - 2, q + 1, q - 1, q + 1, q + 2, q - 1); } } lf.setAttribute('position', new THREE.Float32BufferAttribute(Ps, 3)); lf.setIndex(I); lf.computeVertexNormals(); const col = k % 2 ? '#3fae4e' : '#62c95a'; b.add(lf, col, { p: T0, r: [0, 0, a] }); const bk = lf.clone(); bk.setIndex(I.slice().reverse()); bk.computeVertexNormals(); b.add(bk, '#2f8f45', { p: T0, r: [0, 0, a] }); }
  for (let k = 0; k < 3; k++) b.add(sph(.14, 14), '#8a5a32', { p: [T0.x + Math.cos(k * 2.1) * .17, Math.sin(k * 2.1) * .17, T0.z - .14] }); return b; };
// scatter copies of prebuilt batches: list of {b: Batch, p:[x,y,z], s, yaw}
export const scatter = (items, opt) => { const B = new Batch(); for (const { b, p, s = 1, yaw = 0 } of items) B.put(b, { p, s, r: [0, 0, yaw] }); return B.mesh(opt); };

// ---------- particles: puffs, sparks, stars, confetti. fully deterministic from (t - birth) ----------
const puffTex = () => canvasTex(64, 64, (g) => { const r = g.createRadialGradient(32, 32, 4, 32, 32, 31); r.addColorStop(0, 'rgba(255,255,255,1)'); r.addColorStop(.6, 'rgba(255,255,255,.85)'); r.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = r; g.fillRect(0, 0, 64, 64); });
const starTex = () => canvasTex(128, 128, g => { g.translate(64, 64); g.fillStyle = '#fff'; g.beginPath(); for (let i = 0; i < 10; i++) { const a = -PI / 2 + i * PI / 5, r = i % 2 ? 28 : 60; g.lineTo(Math.cos(a) * r, Math.sin(a) * r); } g.closePath(); g.lineJoin = 'round'; g.lineWidth = 6; g.strokeStyle = '#fff'; g.stroke(); g.fill(); });
const ringTex = () => canvasTex(128, 128, g => { g.strokeStyle = '#fff'; g.lineWidth = 10; g.beginPath(); g.arc(64, 64, 54, 0, 7); g.stroke(); });
export class Fx {
  constructor(n = 260) { this.tex = { puff: puffTex(), star: starTex(), ring: ringTex() }; this.pool = []; this.root = new THREE.Group(); for (let i = 0; i < n; i++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: this.tex.puff, transparent: true, depthWrite: false })); s.visible = false; this.root.add(s); this.pool.push(s); } this.i = 0; }
  clear() { this.pool.forEach(s => (s.visible = false)); this.i = 0; }
  one(p, size, col, op = 1, tex = 'puff', rot = 0) { const s = this.pool[this.i++]; if (!s || op <= 0 || size <= 0) { if (s) s.visible = false; return; } s.visible = true; s.position.copy(p); s.scale.setScalar(size); s.material.map = this.tex[tex]; s.material.color.set(col); s.material.opacity = op; s.material.rotation = rot; }
  // ring of dust / burst at time t0
  burst(t, t0, p, { n = 14, r = 1, up = .4, life = .7, size = .35, col = '#fff', seed = 1, tex = 'puff', g = 0, op = .9 } = {}) { const u = (t - t0) / life; if (u < 0 || u > 1) return; const R = rng(seed * 991 + 7), e = ease.out(u); for (let i = 0; i < n; i++) { const a = i / n * 2 * PI + R() * .5, k = .6 + R() * .6, z = up * (.3 + R()); const c = Array.isArray(col) ? col[i % col.length] : col; this.one(V(p.x + Math.cos(a) * r * k * e, p.y + Math.sin(a) * r * k * e, p.z + z * e - g * u * u * life * life), size * (.5 + .8 * R()) * (tex === 'star' ? 1 - u * .5 : .6 + u), c, op * (1 - u * u), tex, a + u * 4); } }
  ring(t, t0, p, { r = 1.2, life = .45, col = '#fff', op = .9 } = {}) { const u = (t - t0) / life; if (u < 0 || u > 1) return; this.one(p, 2 * r * ease.out(u), col, op * (1 - u), 'ring'); }
}
export class Confetti {
  constructor(n = 320, cols = ['#ff5a5a', '#ffc72e', '#3fb6f0', '#5ccf5a', '#b07cf0', '#ff7fb0'], seed = 9) { const R = rng(seed); this.n = n; this.m = new THREE.InstancedMesh(plane(.05, .085), toy('#fff', { side: THREE.DoubleSide, rough: .5 }), n); this.m.frustumCulled = false; this.d = []; const c = new THREE.Color(); for (let i = 0; i < n; i++) { this.m.setColorAt(i, c.set(cols[i % cols.length])); this.d.push([R(), R(), R(), R(), R(), R()]); } this.root = this.m; this.m.castShadow = false; }
  // falls through a box of size w (xy) and height h centred on c; starts at t0
  update(t, t0, c, w = 6, h = 7, k = 1) { const M = new THREE.Matrix4(), q = new THREE.Quaternion(), vis = t >= t0; this.m.visible = vis; if (!vis) return; const dt = t - t0; this.d.forEach((r, i) => { const v = 1.2 + r[3] * .9, z = c.z + h * (1 + r[2] * .9) - v * dt * 1.6, x = c.x + (r[0] - .5) * w + Math.sin(dt * 2 + r[4] * 9) * .25, y = c.y + (r[1] - .5) * w + Math.cos(dt * 1.7 + r[5] * 9) * .25; const zz = z < c.z ? c.z + .012 : z; M.compose(V(x, y, zz), q.setFromEuler(z < c.z ? new THREE.Euler(0, 0, r[4] * 6) : new THREE.Euler(dt * (3 + r[4] * 5), dt * (2 + r[5] * 5), r[0] * 6)), V(k, k, k)); this.m.setMatrixAt(i, M); }); this.m.instanceMatrix.needsUpdate = true; }
}
