// Round 9 "toy world" renderer: three.js in headless Chromium, stepped one frame at a time from poses that come
// straight out of the flight logs (written by lib9/wii.py). Bright clean colours, rounded low-poly shapes, soft
// lighting, blob shadows, gradient sky, light fog. All models and scenery here are original.
import * as THREE from 'three';
import { OBJLoader } from 'three/addons/loaders/OBJLoader.js';
import { mergeVertices, toCreasedNormals } from 'three/addons/utils/BufferGeometryUtils.js';

const Z = new THREE.Vector3(0, 0, 1);
THREE.Object3D.DEFAULT_UP.set(0, 0, 1);

// ---------- small value noise ----------
function hash(x, y, s) { let h = (x * 374761393 + y * 668265263 + s * 2147483647) | 0; h = (h ^ (h >>> 13)) * 1274126177 | 0; return ((h ^ (h >>> 16)) >>> 0) / 4294967296; }
function vnoise(x, y, s) {
  const xi = Math.floor(x), yi = Math.floor(y), xf = x - xi, yf = y - yi;
  const u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf);
  const a = hash(xi, yi, s), b = hash(xi + 1, yi, s), c = hash(xi, yi + 1, s), d = hash(xi + 1, yi + 1, s);
  return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v;
}
function fbm(x, y, s, o = 4) { let t = 0, a = 0.5, f = 1; for (let i = 0; i < o; i++) { t += a * vnoise(x * f, y * f, s + i); a *= 0.5; f *= 2.03; } return t; }
const C = (a) => new THREE.Color().setRGB(a[0], a[1], a[2], THREE.SRGBColorSpace);

// ---------- the toy-plastic material: soft phong + a light rim ----------
function toy(col, o = {}) {
  const c = C(col); const hsl = {}; c.getHSL(hsl);
  if (!o.raw) c.setHSL(hsl.h, Math.min(1, hsl.s * 1.12), Math.min(0.92, hsl.l * 1.04 + 0.02));
  const spc = typeof o.spec === 'number' && o.spec <= 1 ? new THREE.Color(o.spec, o.spec, o.spec) : new THREE.Color(o.spec ?? 0x2a2a2a);
  const em = Array.isArray(o.emissive) ? C(o.emissive) : new THREE.Color(o.emissive ?? 0x000000);
  const m = new THREE.MeshPhongMaterial({ color: c, shininess: o.shiny ?? 28, specular: spc,
    transparent: (o.opacity ?? 1) < 1, opacity: o.opacity ?? 1, depthWrite: (o.opacity ?? 1) >= 1, side: o.side ?? THREE.FrontSide,
    emissive: em, flatShading: !!o.flat });
  const rim = o.rim ?? 0.28;
  m.onBeforeCompile = (sh) => {
    sh.uniforms.rimK = { value: rim };
    sh.fragmentShader = 'uniform float rimK;\n' + sh.fragmentShader.replace('#include <dithering_fragment>',
      `#include <dithering_fragment>
       { vec3 Nn = normalize(vNormal); vec3 Vv = normalize(vViewPosition);
         float r = pow(1.0 - clamp(dot(Nn, Vv), 0.0, 1.0), 3.0);
         gl_FragColor.rgb += vec3(1.0, 0.98, 0.94) * r * rimK; }`);
  };
  return m;
}

function radialTex(inner = 0.0, soft = 1.0) {
  const cv = document.createElement('canvas'); cv.width = cv.height = 128; const g = cv.getContext('2d');
  const gr = g.createRadialGradient(64, 64, 0, 64, 64, 64);
  gr.addColorStop(0, 'rgba(0,0,0,1)'); gr.addColorStop(inner, 'rgba(0,0,0,0.85)'); gr.addColorStop(soft, 'rgba(0,0,0,0)');
  g.fillStyle = gr; g.fillRect(0, 0, 128, 128); const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; return t;
}

// ---------- ground: mown stripes near, rolling hills far ----------
function lawnTex(w) {
  const cv = document.createElement('canvas'); cv.width = cv.height = 512; const g = cv.getContext('2d');
  const a = w.grass_a ?? '#7cca55', b = w.grass_b ?? '#6dbd4a';
  for (let i = 0; i < 8; i++) { g.fillStyle = i % 2 ? a : b; g.fillRect(i * 64, 0, 64, 512); }
  const img = g.getImageData(0, 0, 512, 512);
  for (let y = 0; y < 512; y++) for (let x = 0; x < 512; x++) {
    const k = (y * 512 + x) * 4, n = (fbm(x / 22, y / 22, 3, 3) - 0.5) * 26 + (hash(x, y, 9) - 0.5) * 10;
    img.data[k] += n; img.data[k + 1] += n * 1.1; img.data[k + 2] += n * 0.6;
  }
  g.putImageData(img, 0, 0);
  const t = new THREE.CanvasTexture(cv); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  return t;
}

function buildGround(w, scene) {
  const g = w.ground; if (!g) return;
  const size = g.size ?? 9000, seg = g.seg ?? 220;
  const geo = new THREE.PlaneGeometry(size, size, seg, seg);
  const pos = geo.attributes.position, col = new Float32Array(pos.count * 3);
  const flat = g.r_flat ?? 700, rout = g.r_hill ?? 1600, hmax = g.hmax ?? 120, cx = g.cx ?? 0, cy = g.cy ?? 0;
  const gA = new THREE.Color(g.near ?? '#ffffff'), gB = new THREE.Color(g.far ?? '#9fd17a'), gC = new THREE.Color(g.hilltop ?? '#7fc25e');
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i) + cx, y = pos.getY(i) + cy, r = Math.hypot(x - cx, y - cy);
    const k = Math.min(1, Math.max(0, (r - flat) / (rout - flat))), s = k * k * (3 - 2 * k);
    const n = fbm(x / 900, y / 900, 5);
    const h = s * hmax * (0.35 + 1.3 * n * n);
    pos.setX(i, x); pos.setY(i, y); pos.setZ(i, h);
    const pv = 0.9 + 0.2 * fbm(x / 160, y / 160, 11, 3);       // soft patches so the lawn isn't one flat colour
    const c = gA.clone().multiplyScalar(pv).lerp(gB, s).lerp(gC, Math.min(1, h / (hmax * 1.1)) * s);
    col[i * 3] = c.r; col[i * 3 + 1] = c.g; col[i * 3 + 2] = c.b;
  }
  geo.setAttribute('color', new THREE.BufferAttribute(col, 3)); geo.computeVertexNormals();
  const uv = geo.attributes.uv; const per = g.tile ?? 112;
  for (let i = 0; i < uv.count; i++) { uv.setXY(i, pos.getX(i) / per, pos.getY(i) / per); }
  const tex = lawnTex(g); tex.rotation = g.stripe_rot ?? 0;
  const m = new THREE.MeshLambertMaterial({ map: tex, vertexColors: true });
  const mesh = new THREE.Mesh(geo, m); mesh.receiveShadow = false; scene.add(mesh);
  for (const p of (g.paths ?? [])) {                  // dirt tracks / runways: flat strips laid on the field
    const L = Math.hypot(p.x1 - p.x0, p.y1 - p.y0); const s = new THREE.Mesh(new THREE.PlaneGeometry(L, p.w), new THREE.MeshLambertMaterial({ color: C(p.col), polygonOffset: true, polygonOffsetFactor: -2 }));
    s.position.set((p.x0 + p.x1) / 2, (p.y0 + p.y1) / 2, 0.03); s.rotation.z = Math.atan2(p.y1 - p.y0, p.x1 - p.x0); scene.add(s);
  }
}

// ---------- far earth: patchwork farmland, forest and lakes on a sphere, under the near lawn ----------
function fieldsTex(o) {
  const N = 1024, cv = document.createElement('canvas'); cv.width = cv.height = N; const g = cv.getContext('2d');
  const pal = o.pal ?? ['#8fcf63', '#a9d86e', '#c9d77a', '#79bb55', '#d8cf86', '#9ccc5e', '#6fae4c', '#b8da7a'];
  g.fillStyle = pal[0]; g.fillRect(0, 0, N, N);
  for (let k = 0; k < 900; k++) {                    // fields: jittered rectangles, slightly rotated
    const x = hash(k, 1, 31) * N, y = hash(k, 2, 31) * N, w = 30 + hash(k, 3, 31) * 110, h = 24 + hash(k, 4, 31) * 90;
    g.save(); g.translate(x, y); g.rotate((hash(k, 5, 31) - 0.5) * 0.3); g.fillStyle = pal[Math.floor(hash(k, 6, 31) * pal.length)];
    for (const dx of [-N, 0, N]) for (const dy of [-N, 0, N]) g.fillRect(dx - w / 2, dy - h / 2, w, h);
    g.restore();
  }
  g.strokeStyle = 'rgba(80,110,50,0.35)'; g.lineWidth = 2;
  for (let k = 0; k < 40; k++) { const y = hash(k, 7, 31) * N; g.beginPath(); g.moveTo(0, y); g.lineTo(N, y + (hash(k, 8, 31) - 0.5) * 200); g.stroke(); }
  const t = new THREE.CanvasTexture(cv); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
}
function buildEarth(w, scene) {
  const o = w.earth; if (!o) return;
  const size = o.size ?? 900000, seg = o.seg ?? 256, Re = 6371000.0, near = o.blend ?? 7000;
  const geo = new THREE.PlaneGeometry(size, size, seg, seg);
  // put most vertices near the middle: radius grows as r^2 so the close fields stay fine
  const pos = geo.attributes.position, col = new Float32Array(pos.count * 3), uvA = geo.attributes.uv;
  const lawn = C(o.lawn ?? [0.72, 0.86, 0.56]), forest = C(o.forest ?? [0.24, 0.48, 0.26]), dry = C(o.dry ?? [0.84, 0.80, 0.56]), lake = C(o.lake ?? [0.22, 0.52, 0.82]);
  for (let i = 0; i < pos.count; i++) {
    let x = pos.getX(i), y = pos.getY(i); const r0 = Math.hypot(x, y) / (size / 2), k = r0 * r0 * 1.0;
    x *= k / Math.max(r0, 1e-9) * (r0 > 0 ? 1 : 0); y *= k / Math.max(r0, 1e-9) * (r0 > 0 ? 1 : 0);
    x += o.cx ?? 0; y += o.cy ?? 0; const r = Math.hypot(x - (o.cx ?? 0), y - (o.cy ?? 0));
    pos.setX(i, x); pos.setY(i, y); pos.setZ(i, (o.z ?? -1.0) - r * r / (2 * Re));
    const n1 = fbm(x / 30000, y / 30000, 41), n2 = fbm(x / 9000, y / 9000, 43, 3), n3 = fbm(x / 14000, y / 14000, 47, 3);
    const c = new THREE.Color(1, 1, 1);
    c.lerp(forest, Math.min(1, Math.max(0, (n2 - 0.52) * 4.0)) * 0.75);
    c.lerp(dry, Math.min(1, Math.max(0, (n1 - 0.55) * 3.0)) * 0.6);
    if (n3 > 0.70) c.copy(lake);
    const b = Math.min(1, Math.max(0, (r - near * 0.7) / (near * 0.6)));      // fade to the lawn colour close in
    c.lerp(lawn, 1 - b);
    col[i * 3] = c.r; col[i * 3 + 1] = c.g; col[i * 3 + 2] = c.b;
    uvA.setXY(i, x / (o.tile ?? 7000), y / (o.tile ?? 7000));
  }
  geo.setAttribute('color', new THREE.BufferAttribute(col, 3)); geo.computeVertexNormals();
  const m = new THREE.MeshLambertMaterial({ map: fieldsTex(o), vertexColors: true });
  scene.add(new THREE.Mesh(geo, m));
}

// ---------- props ----------
function smoothGeo(geo, ang = 35) { const g = mergeVertices(geo.deleteAttribute('normal') && geo); return toCreasedNormals(g, ang * Math.PI / 180); }
function instanced(geo, mat, items, f) {
  const m = new THREE.InstancedMesh(geo, mat, items.length); const M = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3(), p = new THREE.Vector3(), c = new THREE.Color();
  items.forEach((it, i) => { const r = f(it, p, q, s, c); M.compose(p, q, s); m.setMatrixAt(i, M); if (r) m.setColorAt(i, c); });
  m.instanceMatrix.needsUpdate = true; if (m.instanceColor) m.instanceColor.needsUpdate = true; return m;
}
function buildProps(w, scene) {
  const trees = w.trees ?? [];
  const round = trees.filter(t => t[3] === 0), pine = trees.filter(t => t[3] === 1), bales = w.bales ?? [];
  const trunkG = new THREE.CylinderGeometry(0.22, 0.32, 1, 7); trunkG.rotateX(Math.PI / 2); trunkG.translate(0, 0, 0.5);
  const trunkM = toy([0.55, 0.36, 0.2], { rim: 0.1, shiny: 5 });
  const leafM = toy([1, 1, 1], { raw: true, rim: 0.22, shiny: 10 });
  const hue = (c, it, base, j) => { const h = hash(Math.round(it[0] * 10), Math.round(it[1] * 10), 7); c.setRGB(base[0] * (0.85 + 0.3 * h), base[1] * (0.9 + 0.2 * h), base[2] * (0.8 + 0.3 * h), THREE.SRGBColorSpace); return true; };
  if (trees.length) scene.add(instanced(trunkG, trunkM, trees, (it, p, q, s) => { p.set(it[0], it[1], 0); s.set(it[2], it[2], it[2] * (it[3] ? 2.2 : 2.6)); }));
  const ball = smoothGeo(new THREE.IcosahedronGeometry(1, 2));
  scene.add(instanced(ball, leafM, round, (it, p, q, s, c) => { p.set(it[0], it[1], it[2] * 4.6); s.set(it[2] * 2.5, it[2] * 2.5, it[2] * 2.9); q.setFromAxisAngle(Z, it[0]); return hue(c, it, [0.30, 0.68, 0.22]); }));
  const cone = smoothGeo(new THREE.ConeGeometry(1, 1, 9, 1)); cone.rotateX(Math.PI / 2);
  for (const [z0, r0, h0] of [[2.2, 2.4, 4.2], [4.4, 1.8, 3.6], [6.4, 1.2, 3.0]])
    scene.add(instanced(cone, leafM, pine, (it, p, q, s, c) => { p.set(it[0], it[1], it[2] * (z0 + h0 / 2)); s.set(it[2] * r0, it[2] * r0, it[2] * h0); return hue(c, it, [0.16, 0.50, 0.26]); }));
  if (bales.length) {
    const bg = smoothGeo(new THREE.CylinderGeometry(0.75, 0.75, 1.2, 18), 50);
    scene.add(instanced(bg, toy([0.95, 0.78, 0.36], { rim: 0.2 }), bales, (it, p, q, s) => { p.set(it[0], it[1], 0.75); q.setFromAxisAngle(Z, it[2]); s.set(1, 1, 1); }));
  }
  // blob shadows under trees and bales
  const sh = [...trees.map(t => [t[0], t[1], t[2] * 2.8]), ...bales.map(b => [b[0], b[1], 1.3])];
  if (sh.length) {
    const sg = new THREE.PlaneGeometry(2, 2); const sm = new THREE.MeshBasicMaterial({ map: radialTex(0.35, 1.0), transparent: true, opacity: w.blob_op ?? 0.34, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -4 });
    const sun = new THREE.Vector3(...w.sun);
    scene.add(instanced(sg, sm, sh, (it, p, q, s) => { p.set(it[0] - sun.x / sun.z * it[2] * 0.6, it[1] - sun.y / sun.z * it[2] * 0.6, 0.05); s.set(it[2], it[2], 1); }));
  }
  // puffy clouds
  const cl = w.clouds ?? [];
  if (cl.length) {
    const cm = toy([1, 1, 1], { raw: true, rim: 0.30, shiny: 1, spec: 0.0, emissive: w.cloud_em ?? [0.62, 0.66, 0.72] }); const items = [];
    cl.forEach((c, k) => { for (let j = 0; j < 7; j++) { const a = hash(k, j, 3) * 6.28, d = hash(k, j, 4) * c[3] * 0.9; items.push([c[0] + Math.cos(a) * d * 1.3, c[1] + Math.sin(a) * d, c[2] + hash(k, j, 5) * c[3] * 0.25, c[3] * (0.45 + 0.4 * hash(k, j, 6))]); } });
    scene.add(instanced(ball, cm, items, (it, p, q, s) => { p.set(it[0], it[1], it[2]); s.set(it[3], it[3], it[3] * 0.62); }));
  }
}

function buildSky(w, scene) {
  const top = C(w.sky_top ?? [0.22, 0.52, 0.92]), hor = C(w.sky_hor ?? [0.82, 0.92, 1.0]);
  const g = new THREE.SphereGeometry(w.far * 0.92, 32, 16);
  const m = new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, depthTest: false, fog: false,
    uniforms: { top: { value: top }, hor: { value: hor }, sun: { value: new THREE.Vector3(...w.sun).normalize() }, low: { value: C(w.sky_low ?? [0.62, 0.78, 0.6]) }, dip: { value: 0 }, hp: { value: 0.55 } },
    vertexShader: 'varying vec3 vd; void main(){ vd = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position + cameraPosition, 1.0); gl_Position.z = 0.0; }',
    fragmentShader: `uniform vec3 top, hor, low, sun; uniform float dip, hp; varying vec3 vd;
      void main(){ float e = (vd.z + dip) / (1.0 + dip); vec3 c = e > 0.0 ? mix(hor, top, pow(clamp(e, 0.0, 1.0), hp)) : mix(hor, low, clamp(-e * 6.0, 0.0, 1.0));
        float s = max(dot(vd, sun), 0.0); c += vec3(1.0, 0.95, 0.8) * (pow(s, 600.0) * 2.0 + pow(s, 24.0) * 0.18);
        gl_FragColor = vec4(c, 1.0);
        #include <colorspace_fragment>
      }` });
  m.onBeforeCompile = () => {}; SKYM = m; const sky = new THREE.Mesh(g, m); sky.frustumCulled = false; sky.renderOrder = -10; scene.add(sky);
  scene.fog = new THREE.Fog(w.fog_col ? C(w.fog_col) : hor, w.fog_near ?? 250, w.fog_far ?? 2600);
}

// ---------- vehicles ----------
async function buildModels(spec, scene) {
  const loader = new OBJLoader(); const cache = {}; const out = {};
  for (const md of spec.models) {
    const grp = new THREE.Group(); grp.name = md.name;
    for (const v of md.visuals) {
      let geo;
      if (v.obj) {
        if (!cache[v.obj]) { const o = loader.parse(await (await fetch(v.obj)).text()); const gs = []; o.traverse(c => { if (c.isMesh) gs.push(c.geometry); }); cache[v.obj] = gs; }
        for (const g0 of cache[v.obj]) {
          let g = g0.clone(); g.deleteAttribute('uv'); g = mergeVertices(g.deleteAttribute('normal') && g, 1e-5); g = toCreasedNormals(g, (v.crease ?? 40) * Math.PI / 180);
          const mesh = new THREE.Mesh(g, toy(v.color, { opacity: v.opacity, shiny: v.shiny, spec: v.spec, emissive: v.emissive, rim: v.rim, side: v.opacity < 1 ? THREE.DoubleSide : THREE.FrontSide }));
          mesh.userData.veh = true; place(mesh, v.pose); grp.add(mesh);
        }
        continue;
      }
      if (v.box) geo = new THREE.BoxGeometry(...v.box);
      else if (v.cyl) { geo = new THREE.CylinderGeometry(v.cyl[0], v.cyl[0], v.cyl[1], 14); geo.rotateX(Math.PI / 2); }
      else if (v.sphere) geo = new THREE.SphereGeometry(v.sphere, 16, 10);
      if (!geo) continue;
      const mesh = new THREE.Mesh(geo, toy(v.color, { opacity: v.opacity, side: v.opacity < 1 ? THREE.DoubleSide : THREE.FrontSide })); mesh.userData.veh = true; place(mesh, v.pose); grp.add(mesh);
    }
    grp.matrixAutoUpdate = true; scene.add(grp); out[md.name] = grp;
  }
  return out;
}
function place(m, p) { if (!p) return; m.position.set(p[0], p[1], p[2]); m.rotation.set(p[3], p[4], p[5], 'ZYX'); }


// ---------- extras: water, seabed, crop fields, particle streams ----------
const U = { time: { value: 0 } };            // sim time of the current frame, for anything animated
function buildWater(w, scene) {
  const o = w.water; if (!o) return;
  const size = o.size ?? 6000, seg = o.seg ?? 200;
  const geo = new THREE.PlaneGeometry(size, size, seg, seg);
  const m = toy(o.col ?? [0.16, 0.55, 0.86], { raw: true, shiny: 90, spec: 0.55, rim: 0.35, opacity: o.opacity ?? 1 });
  const cb = m.onBeforeCompile;
  m.onBeforeCompile = (sh) => {
    cb(sh); sh.uniforms.uT = U.time; sh.uniforms.uA = { value: o.amp ?? 0.12 };
    sh.vertexShader = 'uniform float uT, uA;\n' + sh.vertexShader
      .replace('#include <beginnormal_vertex>', `vec3 wp0 = (modelMatrix * vec4(position, 1.0)).xyz;
         float k1 = 0.55, k2 = 0.9, k3 = 0.33;
         float dx = uA * (k1 * cos(wp0.x * k1 + uT * 1.3) + 0.6 * k2 * cos((wp0.x + wp0.y) * k2 * 0.7 + uT * 1.9));
         float dy = uA * (k3 * cos(wp0.y * k3 + uT * 0.9) + 0.6 * k2 * 0.7 * cos((wp0.x + wp0.y) * k2 * 0.7 + uT * 1.9));
         vec3 objectNormal = normalize(vec3(-dx, -dy, 1.0));`)
      .replace('#include <begin_vertex>', `vec3 transformed = vec3(position);
         transformed.z += uA * (sin(wp0.x * 0.55 + uT * 1.3) + 0.6 * sin((wp0.x + wp0.y) * 0.63 + uT * 1.9) + sin(wp0.y * 0.33 + uT * 0.9));`);
  };
  const mesh = new THREE.Mesh(geo, m); mesh.position.set(o.cx ?? 0, o.cy ?? 0, o.z ?? 0); scene.add(mesh);
  for (const b of o.rings ?? []) {}   // reserved
}
function buildSeabed(w, scene) {
  const o = w.seabed; if (!o) return;
  const nx = o.nx, ny = o.ny, geo = new THREE.PlaneGeometry(o.dx * (nx - 1), o.dy * (ny - 1), nx - 1, ny - 1);
  const pos = geo.attributes.position, col = new Float32Array(pos.count * 3);
  const a = new THREE.Color(...(o.col_a ?? [0.93, 0.82, 0.55])), b = new THREE.Color(...(o.col_b ?? [0.62, 0.72, 0.42]));
  for (let i = 0; i < pos.count; i++) {
    const ix = i % nx, iy = Math.floor(i / nx), z = o.z[(ny - 1 - iy) * nx + ix];
    pos.setZ(i, z);
    const x = pos.getX(i) + o.x0 + o.dx * (nx - 1) / 2, y = pos.getY(i) + o.y0 + o.dy * (ny - 1) / 2;
    const n = fbm(x / 12, y / 12, 21, 3), c = a.clone().lerp(b, Math.min(1, Math.max(0, n * 1.6 - 0.45)));
    col[i * 3] = c.r; col[i * 3 + 1] = c.g; col[i * 3 + 2] = c.b;
  }
  geo.setAttribute('color', new THREE.BufferAttribute(col, 3)); geo.computeVertexNormals();
  const mesh = new THREE.Mesh(geo, new THREE.MeshLambertMaterial({ vertexColors: true }));
  mesh.position.set(o.x0 + o.dx * (nx - 1) / 2, o.y0 + o.dy * (ny - 1) / 2, 0); scene.add(mesh);
}
async function buildFields(w, scene, dir) {
  for (const f of w.fields ?? []) {
    // a flat crop field: rows along +v, a sprayed-time texture (Float32, NU x NV cells) that darkens once uTime passes it
    const geo = new THREE.PlaneGeometry(f.u1 - f.u0, f.v1 - f.v0, 1, 1);
    let wtTex = null;
    if (f.wet) {
      const buf = new Float32Array(await (await fetch(dir + '/' + f.wet)).arrayBuffer());
      wtTex = new THREE.DataTexture(buf, f.nu, f.nv, THREE.RedFormat, THREE.FloatType); wtTex.needsUpdate = true;
      wtTex.magFilter = THREE.NearestFilter; wtTex.minFilter = THREE.NearestFilter;
    }
    const m = new THREE.ShaderMaterial({ fog: true, lights: false,
      uniforms: THREE.UniformsUtils.merge([THREE.UniformsLib.fog, { uT: { value: 0 }, wt: { value: null }, sp: { value: f.spacing ?? 0.76 }, rw: { value: f.row_w ?? 0.42 },
        leaf: { value: C(f.leaf ?? [0.38, 0.70, 0.24]) }, soil: { value: C(f.soil ?? [0.62, 0.46, 0.30]) }, wetc: { value: C(f.wet_col ?? [0.22, 0.36, 0.30]) }, hasWet: { value: wtTex ? 1 : 0 } }]),
      vertexShader: `varying vec2 vUv; varying vec2 vF;
        #include <fog_pars_vertex>
        void main(){ vUv = uv; vF = position.xy; vec4 mvPosition = modelViewMatrix * vec4(position, 1.0); gl_Position = projectionMatrix * mvPosition;
        #include <fog_vertex>
        }`,
      fragmentShader: `uniform float uT, sp, rw, hasWet; uniform sampler2D wt; uniform vec3 leaf, soil, wetc; varying vec2 vUv; varying vec2 vF;
        #include <fog_pars_fragment>
        float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
        void main(){
          float u = vF.x + ${((f.u0 + f.u1) / 2).toFixed(3)};
          float ph = fract(u / sp); float d = abs(ph - 0.5) * sp - rw * 0.5;
          float fw = fwidth(u); float cov = clamp(0.5 - d / max(fw * 0.8, 1e-4), 0.0, 1.0);
          cov = mix(cov, rw / sp, clamp((fw / sp - 0.28) / 0.3, 0.0, 1.0));   // far away: blend the rows to their average, no moire
          float bump = 0.9 + 0.2 * h(floor(vF * 2.5));
          vec3 c = mix(soil * (0.95 + 0.1 * h(floor(vF * 7.0))), leaf * bump, cov);
          if (hasWet > 0.5) { float t0 = texture2D(wt, vUv).r; float k = clamp((uT - t0) / 0.6, 0.0, 1.0); float fr = clamp(1.0 - (uT - t0) / 2.5, 0.0, 1.0) * k;
            c = mix(c, c * 0.62 + wetc * 0.25, k); c += vec3(0.10, 0.16, 0.20) * fr * 0.6; }
          gl_FragColor = vec4(c, 1.0);
          #include <colorspace_fragment>
          #include <fog_fragment>
        }` });
    if (wtTex) m.uniforms.wt.value = wtTex;
    FIELDS.push(m);
    const mesh = new THREE.Mesh(geo, m);
    mesh.position.set(f.cx, f.cy, 0.02); mesh.rotation.z = f.ang; scene.add(mesh);
  }
}
async function buildParticles(spec, scene, dir) {
  for (const p of spec.particles ?? []) {
    const buf = new Float32Array(await (await fetch(dir + '/' + p.file)).arrayBuffer());
    const geo = new THREE.BufferGeometry(); const pos = new Float32Array(p.k * 3);
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    const tex = (() => { const cv = document.createElement('canvas'); cv.width = cv.height = 32; const g = cv.getContext('2d');
      const gr = g.createRadialGradient(16, 16, 0, 16, 16, 16); gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.55, 'rgba(255,255,255,0.85)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
      g.fillStyle = gr; g.fillRect(0, 0, 32, 32); const t = new THREE.CanvasTexture(cv); return t; })();
    const m = new THREE.PointsMaterial({ size: p.size ?? 0.08, color: C(p.color ?? [1, 1, 1]), transparent: true, opacity: p.opacity ?? 0.8, map: tex, depthWrite: false, sizeAttenuation: true, alphaTest: 0.02 });
    const pts = new THREE.Points(geo, m); pts.frustumCulled = false; scene.add(pts);
    PARTS.push({ pts, buf, k: p.k });
  }
}
const FIELDS = [], PARTS = [];

// ---------- main ----------
let R, S, CAM, ENTS = [], POSES, SPEC, BLOBS = [], SKYM = null;
window.init = async (dir) => {
  SPEC = await (await fetch(dir + '/scene.json')).json(); const w = SPEC.world;
  R = new THREE.WebGLRenderer({ logarithmicDepthBuffer: !!w.logdepth, antialias: SPEC.aa ?? true, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
  R.setPixelRatio(1); R.setSize(SPEC.RW ?? SPEC.W, SPEC.RH ?? SPEC.H);   // Wii look: draw at 480p with no MSAA, soften in Python
  R.outputColorSpace = THREE.SRGBColorSpace; R.toneMapping = THREE.NoToneMapping;
  document.body.appendChild(R.domElement);
  S = new THREE.Scene();
  CAM = new THREE.PerspectiveCamera(SPEC.vfov, SPEC.W / SPEC.H, w.near ?? 0.1, w.far);
  const hemi = new THREE.HemisphereLight(C(w.hemi_sky ?? [0.78, 0.88, 1.0]), C(w.hemi_gnd ?? [0.45, 0.55, 0.32]), w.hemi ?? 1.55); hemi.position.set(0, 0, 1); S.add(hemi);
  const sun = new THREE.DirectionalLight(C(w.sun_col ?? [1.0, 0.95, 0.86]), w.sun_i ?? 2.3); sun.position.set(...w.sun); S.add(sun);
  buildSky(w, S); buildEarth(w, S); buildGround(w, S); buildProps(w, S); buildWater(w, S); buildSeabed(w, S); await buildFields(w, S, dir); await buildParticles(SPEC, S, dir);
  const models = await buildModels(SPEC, S);
  ENTS = SPEC.ents.map(n => models[n] ?? null);
  const bt = radialTex(0.25, 1.0);
  for (const b of SPEC.blobs ?? []) {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.MeshBasicMaterial({ map: bt, transparent: true, opacity: 0.5, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -6 }));
    S.add(m); BLOBS.push({ m, i: SPEC.ents.indexOf(b.ent), r: b.r, op: b.op ?? 0.5, fade: b.fade ?? 25 });
  }
  const buf = await (await fetch(dir + '/poses.bin')).arrayBuffer(); POSES = new Float32Array(buf);
  return { n: SPEC.n, ents: SPEC.ents.length };
};
const SUNV = () => new THREE.Vector3(...SPEC.world.sun).normalize();
window.frame = (i, mask = false) => {
  const st = 7 + 7 * ENTS.length, o = i * st, P = POSES;
  CAM.position.set(P[o], P[o + 1], P[o + 2]); CAM.quaternion.set(P[o + 4], P[o + 5], P[o + 6], P[o + 3]);
  ENTS.forEach((g, k) => { if (!g) return; const b = o + 7 + 7 * k; g.position.set(P[b], P[b + 1], P[b + 2]); g.quaternion.set(P[b + 4], P[b + 5], P[b + 6], P[b + 3]); });
  const st_ = SPEC.t ? SPEC.t[i] : i / 30; U.time.value = st_; for (const f of FIELDS) f.uniforms.uT.value = st_;
  for (const q of PARTS) { const a = q.pts.geometry.attributes.position; a.array.set(q.buf.subarray(i * q.k * 3, (i + 1) * q.k * 3)); a.needsUpdate = true; }
  const AK = SPEC.world.alt_keys;
  if (AK && SKYM) {          // sky darkens and the horizon drops as the camera climbs: keys [z, top, hor, fog_near, fog_far, hp]
    const h = Math.max(0, CAM.position.z); let j = 0; while (j < AK.length - 2 && h > AK[j + 1][0]) j++;
    const a = AK[j], b2 = AK[j + 1], u = Math.min(1, Math.max(0, (h - a[0]) / (b2[0] - a[0])));
    const L = (p, q) => p + (q - p) * u;
    SKYM.uniforms.top.value.copy(C(a[1])).lerp(C(b2[1]), u); SKYM.uniforms.hor.value.copy(C(a[2])).lerp(C(b2[2]), u);
    S.fog.color.copy(SKYM.uniforms.hor.value); S.fog.near = L(a[3], b2[3]); S.fog.far = L(a[4], b2[4]); SKYM.uniforms.hp.value = L(a[5], b2[5]);
    SKYM.uniforms.dip.value = Math.sin(Math.acos(6371000 / (6371000 + h)));
  }
  const sv = SUNV();
  for (const b of BLOBS) {
    const g = ENTS[b.i]; const h = Math.max(0, g.position.z);
    b.m.position.set(g.position.x - sv.x / sv.z * h, g.position.y - sv.y / sv.z * h, (SPEC.world.blob_z ?? 0) + 0.06); b.m.visible = !b.off;
    const k = Math.exp(-h / b.fade), sc = b.r * (1 + 0.25 * Math.min(h, b.fade) / b.fade); b.m.scale.set(sc, sc, 1); b.m.material.opacity = b.op * k; b.m.visible = k > 0.02;
  }
  R.render(S, CAM);
  return R.domElement.toDataURL('image/jpeg', SPEC.q ?? 0.93);
};
window.ready = true;
