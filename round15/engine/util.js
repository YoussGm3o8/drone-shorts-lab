// small maths, easing and flight-track helpers. World frame: x east, y north, z up (metres). Body frame: x forward, y left, z up.
import * as THREE from 'three';
THREE.Object3D.DEFAULT_UP.set(0, 0, 1);
export const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const lerp = (a, b, u) => a + (b - a) * u;
export const ss = (a, b, x) => { const u = clamp((x - a) / (b - a)); return u * u * (3 - 2 * u); };
export const ease = { io: u => { u = clamp(u); return u * u * (3 - 2 * u); }, out: u => 1 - Math.pow(1 - clamp(u), 3), in: u => Math.pow(clamp(u), 3),
  back: u => { u = clamp(u); const c = 1.9; return 1 + (c + 1) * Math.pow(u - 1, 3) + c * Math.pow(u - 1, 2); },
  elastic: u => { u = clamp(u); return u === 0 || u === 1 ? u : Math.pow(2, -9 * u) * Math.sin((u * 8 - .75) * 2.0944) + 1; } };
export const rng = s => () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
export const wob = (t, s = 0) => .5 * Math.sin(t * 1.7 + s * 3.1) + .3 * Math.sin(t * 2.9 + s * 7.7) + .2 * Math.sin(t * 4.7 + s * 1.3);   // smooth noise -1..1
export const vl = (a, b, u) => a.clone().lerp(b, u);

// flight track exported by tools/export.py: {t0, dt, p:[x,y,z,...], q:[x,y,z,w,...], ch:{name:[...]}, marks:[[t,text],...]}
export class Track {
  constructor(d) { Object.assign(this, d); this.n = d.p.length / 3; this.t1 = d.t0 + (this.n - 1) * d.dt; }
  // turn the whole flight about the vertical and move it, so that it lines up with the scene
  turn(a, dx = 0, dy = 0, dz = 0) { const c = Math.cos(a), s = Math.sin(a), p = this.p, q = this.q, Q = new THREE.Quaternion().setFromAxisAngle(V(0, 0, 1), a), k = new THREE.Quaternion(); for (let i = 0; i < p.length; i += 3) { const x = p[i], y = p[i + 1]; p[i] = c * x - s * y + dx; p[i + 1] = s * x + c * y + dy; p[i + 2] += dz; } for (let i = 0; i < q.length; i += 4) { k.set(q[i], q[i + 1], q[i + 2], q[i + 3]).premultiply(Q); q[i] = k.x; q[i + 1] = k.y; q[i + 2] = k.z; q[i + 3] = k.w; } return this; }
  _i(t) { const x = clamp((t - this.t0) / this.dt, 0, this.n - 1.0001), i = Math.floor(x); return [i, x - i]; }
  pos(t) { const [i, f] = this._i(t), p = this.p, a = i * 3; return V(lerp(p[a], p[a + 3], f), lerp(p[a + 1], p[a + 4], f), lerp(p[a + 2], p[a + 5], f)); }
  quat(t) { const [i, f] = this._i(t), q = this.q, a = i * 4; return new THREE.Quaternion(q[a], q[a + 1], q[a + 2], q[a + 3]).slerp(new THREE.Quaternion(q[a + 4], q[a + 5], q[a + 6], q[a + 7]), f); }
  ch1(name, t) { const [i, f] = this._i(t), c = this.ch[name]; return lerp(c[i], c[i + 1], f); }
  vel(t, h = .06) { return this.pos(t + h).sub(this.pos(t - h)).multiplyScalar(.5 / h); }
  // centred average: a camera-friendly path with no lag
  smooth(t, w = 1, n = 13) { const o = V(); for (let k = 0; k < n; k++) o.add(this.pos(t + w * (k / (n - 1) - .5))); return o.multiplyScalar(1 / n); }
  tilt(t) { return Math.acos(clamp(V(0, 0, 1).applyQuaternion(this.quat(t)).z, -1, 1)) * 180 / Math.PI; }
  mark(s, k = 0) { const m = this.marks.filter(m => m[1].includes(s))[k]; if (!m) throw Error('no mark ' + s); return m[0]; }
}

// shots laid end to end. shot = {id, d, f(tl, u, t)}
export class Timeline {
  constructor(shots) { let t = 0; this.shots = shots.map(s => { const o = { ...s, t0: t }; t += s.d; return o; }); this.dur = t; }
  get(id) { const s = this.shots.find(s => s.id === id); if (!s) throw Error('no shot ' + id); return s; }
  at(id, dt = 0) { return this.get(id).t0 + dt; }
  run(t) { const s = this.shots.find(s => t < s.t0 + s.d - 1e-6) || this.shots.at(-1); s.f(t - s.t0, (t - s.t0) / s.d, t, s); return s; }
}
export const loadJSON = async p => (await fetch(p)).json();
