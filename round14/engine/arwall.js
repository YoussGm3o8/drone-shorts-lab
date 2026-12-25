// see-through fence walls drawn after the lens pass: a cylinder with a 5 m grid that lights up around one point
import * as THREE from 'three'; import { G } from './core.js';
export function arwall({ r = 40, z0 = 5, z1 = 60, col = '#ff7a2a' } = {}) {
  const u = { c: { value: new THREE.Color(col) }, at: { value: new THREE.Vector3() }, rad: { value: 9 }, all: { value: 0 }, hit: { value: 0 }, wave: { value: 0 }, k: { value: 1 }, R: { value: r }, z0: { value: z0 }, z1: { value: z1 }, dz: G.propZ, ds: G.propS };
  const m = fl => new THREE.ShaderMaterial({ transparent: true, depthWrite: false, depthTest: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor, uniforms: u, defines: { FL: fl }, vertexShader: 'varying vec3 w; void main(){ vec4 q=modelMatrix*vec4(position,1.); w=q.xyz; gl_Position=projectionMatrix*viewMatrix*q; }',
    fragmentShader: `varying vec3 w; uniform vec3 c,at; uniform float rad,all,hit,wave,k,R,z0,z1; uniform sampler2D dz; uniform vec2 ds; float ln(float x,float px){ float f=abs(fract(x-.5)-.5); return smoothstep(px*1.6,px*.5,f); }
      void main(){ if(1./gl_FragCoord.w>abs(texture2D(dz,gl_FragCoord.xy/ds).a)*1.001) discard; vec2 g; 
      #if FL==1
        if(length(w.xy)>R) discard; g=w.xy/5.; float edge=smoothstep(.35,.1,abs(length(w.xy)-R));
      #else
        g=vec2(atan(w.y,w.x)*48./6.2831853,(w.z-z0)/5.); float edge=smoothstep(.3,.08,min(abs(w.z-z0),abs(w.z-z1)));
      #endif
        vec2 fw=vec2(length(vec2(dFdx(g.x),dFdy(g.x))),length(vec2(dFdx(g.y),dFdy(g.y)))); if(fw.x>.5) fw.x=.01; float L=max(ln(g.x,max(fw.x,.005)),ln(g.y,max(fw.y,.005)))*smoothstep(.45,.12,max(fw.x,fw.y)); vec2 g5=g*5., f5=fw*5.; L=max(L,.55*(1.-all)*max(ln(g5.x,max(f5.x,.011)),ln(g5.y,max(f5.y,.011)))*smoothstep(.4,.08,max(f5.x,f5.y))); float d=distance(w,at), near=exp(-d*d/(rad*rad)), ring=exp(-pow((d-wave)/.8,2.))*hit*exp(-d*.07);
        float a=near*(.045+.85*L)+all*(.008+.42*L+.8*edge)+ring*(.14+.7*L)+hit*near*.10; gl_FragColor=vec4(c*(1.1+1.8*hit*near+ring),clamp(a*k,0.,.92)); }` });
  const g = new THREE.Group(), a = new THREE.Mesh(new THREE.CylinderGeometry(r, r, z1 - z0, 160, 1, true).rotateX(Math.PI / 2).translate(0, 0, (z0 + z1) / 2), m(0)), b = new THREE.Mesh(new THREE.CircleGeometry(r, 96).translate(0, 0, z0), m(1)); for (const o of [a, b]) { o.layers.set(1); o.renderOrder = 9; o.frustumCulled = false; g.add(o); } g.u = u; g.floor = b; g.wall = a; return g; }
