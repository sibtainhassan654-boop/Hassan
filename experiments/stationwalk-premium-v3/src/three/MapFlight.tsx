import React, {useLayoutEffect, useMemo} from 'react';
import * as THREE from 'three';
import {ThreeCanvas} from '@remotion/three';
import {useThree} from '@react-three/fiber';
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from 'remotion';
import {areas, buildings, City, ribbon, smooth} from './city';
import {ease, path} from './path';
import {c, font} from '../theme';

/** Everything that changes from city to city. */
export type Flight = {camera: number[][]; route: number[][]; width: number[][]; highlight: {x: number; y: number; rx: number; ry: number; deg: number; from: number; to: number; rest: number; restFrom: number}; destination: {name: string; at: number[]; height: number}; labels: {name: string; at: number[]; height: number; from: number; to: number}[]; uplight: number[]; seconds: number};
const col = (h: string) => new THREE.Color(h), FOG = col('#1a2942');
const noise = `float hh(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}`;

function cityMaterial(u: Record<string, {value: unknown}>) {
  const m = new THREE.MeshLambertMaterial({color: '#ffffff'});
  m.onBeforeCompile = s => { Object.assign(s.uniforms, u);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 aWall; attribute float aHi; varying vec4 vW; varying float vHi;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvW=aWall; vHi=aHi;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec4 vW; varying float vHi; uniform float uHi; uniform float uNear; ${noise}`)
      .replace('#include <color_fragment>', `
        vec3 wallC=mix(vec3(.15,.18,.235),vec3(.22,.245,.295),vW.z), roofC=mix(vec3(.115,.14,.19),vec3(.175,.195,.24),fract(vW.z*7.3));
        diffuseColor.rgb=mix(roofC,wallC,vW.w)*1.55;
        float contact=vW.w>.5?mix(.35,1.,smoothstep(0.,9.,vW.y)):1.; diffuseColor.rgb*=contact;
        diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.95,.62,.24)*(vW.w>.5?.75*contact+.2:.62),vHi*uHi);
        // stone courses and tile rows appear only close to the camera
        float d=length(vViewPosition), close=1.-smoothstep(25.,120.,d);
        if(vW.w>.5&&close>0.){vec2 q=vec2(vW.x/.9,vW.y/.42); q.x+=mod(floor(q.y),2.)*.5; vec2 f=fract(q); float line=smoothstep(.0,.05,f.x)*smoothstep(.0,.1,f.y); diffuseColor.rgb*=mix(1.,(.62+.38*line)*(.72+.5*hh(floor(q))),close);}
        if(vW.w<.5&&close>0.){diffuseColor.rgb*=mix(1.,.75+.25*smoothstep(.1,.5,abs(fract(vW.y/.28)-.5)),close);}`)
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
        if(vW.w>.5&&vW.z>0.){ vec2 g=vec2(vW.x/2.7,(vW.y-.9)/3.1), id=floor(g), f=fract(g); float r=hh(id+floor(vW.z*917.)); 
          float e=.02+.0009*d; float win=smoothstep(.30-e,.30+e,f.x)*smoothstep(.70+e,.70-e,f.x)*smoothstep(.22-e,.22+e,f.y)*smoothstep(.72+e,.72-e,f.y);
          float bars=1.-close*.8*step(abs(f.x-.5),.018); float lit=step(.66,r)*(.35+.65*hh(id*1.7+3.)); float keep=step(.5,id.y+1.);
          totalEmissiveRadiance+=win*bars*keep*lit*vec3(1.,.62,.24)*mix(.95,.6,close)*(1.-.55*vHi*uHi); diffuseColor.rgb*=1.-.55*win*keep*(1.-lit); }
        totalEmissiveRadiance+=vHi*uHi*vec3(.30,.16,.045)*(vW.w>.5?.6:1.);`); };
  return m;
}
/** Small paving stones that appear only near the camera. */
function paving(m: THREE.MeshLambertMaterial) { m.onBeforeCompile = s => { s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vG;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvG=position.xz;');
  s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec2 vG; ${noise}`).replace('#include <color_fragment>', `float d=length(vViewPosition), k=1.-smoothstep(8.,60.,d); vec2 q=vG/vec2(.24,.2); q.x+=mod(floor(q.y),2.)*.5; vec2 f=fract(q); float l=smoothstep(0.,.16,f.x)*smoothstep(0.,.16,f.y); diffuseColor.rgb*=mix(1.,(.5+.5*l)*(.7+.7*hh(floor(q))),k);`); }; return m; }
const glow = (u: Record<string, {value: unknown}>, wide: number, alpha: number, soft: boolean, depth: boolean) => new THREE.ShaderMaterial({transparent: true, depthWrite: false, depthTest: depth, blending: soft ? THREE.CustomBlending : THREE.NormalBlending, blendEquation: soft ? THREE.MaxEquation : THREE.AddEquation, blendSrc: soft ? THREE.OneFactor : THREE.SrcAlphaFactor, blendDst: soft ? THREE.OneFactor : THREE.OneMinusSrcAlphaFactor, side: THREE.DoubleSide, uniforms: {...u, uWide: {value: wide}, uA: {value: alpha}},
  vertexShader: 'attribute vec3 aSide; attribute float aLen; varying float vS,vL; uniform float uW,uWide; void main(){vS=aSide.z; vL=aLen; vec3 p=position; p.xz+=aSide.xy*uW*uWide; gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.);}',
  fragmentShader: `varying float vS,vL; uniform float uP,uA; void main(){ if(vL>uP) discard; float e=${soft ? 'pow(1.-abs(vS),2.2)' : 'smoothstep(1.,.72,abs(vS))'}; float hot=exp(-(uP-vL)/70.); vec3 k=mix(vec3(.957,.70,.28),vec3(1.,.93,.74),hot); gl_FragColor=${soft ? 'vec4(k*e*uA*1.3,1.)' : 'vec4(k*(1.+hot*.5),e*uA)'}; }`});

const Scene: React.FC<{city: City; f: Flight; t: number}> = ({city, f, t}) => {
  const {scene, camera, gl} = useThree();
  const u = useMemo(() => ({uP: {value: 0}, uW: {value: 1}, uHi: {value: 0}, uNear: {value: 0}, uT: {value: 0}}), []);
  const route = useMemo(() => smooth(city.route), [city]);
  const o = useMemo(() => {
    const h = f.highlight, a = h.deg * Math.PI / 180, inside = (x: number, y: number) => { const p = x - h.x, q = y - h.y, X = p * Math.cos(a) + q * Math.sin(a), Y = -p * Math.sin(a) + q * Math.cos(a); return (X / h.rx) ** 2 + (Y / h.ry) ** 2 < 1; };
    const g = new THREE.Group(), add = (geo: THREE.BufferGeometry, m: THREE.Material, order = 0) => { const x = new THREE.Mesh(geo, m); x.renderOrder = order; x.frustumCulled = false; g.add(x); return x; };
    const b = add(buildings(city, inside), cityMaterial(u)); b.castShadow = b.receiveShadow = true;
    const ground = add(new THREE.PlaneGeometry(9000, 9000).rotateX(-Math.PI / 2), paving(new THREE.MeshLambertMaterial({color: '#1f2c44'}))); ground.position.y = -0.3; ground.receiveShadow = true;
    const G = add(areas(city.green, 0.02), new THREE.MeshLambertMaterial({color: '#1d3a40', polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -4})); G.receiveShadow = true;
    const water = new THREE.ShaderMaterial({polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -8, uniforms: {uT: u.uT}, vertexShader: 'varying vec3 w; varying float d; void main(){w=position; vec4 q=modelViewMatrix*vec4(position,1.); d=-q.z; gl_Position=projectionMatrix*q;}',
      fragmentShader: `varying vec3 w; varying float d; uniform float uT; void main(){ float far=exp(-d*.004); float r=far*sin(w.x*.35+uT*1.3+sin(w.z*.22))*sin(w.z*.5-uT*.9+sin(w.x*.15)); vec3 k=mix(vec3(.016,.05,.115),vec3(.045,.10,.19),.45+.5*r); k+=vec3(.55,.36,.14)*pow(max(r,0.),14.)*.7; float fg=1.-exp(-pow(d*.00062,2.)); gl_FragColor=vec4(mix(k,vec3(${FOG.r},${FOG.g},${FOG.b}),fg),1.); \n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n }`});
    add(areas(city.water, 0.05), water);
    const road = paving(new THREE.MeshLambertMaterial({color: '#46587a', side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -12}));
    const rg = ribbon(city.roads.filter(r => r.c !== 'rail').map(r => ({l: r.l, w: r.w})), 0.08), p = rg.attributes.position, sd = rg.attributes.aSide, nn = new Float32Array(p.count * 3); for (let i = 0; i < p.count; i++) { p.setXYZ(i, p.getX(i) + sd.getX(i), p.getY(i), p.getZ(i) + sd.getY(i)); nn[i * 3 + 1] = 1; } rg.setAttribute('normal', new THREE.BufferAttribute(nn, 3));
    add(rg, road).receiveShadow = true;
    const line = ribbon([{l: route.points, w: 1}], 0.9);
    add(line, glow(u, 7, 0.34, true, false), 5); add(line, glow(u, 1, 0.30, false, false), 6); add(line, glow(u, 1, 1, false, true), 7);
    // pulse on the ground round the destination
    const d = f.destination.at, ring = add(new THREE.PlaneGeometry(520, 520).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: {uT: u.uT, uHi: u.uHi}, vertexShader: 'varying vec2 v; void main(){v=uv*2.-1.; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
      fragmentShader: 'varying vec2 v; uniform float uT,uHi; void main(){float r=length(v), p=fract(uT*.55), a=smoothstep(.05,0.,abs(r-p))*(1.-p)+.35*exp(-r*r*9.); gl_FragColor=vec4(.957,.66,.26,a*uHi*.6);}'}), 4); ring.position.set(d[0], 1.2, -d[1]);
    // sky
    const sky = add(new THREE.SphereGeometry(4200, 32, 24), new THREE.ShaderMaterial({side: THREE.BackSide, depthWrite: false, fog: false, vertexShader: 'varying vec3 v; void main(){v=normalize(position); gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
      fragmentShader: `varying vec3 v; ${noise} void main(){ float h=max(v.y,0.); vec3 k=mix(vec3(${FOG.r},${FOG.g},${FOG.b}),vec3(.0055,.012,.032),smoothstep(0.,.55,h)); k+=vec3(.42,.21,.065)*smoothstep(0.,.05,h)*exp(-h*7.)*pow(max(dot(normalize(v.xz),normalize(vec2(-1.,-.25))),0.),2.)*.55; vec2 q=vec2(atan(v.z,v.x)*150.,v.y*150.), c=floor(q); float s=step(.9965,hh(c))*smoothstep(.45,.1,length(fract(q)-.5))*smoothstep(.12,.4,h); k+=vec3(.8,.85,1.)*s*.7; gl_FragColor=vec4(k,1.);\n#include <colorspace_fragment>\n }`}), -10); sky.name = 'sky';
    const moon = new THREE.DirectionalLight('#c3d3f2', 2.2); moon.position.set(-900, 900, 500); moon.castShadow = true; moon.shadow.mapSize.set(4096, 4096); const k = moon.shadow.camera; k.left = k.bottom = -1100; k.right = k.top = 1100; k.near = 10; k.far = 3200; moon.shadow.bias = -0.0008; moon.shadow.normalBias = 0.6; moon.target.position.set(0, 0, -50);
    const warm = new THREE.DirectionalLight('#ffb468', 0.55); warm.position.set(-1000, 260, 200);
    const head = new THREE.PointLight('#ffb54d', 0, 260, 1.4); head.name = 'head'; const near = new THREE.PointLight('#ffb866', 0, 130, 1.45); near.name = 'near'; near.position.set(f.uplight[0], f.uplight[2], -f.uplight[1]);
    g.add(moon, moon.target, warm, new THREE.HemisphereLight('#8295b8', '#1a2233', 1.35), head, near);
    // glow of the walking head
    const cv = document.createElement('canvas'); cv.width = cv.height = 128; const x = cv.getContext('2d')!, r = x.createRadialGradient(64, 64, 0, 64, 64, 64); r.addColorStop(0, 'rgba(255,244,214,1)'); r.addColorStop(0.16, 'rgba(255,214,130,.9)'); r.addColorStop(0.4, 'rgba(244,170,70,.28)'); r.addColorStop(1, 'rgba(244,160,60,0)'); x.fillStyle = r; x.fillRect(0, 0, 128, 128);
    const sp = new THREE.Sprite(new THREE.SpriteMaterial({map: new THREE.CanvasTexture(cv), blending: THREE.AdditiveBlending, depthTest: false, depthWrite: false, transparent: true})); sp.name = 'spark'; sp.renderOrder = 9; g.add(sp); return g;
  }, [city, f, u, route]);
  const cam = useMemo(() => path(f.camera), [f]), prog = useMemo(() => path(f.route), [f]), wid = useMemo(() => path(f.width), [f]);
  useLayoutEffect(() => { gl.shadowMap.enabled = true; gl.shadowMap.type = THREE.PCFShadowMap; gl.shadowMap.autoUpdate = false; gl.shadowMap.needsUpdate = true; gl.toneMapping = THREE.ACESFilmicToneMapping; gl.toneMappingExposure = 1.15; scene.fog = new THREE.FogExp2(FOG, 0.00062); }, [gl, scene]);
  const p = cam(t), q = Math.min(1, Math.max(0, prog(t)[0])), i = Math.min(route.points.length - 1, Math.round(q * (route.points.length - 1))), h = route.points[i], w = wid(t)[0];
  u.uP.value = q * route.length; u.uW.value = w; u.uT.value = t; const hi = ease(t, f.highlight.from, f.highlight.to), calm = ease(t, f.highlight.restFrom, f.highlight.restFrom + 0.9); u.uHi.value = hi * (1 - (1 - f.highlight.rest) * calm);
  const P = camera as THREE.PerspectiveCamera; P.position.set(p[0], p[2], -p[1]); P.up.set(0, 1, 0); P.fov = p[6]; P.near = Math.max(0.3, p[2] / 60); P.far = 9000; P.lookAt(p[3], p[5], -p[4]); P.updateProjectionMatrix(); P.updateMatrixWorld();
  const L = o.getObjectByName('head') as THREE.PointLight, s = o.getObjectByName('spark') as THREE.Sprite; L.position.set(h[0], 12, -h[1]); L.intensity = 2600 * (1 - ease(t, 5, 5.8)); s.position.set(h[0], 3, -h[1]); s.scale.setScalar(w * 9); (s.material as THREE.SpriteMaterial).opacity = 1 - ease(t, 4.9, 5.5);
  (o.getObjectByName('near') as THREE.PointLight).intensity = 420 * hi + 800 * calm; o.getObjectByName('sky')!.position.copy(P.position);
  return <primitive object={o} />;
};
/** Where a point of the map is on the screen; null when it is behind the camera. */
export function project(f: Flight, t: number, x: number, y: number, h: number, w: number, hgt: number) {
  const p = path(f.camera)(t), k = new THREE.PerspectiveCamera(p[6], w / hgt, 0.3, 9000); k.position.set(p[0], p[2], -p[1]); k.lookAt(p[3], p[5], -p[4]); k.updateMatrixWorld(); const v = new THREE.Vector3(x, h, -y).project(k); return v.z > 1 ? null : {x: (v.x + 1) / 2 * w, y: (1 - v.y) / 2 * hgt};
}
const Pin: React.FC<{x: number; y: number; name: string; o: number; big?: boolean}> = ({x, y, name, o, big}) => <div style={{position: 'absolute', left: x, top: y, opacity: o, transform: 'translate(-50%,-100%)', textAlign: 'center', fontFamily: font.body, whiteSpace: 'nowrap'}}>
  <div style={{fontFamily: big ? font.display : font.body, fontWeight: 650, fontSize: big ? 62 : 32, color: big ? c.gold : c.white, textShadow: '0 2px 18px #050a14, 0 0 6px #050a14'}}>{name}</div>
  <div style={{width: 3, height: big ? 96 : 54, margin: '10px auto 0', background: `linear-gradient(${c.gold}, ${c.gold}00)`}} /></div>;
export const MapFlight: React.FC<{city: City; flight: Flight; overlay?: boolean}> = ({city, flight, overlay = true}) => {
  const frame = useCurrentFrame(), {width, height, fps} = useVideoConfig(), t = frame / fps, f = flight;
  return <AbsoluteFill style={{background: c.navy}}>
    <ThreeCanvas width={width} height={height} gl={{antialias: true, powerPreference: 'high-performance'}} dpr={window.devicePixelRatio} camera={{fov: 45, near: 1, far: 9000}}><Scene city={city} f={f} t={t} /></ThreeCanvas>
    {overlay && f.labels.map(l => { const p = project(f, t, l.at[0], l.at[1], l.height, width, height), o = ease(t, l.from, l.from + 0.4) * (1 - ease(t, l.to - 0.35, l.to)) * (p ? ease(p.x / width, 0.1, 0.2) * (1 - ease(p.x / width, 0.8, 0.9)) : 0); return p && o > 0.01 ? <Pin key={l.name} {...p} name={l.name} o={o} big={l.name === f.destination.name} /> : null; })}
  </AbsoluteFill>;
};
