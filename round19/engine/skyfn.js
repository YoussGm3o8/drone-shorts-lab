// Sky colours and presets shared by the scene and the baker. K.sun points at the sun.
export const SKY = {
  day: { sun: [-.45, -.55, .62], zen: '#2a62ab', mid: '#7ea6cc', hor: '#c9dae6', gnd: '#706c58', hs: '#a9b8c4', sunC: '#fff1da', cov: .47, thick: 1, sunI: 3.6, hemiI: .42, envI: .55, fog: '#b9cddc', fogD: .00030 },
  gold: { sun: [-.75, .45, .30], zen: '#34588f', mid: '#8fa9c4', hor: '#eccfa8', sunC: '#ffcd90', cov: .50, thick: 1, sunI: 3.5, hemiI: .40, envI: .55, fog: '#dcc7ab', fogD: .00042 },
  over: { sun: [.35, -.5, .75], zen: '#8794a2', mid: '#a5b1bd', hor: '#c8d0d6', sunC: '#fffaf2', cov: .86, thick: 1.6, sunI: 1.5, hemiI: .85, envI: .7, fog: '#b9c3ca', fogD: .0006 },
  dusk: { sun: [-.8, .5, .09], zen: '#101c3c', mid: '#3a4d7c', hor: '#e08a55', sunC: '#ff9a58', cov: .48, thick: 1, sunI: 1.0, hemiI: .42, envI: .5, fog: '#5d5a78', fogD: .0005 },
  night: { sun: [-.4, .5, .5], zen: '#04070f', mid: '#0a1326', hor: '#1b2a44', sunC: '#46587f', cov: .19, thick: .7, sunI: 3.2, hemiI: 1.0, envI: .25, fog: '#111b2e', fogD: .0005, stars: 1 },
};
// dir -> row of the baked cloud picture: more rows near the horizon. el in radians
export const MAP = `const float PI=3.14159265; float rowOf(float el){ return pow(clamp(el/(PI*.5),0.,1.),.625); } float elOf(float v){ return PI*.5*pow(v,1.6); }`;
export const GRAD = `uniform vec3 s,z,m,h,sc; vec3 grad(vec3 d){ float e=max(d.z,0.); vec3 c=mix(h,m,smoothstep(0.,.24,e)); c=mix(c,z,smoothstep(.10,.80,e)); float sd=max(dot(d,s),0.); c+=sc*(pow(sd,5.)*.07+pow(sd,28.)*.16+pow(sd,220.)*.35); return c; }`;
