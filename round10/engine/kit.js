// everything a short needs in one import, plus Show: the bookkeeping every short repeats (sound cues, props to reset each frame, camera moves)
import * as THREE from 'three';
import { V, clamp, lerp, ss, ease, rng, wob, Track, Timeline, loadJSON, vl } from './util.js'; import { G } from './core.js';
import * as C from './toys.js'; import * as Q from './geo.js'; import * as W from './world.js'; import * as U from './ui.js';
export { THREE, V, clamp, lerp, ss, ease, rng, wob, Track, Timeline, loadJSON, vl, G, C, Q, W, U }; export const PI = Math.PI;
export class Show {
  constructor(st, s, { fx = 260, confetti = 420 } = {}) { this.st = st; this.s = s; this.ui = new U.UI(st.g); this.fx = new C.Fx(fx); this.cf = new C.Confetti(confetti); s.add(this.fx.root, this.cf.root); this.S = []; this.hum = []; this.cur = 0; this.ticks = []; }
  shots(list) { this.TL = new Timeline(list); for (let t = 0; t < this.TL.dur; t += .05) this.hum.push([+t.toFixed(2), 200, .26]); return this; }
  at(id, dt, n, v = .5, o = {}) { this.S.push({ t: this.TL.at(id, dt), n, v, ...o }); return this; }
  // motor sound over part of a shot: pitch and volume are functions of the time inside it
  motor(id, a, b, f, v) { this.hum.forEach(x => { const q = x[0] - this.TL.at(id); if (q >= a && q < b) { x[1] = typeof f === 'function' ? f(q) : f; x[2] = typeof v === 'function' ? v(q) : v; } }); return this; }
  quiet(id, a = 0, b = 99) { const d = this.TL.get(id).d; return this.motor(id, a, Math.min(b, d), 190, 0); }
  go(t, focus, r = 7) { this.st.shadow(focus, r); this.st.render(this.s, t); this.st.post(); }
  at3(p) { return this.st.project(p); }
  done(stills = {}, pre = () => {}) { const reset = t => { this.cur = t; this.fx.clear(); this.cf.update(-1, 0, V()); pre(t); this.ticks.forEach(f => f(t)); };
    return { dur: this.TL.dur, fps: 30, sfx: this.S.sort((a, b) => a.t - b.t), hum: this.hum, cues: Object.fromEntries(this.TL.shots.map(s => [s.id, s.t0])), frame: t => { reset(t); this.TL.run(t); }, stills: Object.fromEntries(Object.entries(stills).map(([k, f]) => [k, () => { reset(2); f(); }])) }; }
}
export const quatYPR = (yaw = 0, pitch = 0, roll = 0) => new THREE.Quaternion().setFromEuler(new THREE.Euler(roll, pitch, yaw, 'ZYX'));
export const yawOf = q => { const f = V(1, 0, 0).applyQuaternion(q); return Math.atan2(f.y, f.x); };
// rows of people around an arc or along a line, facing a point
export const rowsLine = (a, b, n, rows, back, face, R, jit = .12) => { const o = []; for (let r = 0; r < rows; r++) for (let i = 0; i < n; i++) { const u = (i + .5 + (r % 2) * .5) / n, x = lerp(a[0], b[0], u) + back[0] * r + (R() - .5) * jit, y = lerp(a[1], b[1], u) + back[1] * r + (R() - .5) * jit; o.push({ p: [x, y, (a[2] || 0) + (back[2] || 0) * r], yaw: Math.atan2(face[1] - y, face[0] - x), scale: .93 + R() * .14 }); } return o; };
