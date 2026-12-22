// Z-up rounded primitives, toy materials with a coloured rim light, and Batch for merging static scenery into one mesh.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { V } from './util.js';
const Zup = g => g.rotateX(Math.PI / 2);
export const sph = (r = 1, n = 20) => Zup(new THREE.SphereGeometry(r, n, Math.round(n * .7)));
export const ell = (x, y, z, n = 20) => sph(1, n).scale(x, y, z);
export const cyl = (r0, r1, h, n = 24, open = false) => Zup(new THREE.CylinderGeometry(r1, r0, h, n, 1, open)).translate(0, 0, h / 2);       // r0 at the bottom, base on z=0
export const cap = (r, h, n = 16) => Zup(new THREE.CapsuleGeometry(r, h, 6, n)).translate(0, 0, h / 2);
export const rbox = (x, y, z, r = .1, s = 3) => new RoundedBoxGeometry(x, y, z, s, Math.min(r, x / 2 - 1e-4, y / 2 - 1e-4, z / 2 - 1e-4));
export const box = (x, y, z) => new THREE.BoxGeometry(x, y, z);
export const tor = (R, r, n = 40, m = 12, arc = Math.PI * 2) => new THREE.TorusGeometry(R, r, m, n, arc);
export const lathe = (pts, n = 32) => Zup(new THREE.LatheGeometry(pts.map(p => new THREE.Vector2(p[0], p[1])), n));
// smooth lathe through control points
export const slathe = (pts, n = 32, m = 28) => { const c = new THREE.SplineCurve(pts.map(p => new THREE.Vector2(p[0], p[1]))); return Zup(new THREE.LatheGeometry(c.getPoints(m).map(p => new THREE.Vector2(Math.max(0, p.x), p.y)), n)); };
export const tube = (pts, r, n = 40, m = 10, closed = false) => new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts.map(p => p.isVector3 ? p : V(...p)), closed), n, r, m, closed);
export const rod = (a, b, r, m = 10) => { const d = b.clone().sub(a), L = d.length(); const g = cap(r, L, m); return g.applyQuaternion(new THREE.Quaternion().setFromUnitVectors(V(0, 0, 1), d.normalize())).translate(a.x, a.y, a.z); };
export const extr = (shape, depth, bevel = .04, seg = 3) => new THREE.ExtrudeGeometry(shape, { depth, bevelEnabled: bevel > 0, bevelSize: bevel, bevelThickness: bevel, bevelSegments: seg, curveSegments: 14 });
export const plane = (x, y, nx = 1, ny = 1) => new THREE.PlaneGeometry(x, y, nx, ny);
export const disc = (r, n = 40) => new THREE.CircleGeometry(r, n);
export const poly = pts => { const s = new THREE.Shape(); pts.forEach((p, i) => i ? s.lineTo(p[0], p[1]) : s.moveTo(p[0], p[1])); s.closePath(); return s; };
export const rrect = (x, y, r) => { const s = new THREE.Shape(), a = -x / 2, b = -y / 2; s.moveTo(a + r, b); s.lineTo(a + x - r, b); s.quadraticCurveTo(a + x, b, a + x, b + r); s.lineTo(a + x, b + y - r); s.quadraticCurveTo(a + x, b + y, a + x - r, b + y); s.lineTo(a + r, b + y); s.quadraticCurveTo(a, b + y, a, b + y - r); s.lineTo(a, b + r); s.quadraticCurveTo(a, b, a + r, b); return s; };
export const star = (R = 1, r = .5, n = 5) => poly([...Array(n * 2).keys()].map(i => { const a = Math.PI / 2 + i * Math.PI / n, k = i % 2 ? r : R; return [Math.cos(a) * k, Math.sin(a) * k]; }));
// superellipsoid: e<1 boxy, 1 round. param patch possible for visors
const sp = (w, e) => Math.sign(w) * Math.pow(Math.abs(w), e);
export function sell(a, b, c, e1 = .6, e2 = .6, nu = 48, nv = 28, az = [-Math.PI, Math.PI], el = [-Math.PI / 2, Math.PI / 2]) {
  const P = [], N = [], U = [], I = [];
  for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) { const u = az[0] + (az[1] - az[0]) * i / nu, v = el[0] + (el[1] - el[0]) * j / nv, cv = Math.cos(v), sv = Math.sin(v), cu = Math.cos(u), su = Math.sin(u);
    P.push(a * sp(cv, e1) * sp(cu, e2), b * sp(cv, e1) * sp(su, e2), c * sp(sv, e1)); const n = V(sp(cv, 2 - e1) * sp(cu, 2 - e2) / a, sp(cv, 2 - e1) * sp(su, 2 - e2) / b, sp(sv, 2 - e1) / c).normalize(); N.push(n.x, n.y, n.z); U.push(i / nu, j / nv); }
  for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) { const k = j * (nu + 1) + i; I.push(k, k + 1, k + nu + 2, k, k + nu + 2, k + nu + 1); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); g.setIndex(I); return g;
}
export const T = (g, { p = [0, 0, 0], r = [0, 0, 0], s = 1 } = {}) => { const m = new THREE.Matrix4().compose(p.isVector3 ? p : V(...p), new THREE.Quaternion().setFromEuler(new THREE.Euler(...r, 'ZYX')), typeof s === 'number' ? V(s, s, s) : V(...s)); return g.clone().applyMatrix4(m); };

export const RIM = { col: new THREE.Color('#dff2ff'), k: .5 };
export function toy(color = '#fff', { rough = .38, metal = 0, rim = 1, vc = false, map = null, emi = null, emiI = 1, op = 1, side = THREE.FrontSide, env = 1, flat = false, emap = null } = {}) {
  const m = new THREE.MeshStandardMaterial({ color, roughness: rough, metalness: metal, vertexColors: vc, map, transparent: op < 1, opacity: op, side, flatShading: flat, envMapIntensity: env }); if (emi) { m.emissive = new THREE.Color(emi); m.emissiveIntensity = emiI; } if (emap) m.emissiveMap = emap; if (op < 1) m.depthWrite = false;
  if (rim) { m.onBeforeCompile = s => { s.uniforms.uRim = { value: RIM.col }; s.uniforms.uRk = { value: RIM.k * rim };
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform vec3 uRim; uniform float uRk;').replace('#include <opaque_fragment>', `{ vec3 vv = normalize(vViewPosition); float fr = pow(1. - clamp(dot(normal, vv), 0., 1.), 3.2); vec3 up = (viewMatrix * vec4(0.,0.,1.,0.)).xyz; outgoingLight += uRim * fr * uRk * (.45 + .55 * clamp(dot(normal, up) * .7 + .5, 0., 1.)); }\n#include <opaque_fragment>`); }; m.customProgramCacheKey = () => 'rim'; }
  return m;
}
export const glow = (color, k = 1) => new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(k), fog: false });
export const mesh = (g, m, { p, r, s, cast = true, recv = true } = {}) => { const o = new THREE.Mesh(g, m); if (p) o.position.set(...p); if (r) { o.rotation.order = 'ZYX'; o.rotation.set(...r); } if (s) typeof s === 'number' ? o.scale.setScalar(s) : o.scale.set(...s); o.castShadow = cast; o.receiveShadow = recv; return o; };
export const grp = (...a) => { const g = new THREE.Group(); a.flat().filter(Boolean).forEach(x => g.add(x)); return g; };

export class Batch {
  constructor() { this.L = []; }
  add(g, col, tf) { g = tf ? T(g, tf) : g.clone(); if (g.index) g = g.toNonIndexed(); for (const k of Object.keys(g.attributes)) if (!['position', 'normal'].includes(k)) g.deleteAttribute(k);
    const n = g.attributes.position.count, c = new Float32Array(n * 3), P = g.attributes.position; const f = typeof col === 'function' ? col : null, k = f ? null : new THREE.Color(col);
    for (let i = 0; i < n; i++) { const q = f ? new THREE.Color(f(P.getX(i), P.getY(i), P.getZ(i))) : k; c[i * 3] = q.r; c[i * 3 + 1] = q.g; c[i * 3 + 2] = q.b; } g.setAttribute('color', new THREE.BufferAttribute(c, 3)); this.L.push(g); return this; }
  // add everything another batch holds, moved
  put(b, tf) { for (const g of b.L) this.L.push(T(g, tf)); return this; }
  mesh(opt = {}) { const g = mergeGeometries(this.L); g.computeBoundingSphere(); const m = mesh(g, toy('#fff', { vc: true, ...opt })); if (opt.cast === false) m.castShadow = false; return m; }
}
export function canvasTex(w, h, f, { rep = null, near = false } = {}) { const c = document.createElement('canvas'); c.width = w; c.height = h; f(c.getContext('2d'), w, h); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; if (rep) { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(...rep); } if (near) t.magFilter = THREE.NearestFilter; t.anisotropy = 4; return t; }
