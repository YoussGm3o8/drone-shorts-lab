// Renderer for the round 11 look: a real flying field instead of a toy world.
// Linear HDR render -> glow, filmic tone curve, light haze, FXAA, grain -> 1080x1920 canvas, the ground station overlay is drawn on top.
import * as THREE from 'three';
import { V, clamp, lerp, wob } from './util.js';
export const W = 1080, H = 1920;
const q0 = new URLSearchParams(globalThis.location?.search || ''), RS = +(q0.get('rs') || .75);
export const RW = Math.round(W * RS), RH = Math.round(H * RS);
export const G = { propZ: { value: null }, propS: { value: new THREE.Vector2(1, 1) } };
const DEF = { shake: 0, exposure: 1.22, bloom: .10, flash: 0, flashCol: '#fff', fade: 0, sat: 1.0, contrast: 1.0, vignette: .22, grain: .020, warm: 0, dof: 1, mb: 1, ao: 1, focusD: 0, night: 0 };
const cv = () => document.createElement('canvas');
export const NOISE = `float hh(vec2 p){ p = fract(p*vec2(123.34,456.21)); p += dot(p,p+45.32); return fract(p.x*p.y); }
 float ns(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(hh(i),hh(i+vec2(1,0)),f.x),mix(hh(i+vec2(0,1)),hh(i+vec2(1,1)),f.x),f.y); }
 float fbm(vec2 p){ float a=.5,s=0.; mat2 m=mat2(1.6,1.2,-1.2,1.6); for(int i=0;i<6;i++){ s+=a*ns(p); p=m*p; a*=.5; } return s; }`;
export class Stage {
  constructor() {
    const gl = cv(); gl.width = RW; gl.height = RH;
    this.r = new THREE.WebGLRenderer({ canvas: gl, antialias: false, preserveDrawingBuffer: true }); this.r.setSize(RW, RH, false); this.r.shadowMap.enabled = true; this.r.shadowMap.type = THREE.PCFShadowMap; this.r.toneMapping = THREE.NoToneMapping;
    this.cam = new THREE.PerspectiveCamera(40, W / H, .05, 6000); this.out = cv(); this.out.width = W; this.out.height = H; this.g = this.out.getContext('2d');
    const rt = (w, h, d = false, s = 0) => new THREE.WebGLRenderTarget(w, h, { depthBuffer: d, type: THREE.HalfFloatType, magFilter: THREE.LinearFilter, minFilter: THREE.LinearFilter, samples: s });
    this.rt = rt(RW, RH, true, 4); this.rt.depthTexture = new THREE.DepthTexture(RW, RH, THREE.UnsignedIntType); this.cp = rt(RW, RH); this.pkT = rt(RW, RH); this.pkT.texture.magFilter = this.pkT.texture.minFilter = THREE.NearestFilter; this.ao1 = new THREE.WebGLRenderTarget(RW >> 1, RH >> 1, { depthBuffer: false }); this.ao2 = this.ao1.clone(); this.ldr = new THREE.WebGLRenderTarget(RW, RH, { depthBuffer: false }); const qw = RW >> 2, qh = RH >> 2; this.b1 = rt(qw, qh); this.b2 = rt(qw, qh);
    const vs = 'varying vec2 v; void main(){ v = uv; gl_Position = vec4(position.xy,0.,1.); }', sm = (u, fs) => new THREE.ShaderMaterial({ uniforms: u, vertexShader: vs, fragmentShader: 'varying vec2 v; ' + fs, depthTest: false, depthWrite: false, toneMapped: false });
    const LIN = 'uniform sampler2D dT; uniform vec2 nf; float lz(vec2 u){ float z=texture2D(dT,u).r*2.-1.; return 2.*nf.x*nf.y/(nf.y+nf.x-z*(nf.y-nf.x)); }', IGN = 'float ign(vec2 p){ return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715)))); }';
    this.q = {
      ao: sm({ dT: { value: null }, nf: { value: new THREE.Vector2() }, px: { value: new THREE.Vector2(1 / RW, 1 / RH) }, tn: { value: new THREE.Vector2() } }, `${LIN} ${IGN} uniform vec2 px,tn; vec3 vp(vec2 u){ float z=lz(u); return vec3((u*2.-1.)*tn*z,-z); }
        void main(){ vec2 v0=v+px*.5; vec3 P=vp(v0); if(-P.z>90.){ gl_FragColor=vec4(1.); return; } vec3 dx1=vp(v0+vec2(px.x,0.))-P, dx2=P-vp(v0-vec2(px.x,0.)), dy1=vp(v0+vec2(0.,px.y))-P, dy2=P-vp(v0-vec2(0.,px.y)); vec3 dx=abs(dx1.z)<abs(dx2.z)?dx1:dx2, dy=abs(dy1.z)<abs(dy2.z)?dy1:dy2; vec3 N=normalize(cross(dx,dy)); if(N.z<0.) N=-N;
         float Rw=clamp(-P.z*.045,.02,.9); vec2 rs=Rw/(-P.z)/tn*.5; float a=ign(gl_FragCoord.xy)*6.2831853, o=0.; for(int i=0;i<10;i++){ float r=sqrt((float(i)+.5)/10.), t=a+float(i)*2.39996; vec3 d=vp(v0+vec2(cos(t),sin(t))*r*rs)-P; float L=length(d); o+=max(dot(d,N)/max(L,1e-4)-.12,0.)*smoothstep(Rw*2.2,Rw*.6,L); } gl_FragColor=vec4(vec3(1.-clamp(o/10.*1.9,0.,.85)),1.); }`),
      ab: sm({ m: { value: null }, dT: { value: null }, nf: { value: new THREE.Vector2() }, px: { value: new THREE.Vector2(2 / RW, 2 / RH) } }, `uniform sampler2D m; uniform vec2 px; ${LIN} void main(){ float z=lz(v+px*.25),s=0.,w=0.; for(int i=-1;i<=2;i++) for(int j=-1;j<=2;j++){ vec2 u=v+(vec2(i,j)-.5)*px; float k=exp(-abs(lz(u+px*.25)-z)/(z*.02)); s+=texture2D(m,u).r*k; w+=k; } gl_FragColor=vec4(s/max(w,1e-3)); }`),
      // one read per sample for the lens: colour with occlusion, distance in alpha, negative where it is the background (alpha 0 = moving craft)
      pk: sm({ m: { value: null }, a: { value: null }, dT: { value: null }, nf: { value: new THREE.Vector2() }, ak: { value: 1 } }, `uniform sampler2D m,a; uniform float ak; ${LIN} void main(){ vec4 c=texture2D(m,v); float z=lz(v); gl_FragColor=vec4(min(c.rgb,vec3(30.))*mix(1.,texture2D(a,v).r,ak),c.a>.55?z:-z); }`),
      // lens and shutter: occlusion, then one set of samples spread over the out of focus disc and along the camera's own movement
      ln: sm({ m: { value: null }, dT: { value: null }, nf: { value: new THREE.Vector2() }, iv: { value: new THREE.Matrix4() }, pv: { value: new THREE.Matrix4() }, mb: { value: 0 }, fo: { value: 5 }, ap: { value: 0 }, px: { value: new THREE.Vector2(1 / RW, 1 / RH) }, sd: { value: 0 } }, `uniform sampler2D m; uniform mat4 iv,pv; uniform float mb,fo,ap,sd; uniform vec2 px; ${LIN} ${IGN}
        float coc(float z){ return min(ap*abs(1./fo-1./z),13.); } 
        void main(){ vec4 c=texture2D(m,v); float d=texture2D(dT,v).r, z=lz(v), r=coc(z); c.a=step(0.,c.a); vec2 vel=vec2(0.); if(mb>0.&&c.a>.5){ vec4 w=iv*vec4(v*2.-1.,d*2.-1.,1.); vec4 q=pv*vec4(w.xyz/w.w,1.); vel=(v-(q.xy/q.w*.5+.5))*mb; float L=length(vel/px); if(L>70.) vel*=70./L; }
         float L=length(vel/px); if(r<.6&&L<1.){ gl_FragColor=vec4(c.rgb,0.); return; } float j=ign(gl_FragCoord.xy+sd*37.); vec3 s=c.rgb; float W=1.; for(int i=0;i<28;i++){ float f=(float(i)+j)/28.; float t=float(i)*2.39996+j*6.2831853; vec2 o=vec2(cos(t),sin(t))*sqrt(f)*r*px+vel*(fract(f*7.+.13)-.5); vec4 k=texture2D(m,v+o); float zz=abs(k.a); float w=1.; if(c.a>.5) w*=step(0.,k.a); if(zz<z*.97) w*=clamp(coc(zz)-r+1.6,0.,1.)*.999+.001; s+=k.rgb*w; W+=w; } gl_FragColor=vec4(s/W,clamp(max((r-.6)*.6,L*.12),0.,1.)); }`),
      br: sm({ m: { value: null } }, 'uniform sampler2D m; void main(){ vec3 c = min(texture2D(m,v).rgb, vec3(12.)); float l = max(c.r,max(c.g,c.b)); gl_FragColor = vec4(c*smoothstep(.9,2.2,l),1.); }'),
      bl: sm({ m: { value: null }, d: { value: new THREE.Vector2() } }, 'uniform sampler2D m; uniform vec2 d; void main(){ vec3 c = texture2D(m,v).rgb*.227; c += (texture2D(m,v+d*1.385).rgb+texture2D(m,v-d*1.385).rgb)*.3162; c += (texture2D(m,v+d*3.231).rgb+texture2D(m,v-d*3.231).rgb)*.0703; gl_FragColor = vec4(c,1.); }'),
      // Hable-like filmic curve fitted by Narkowicz, then display encoding
      tm: sm({ a: { value: null }, b: { value: null }, ex: { value: 1 }, bl: { value: .1 }, sat: { value: 1 }, con: { value: 1 }, vg: { value: .2 }, warm: { value: 0 }, px: { value: new THREE.Vector2(1 / RW, 1 / RH) } }, `uniform sampler2D a,b; uniform vec2 px; uniform float ex,bl,sat,con,vg,warm;
        vec3 aces(vec3 x){ x *= .72; return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.); }
        void main(){ vec4 c0=texture2D(a,v); vec3 c=c0.rgb; if(c0.a>.02){ vec3 q=c; float w=1.; for(int i=-1;i<=1;i++) for(int j=-1;j<=1;j++) if(i!=0||j!=0){ vec4 k=texture2D(a,v+vec2(i,j)*px); q+=k.rgb*k.a; w+=k.a; } c=mix(c,q/w,c0.a); } c+=texture2D(b,v).rgb*bl; float r = length((v-.5)*vec2(.5625,1.)); c *= ex*(1.-vg*smoothstep(.25,.75,r)*1.6); c *= vec3(1.+warm*.12,1.,1.-warm*.14); c = aces(c);
          c = mix(c*12.92, 1.055*pow(max(c,vec3(1e-5)),vec3(1./2.4))-.055, step(.0031308,c)); c = (c-.5)*con+.5; float l = dot(c,vec3(.2126,.7152,.0722)); c = mix(vec3(l),c,sat); gl_FragColor = vec4(c, dot(c,vec3(.299,.587,.114))); }`),
      fx: sm({ a: { value: null }, px: { value: new THREE.Vector2(1 / RW, 1 / RH) }, t: { value: 0 }, gr: { value: .02 }, fl: { value: 0 }, fc: { value: new THREE.Color() }, sh: { value: .35 } }, `uniform sampler2D a; uniform vec2 px; uniform float t,gr,fl,sh; uniform vec3 fc; float hh(vec2 p){ p = fract(p*vec2(123.34,456.21)); p += dot(p,p+45.32); return fract(p.x*p.y); }
        void main(){ vec4 M = texture2D(a,v); float nw=texture2D(a,v+px*vec2(-1,-1)).a, ne=texture2D(a,v+px*vec2(1,-1)).a, sw=texture2D(a,v+px*vec2(-1,1)).a, se=texture2D(a,v+px*vec2(1,1)).a, m=M.a;
          float mn=min(m,min(min(nw,ne),min(sw,se))), mx=max(m,max(max(nw,ne),max(sw,se))); vec3 c = M.rgb;
          if (mx-mn > max(.03,mx*.09)) { vec2 d = vec2(-((nw+ne)-(sw+se)), ((nw+sw)-(ne+se))); float rd = max((nw+ne+sw+se)*.03125,.0078); float k = 1./(min(abs(d.x),abs(d.y))+rd); d = clamp(d*k,-8.,8.)*px;
            vec3 A = .5*(texture2D(a,v+d*(1./3.-.5)).rgb+texture2D(a,v+d*(2./3.-.5)).rgb); vec4 B1=texture2D(a,v-d*.5),B2=texture2D(a,v+d*.5); vec3 B = A*.5+.25*(B1.rgb+B2.rgb); float lb = dot(B,vec3(.299,.587,.114)); c = (lb<mn||lb>mx)?A:B; }
          else { c += (c - .25*(texture2D(a,v+px*vec2(1,0)).rgb+texture2D(a,v-px*vec2(1,0)).rgb+texture2D(a,v+px*vec2(0,1)).rgb+texture2D(a,v-px*vec2(0,1)).rgb))*sh; }
          vec3 g3=fract(vec3(gl_FragCoord.xyx)*vec3(.1031,.1030,.0973)+t*7.7); g3+=dot(g3,g3.yzx+33.33); float g1=fract((g3.x+g3.y)*g3.z); c += (g1-.5)*gr*(1.3-dot(c,vec3(.33))); c = mix(c,fc,fl); gl_FragColor = vec4(clamp(c,0.,1.),1.); }`) };
    this.quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), this.q.br); this.quad.frustumCulled = false; this.qs = new THREE.Scene(); this.qs.add(this.quad); this.qc = new THREE.Camera();
  }
  begin() { Object.assign(G, DEF); this.prev = null; this.dry = false; this.look(V(6, -6, 3), V(0, 0, 1), 40); this.focus = V(); this.sr = 8; }
  look(p, t, fov = 40, roll = 0) { const c = this.cam; c.position.copy(p); c.up.set(0, 0, 1); c.lookAt(t); if (roll) c.rotateZ(roll); if (c.fov !== fov) { c.fov = fov; c.updateProjectionMatrix(); } this.tgt = t; }
  shadow(focus, r = 8) { this.focus = focus; this.sr = r; }
  project(p) { const q = p.clone().project(this.cam); return { x: (q.x + 1) / 2 * W, y: (1 - q.y) / 2 * H, ok: q.z < 1 && q.z > -1 }; }
  // pixels per metre at a point
  ppm(p) { return H / (2 * Math.tan(this.cam.fov * Math.PI / 360) * this.cam.position.distanceTo(p)); }
  render(scene, t) {
    const L = scene.sun; if (L) { const s = this.sr, f = this.focus, tex = 2 * s / L.shadow.mapSize.x, c = L.shadow.camera, D = scene.sunDir;
      Object.assign(c, { left: -s, right: s, top: s, bottom: -s, near: 1, far: 900 }); c.updateProjectionMatrix(); L.shadow.normalBias = tex * 1.2; L.shadow.bias = -.00012;
      L.target.position.set(Math.round(f.x / tex) * tex, Math.round(f.y / tex) * tex, Math.round(f.z / tex) * tex); L.position.copy(L.target.position).addScaledVector(D, 400); L.target.updateMatrixWorld(); }
    if (G.shake) { const k = G.shake, d = this.cam.position.distanceTo(this.tgt || V()); this.cam.rotateX(wob(t * 1.9, 1) * k * .01); this.cam.rotateY(wob(t * 1.7, 2) * k * .01); this.cam.rotateZ(wob(t * 1.1, 4) * k * .006); }
    this.cam.updateMatrixWorld(); if (this.dry) { this.prev = { p: this.cam.position.clone(), q: this.cam.quaternion.clone(), f: this.cam.fov, vp: this.cam.projectionMatrix.clone().multiply(this.cam.matrixWorldInverse) }; return; } scene.traverse(o => o.pre && o.pre(this.cam, t)); this.last = scene; this.r.setRenderTarget(this.rt); this.r.render(scene, this.cam); this.r.setRenderTarget(null);
  }
  post(t = 0) { if (this.dry) return;
    const r = this.r, q = this.q, pass = (m, o) => { this.quad.material = m; r.setRenderTarget(o); r.render(this.qs, this.qc); }, sh = r.shadowMap.autoUpdate;
    const cm = this.cam, nf = [cm.near, cm.far], dT = this.rt.depthTexture, tn = Math.tan(cm.fov * Math.PI / 360); const A = q.ao.uniforms; A.dT.value = dT; A.nf.value.set(...nf); A.tn.value.set(tn * W / H, tn); if (G.ao) { pass(q.ao, this.ao1); const B = q.ab.uniforms; B.m.value = this.ao1.texture; B.dT.value = dT; B.nf.value.set(...nf); pass(q.ab, this.ao2); }
    const l = q.ln.uniforms, pv = this.prev; { const K = q.pk.uniforms; K.m.value = this.rt.texture; K.a.value = this.ao2.texture; K.ak.value = G.ao; K.dT.value = dT; K.nf.value.set(...nf); pass(q.pk, this.pkT); } l.m.value = this.pkT.texture; l.dT.value = dT; l.nf.value.set(...nf); l.sd.value = (t * 30) % 64 | 0; const fd = G.focusD || (this.tgt ? cm.position.distanceTo(this.tgt) : 5); l.fo.value = fd; l.ap.value = G.dof * .0085 / (cm.fov * Math.PI / 180) * RH; const ok = pv && pv.p.distanceTo(cm.position) < 2 && pv.q.angleTo(cm.quaternion) < .1 && Math.abs(pv.f - cm.fov) < 2; l.mb.value = ok ? G.mb : 0; if (ok) { l.iv.value.copy(cm.projectionMatrix).multiply(cm.matrixWorldInverse).invert(); l.pv.value.copy(pv.vp); } pass(q.ln, this.cp);
    G.propZ.value = this.pkT.texture; G.propS.value.set(this.pkT.width, this.pkT.height); if (this.last) { r.autoClear = false; r.shadowMap.autoUpdate = false; cm.layers.set(1); r.setRenderTarget(this.cp); r.render(this.last, cm); cm.layers.set(0); r.shadowMap.autoUpdate = sh; r.autoClear = true; }
    q.br.uniforms.m.value = this.cp.texture; pass(q.br, this.b1); for (const w of [1, 2.6]) { q.bl.uniforms.m.value = this.b1.texture; q.bl.uniforms.d.value.set(w / this.b1.width, 0); pass(q.bl, this.b2); q.bl.uniforms.m.value = this.b2.texture; q.bl.uniforms.d.value.set(0, w / this.b1.height); pass(q.bl, this.b1); }
    const u = q.tm.uniforms; u.a.value = this.cp.texture; u.b.value = this.b1.texture; u.ex.value = G.exposure; u.bl.value = G.bloom; u.sat.value = G.sat; u.con.value = G.contrast; u.vg.value = G.vignette; u.warm.value = G.warm; pass(q.tm, this.ldr);
    const f = q.fx.uniforms; f.a.value = this.ldr.texture; f.t.value = (t * 7.31) % 1; f.gr.value = G.grain; f.fl.value = clamp(Math.max(G.flash, G.fade)); f.fc.value.set(G.fade > G.flash ? '#05070a' : G.flashCol).convertLinearToSRGB(); pass(q.fx, null);
    const g = this.g; g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1; g.globalCompositeOperation = 'source-over'; g.filter = 'none'; g.imageSmoothingEnabled = true; g.imageSmoothingQuality = 'high'; g.drawImage(r.domElement, 0, 0, W, H);
  }
}
