// renderer + post. 3D is drawn small (540x960, no AA) and scaled up 2x with bloom and a soft miniature blur, the UI is drawn on top at 1080x1920.
import * as THREE from 'three';
import { V, clamp, lerp, wob } from './util.js';
export const W = 1080, H = 1920, RW = 540, RH = 960;
export const G = { shake: 0, tiltshift: .9, focusY: .55, bloom: .42, flash: 0, flashCol: '#fff', wipe: null, sat: 1.06, vignette: .16 };   // per-frame look, reset by begin()
const cv = () => { const c = document.createElement('canvas'); return c; };
export class Stage {
  constructor() {
    const gl = cv(); gl.width = RW; gl.height = RH;
    this.r = new THREE.WebGLRenderer({ canvas: gl, antialias: false, preserveDrawingBuffer: true, powerPreference: 'low-power' });
    this.r.setSize(RW, RH, false); this.r.shadowMap.enabled = true; this.r.shadowMap.type = THREE.PCFShadowMap; this.r.toneMapping = THREE.NoToneMapping;
    this.cam = new THREE.PerspectiveCamera(40, RW / RH, .05, 900); this.out = cv(); this.out.width = W; this.out.height = H; this.g = this.out.getContext('2d');
    const rt = (w, h, d = false) => { const t = new THREE.WebGLRenderTarget(w, h, { depthBuffer: d, magFilter: THREE.LinearFilter, minFilter: THREE.LinearFilter }); return t; };
    this.rt = rt(RW, RH, true); this.rt.texture.colorSpace = THREE.SRGBColorSpace; this.h1 = rt(RW / 2, RH / 2); this.h2 = rt(RW / 2, RH / 2); this.q1 = rt(RW / 4, RH / 4); this.q2 = rt(RW / 4, RH / 4);
    const vs = 'varying vec2 v; void main(){ v = uv; gl_Position = vec4(position.xy, 0., 1.); }', sm = (u, fs) => new THREE.ShaderMaterial({ uniforms: u, vertexShader: vs, fragmentShader: 'varying vec2 v; ' + fs, depthTest: false, depthWrite: false, toneMapped: false });
    const S3 = 'vec3 enc(vec3 c){ return mix(c * 12.92, 1.055 * pow(max(c, vec3(1e-5)), vec3(1. / 2.4)) - .055, step(.0031308, c)); } ';
    this.q = { d: sm({ m: { value: null }, k: { value: 0 } }, 'uniform sampler2D m; uniform float k; ' + S3 + 'void main(){ vec3 c = texture2D(m, v).rgb; if (k > .5) { c = clamp((c * .86 - .5) * 3.4 + .5, 0., 1.) * .8; } else c = enc(c); gl_FragColor = vec4(c, 1.); }'),
      b: sm({ m: { value: null }, d: { value: new THREE.Vector2() } }, 'uniform sampler2D m; uniform vec2 d; void main(){ vec3 c = texture2D(m, v).rgb * .227; c += (texture2D(m, v + d * 1.385).rgb + texture2D(m, v - d * 1.385).rgb) * .3162; c += (texture2D(m, v + d * 3.231).rgb + texture2D(m, v - d * 3.231).rgb) * .0703; gl_FragColor = vec4(c, 1.); }'),
      f: sm({ a: { value: null }, h: { value: null }, b: { value: null }, bl: { value: 0 }, ts: { value: 0 }, fy: { value: 0 }, sat: { value: 1 }, vg: { value: 0 }, fl: { value: 0 }, fc: { value: new THREE.Color() } }, 'uniform sampler2D a, h, b; uniform float bl, ts, fy, sat, vg, fl; uniform vec3 fc; ' + S3 + 'void main(){ vec3 c = enc(texture2D(a, v).rgb); float k = smoothstep(.2, .37, abs(v.y - fy)) * min(1., ts); c = mix(c, texture2D(h, v).rgb, k); c = clamp(mix(vec3(dot(c, vec3(.2126, .7152, .0722))), c, sat), 0., 1.); vec3 g = texture2D(b, v).rgb * bl; c = 1. - (1. - c) * (1. - g); float r = length((v - .5) * vec2(1080., 1920.)) / 1920.; c = mix(c, vec3(.078, .118, .235), vg * clamp((r - .36) / .3, 0., 1.)); c = mix(c, fc, fl); gl_FragColor = vec4(c, 1.); }') };
    this.quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), this.q.d); this.quad.frustumCulled = false; this.qs = new THREE.Scene(); this.qs.add(this.quad); this.qc = new THREE.Camera();
  }
  world(scene, { sun = V(-.5, -.6, 1), sunCol = 0xfff1d6, sunI = 2.35, sky = 0xbfe4ff, gnd = 0xa8d08a, hemi = .75, env = .55, envTop = '#bfe6ff', envBot = '#b9c7a0', envSun = '#ffffff', fog = null, shadowSize = 1024 } = {}) {
    const L = new THREE.DirectionalLight(sunCol, sunI); L.castShadow = true; L.shadow.mapSize.set(shadowSize, shadowSize); L.shadow.bias = -.0006; L.shadow.normalBias = .02; L.shadow.radius = 2;
    scene.add(L, L.target); scene.add(new THREE.HemisphereLight(sky, gnd, hemi)); scene.sun = L; scene.sunDir = sun.clone().normalize();
    // tiny studio for reflections: gradient dome with softboxes
    const es = new THREE.Scene(), c = cv(); c.width = 64; c.height = 128; const g = c.getContext('2d'); const gr = g.createLinearGradient(0, 0, 0, 128);
    gr.addColorStop(0, envTop); gr.addColorStop(.48, envTop); gr.addColorStop(.54, envBot); gr.addColorStop(1, envBot); g.fillStyle = gr; g.fillRect(0, 0, 64, 128);
    g.fillStyle = envSun; g.globalAlpha = .95; g.fillRect(8, 14, 14, 26); g.fillRect(40, 22, 9, 18); g.globalAlpha = .6; g.fillRect(27, 34, 5, 12);
    const tx = new THREE.CanvasTexture(c); tx.colorSpace = THREE.SRGBColorSpace; const m = new THREE.Mesh(new THREE.SphereGeometry(20, 32, 24).rotateX(Math.PI / 2), new THREE.MeshBasicMaterial({ map: tx, side: THREE.BackSide })); es.add(m);
    const pm = new THREE.PMREMGenerator(this.r); scene.environment = pm.fromScene(es, .03).texture; scene.environmentIntensity = env; pm.dispose();
    if (fog) scene.fog = new THREE.Fog(...fog); return scene;
  }
  begin() { Object.assign(G, { shake: 0, tiltshift: .9, focusY: .55, bloom: .42, flash: 0, flashCol: '#fff', wipe: null, sat: 1.06, vignette: .16 }); this.look(V(6, -6, 3), V(0, 0, 1), 40); this.focus = V(); this.sr = 8; }
  look(p, t, fov = 40, roll = 0) { const c = this.cam; c.position.copy(p); c.up.set(0, 0, 1); c.lookAt(t); if (roll) c.rotateZ(roll); if (c.fov !== fov) { c.fov = fov; c.updateProjectionMatrix(); } }
  shadow(focus, r = 8) { this.focus = focus; this.sr = r; }
  project(p) { const q = p.clone().project(this.cam); return { x: (q.x + 1) / 2 * W, y: (1 - q.y) / 2 * H, ok: q.z < 1 && q.z > -1 }; }
  render(scene, t) {
    const L = scene.sun, s = this.sr, f = this.focus, tex = 2 * s / L.shadow.mapSize.x;
    const c = L.shadow.camera; Object.assign(c, { left: -s, right: s, top: s, bottom: -s, near: 1, far: 260 }); c.updateProjectionMatrix();
    L.target.position.set(Math.round(f.x / tex) * tex, Math.round(f.y / tex) * tex, f.z); L.position.copy(L.target.position).addScaledVector(scene.sunDir, 120); L.target.updateMatrixWorld();
    if (G.shake) { const k = G.shake; this.cam.position.add(V(wob(t * 14, 1) * k, wob(t * 13, 2) * k, wob(t * 15, 3) * k)); this.cam.rotateZ(wob(t * 11, 4) * k * .12); }
    this.cam.updateMatrixWorld(); this.r.setRenderTarget(this.rt); this.r.render(scene, this.cam); this.r.setRenderTarget(null);
  }
  // all on the GPU at 540x960: bloom, miniature blur, saturation, vignette, flash. then one 2x upscale onto the output canvas
  post() {
    const r = this.r, q = this.q, u = q.f.uniforms, pass = (m, t) => { this.quad.material = m; r.setRenderTarget(t); r.render(this.qs, this.qc); };
    q.d.uniforms.m.value = this.rt.texture; pass(q.d, this.h1); q.b.uniforms.m.value = this.h1.texture; q.b.uniforms.d.value.set(1 / 270, 0); pass(q.b, this.h2); q.b.uniforms.m.value = this.h2.texture; q.b.uniforms.d.value.set(0, 1 / 480); pass(q.b, this.h1);
    q.d.uniforms.m.value = this.h1.texture; q.d.uniforms.k.value = 1; pass(q.d, this.q1); q.d.uniforms.k.value = 0; q.b.uniforms.m.value = this.q1.texture; q.b.uniforms.d.value.set(1.6 / 135, 0); pass(q.b, this.q2); q.b.uniforms.m.value = this.q2.texture; q.b.uniforms.d.value.set(0, 1.6 / 240); pass(q.b, this.q1);
    Object.assign(u.a, { value: this.rt.texture }); u.h.value = this.h1.texture; u.b.value = this.q1.texture; u.bl.value = G.bloom; u.ts.value = G.tiltshift; u.fy.value = 1 - G.focusY; u.sat.value = G.sat; u.vg.value = G.vignette; u.fl.value = clamp(G.flash); u.fc.value.set(G.flashCol).convertLinearToSRGB(); pass(q.f, null);
    const g = this.g; g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1; g.globalCompositeOperation = 'source-over'; g.imageSmoothingEnabled = true; g.imageSmoothingQuality = 'medium'; g.drawImage(r.domElement, 0, 0, W, H);
  }
  // iris / slide wipes, drawn over everything but the UI. k: 0 open .. 1 closed
  wipe(k, col = '#28a0e8', x = W / 2, y = H / 2) { if (k <= 0) return; const g = this.g, R = Math.hypot(W, H) * .62 * (1 - k); g.fillStyle = col; g.beginPath(); g.rect(0, 0, W, H); g.arc(x, y, Math.max(0, R), 0, 7, true); g.fill(); g.lineWidth = 26; g.strokeStyle = 'rgba(255,255,255,.9)'; if (R > 0) { g.beginPath(); g.arc(x, y, R, 0, 7); g.stroke(); } }
}
