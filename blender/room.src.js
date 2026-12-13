/* Lipatech — the server room (chapter A) rendered live with three.js.
   Scene, materials and camera path exported from blender/A_leds_on.blend (see blender/a_export_rt.py). */
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { HDRLoader } from 'three/examples/jsm/loaders/HDRLoader.js';
import { RectAreaLightUniformsLib } from 'three/examples/jsm/lights/RectAreaLightUniformsLib.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';

const Q = { exp: 1.45, env: 0.6, strip: 55.0, up: 60.0, fill: 0.12, bloom: 0.1, led: 1.0 };
let R, scene, cam, meta, W = 2, H = 2, pr = 1, mob = false, ready = false, rtS, rtD, mips = [], quad, mats = {}, uTime = { value: 0 }, ledMats = [];
const v3 = new THREE.Vector3(), q0 = new THREE.Quaternion(), q1 = new THREE.Quaternion(), m4 = new THREE.Matrix4(), p0 = new THREE.Vector3(), p1 = new THREE.Vector3(), sc = new THREE.Vector3();

/* ---------- materials recreated from the Blender node trees ---------- */
function perf(m, colA, colB, S) {
  m.onBeforeCompile = s => {
    s.uniforms.uA = { value: new THREE.Color(...colA) }; s.uniforms.uB = { value: new THREE.Color(...colB) };
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vLoc;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvLoc=position;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
varying vec3 vLoc;uniform vec3 uA,uB;
float holeF(){vec2 p=vec2(vLoc.x,vLoc.y)*${S.toFixed(1)};float row=floor(p.y);p.x+=mod(row,2.)*.5;
  float d=length(fract(p)-.5),w=max(fwidth(p.x),fwidth(p.y));
  float h=1.-smoothstep(.34-w*.7,.34+w*.7,d);return mix(h,.363,smoothstep(.25,.9,w));}`)
      .replace('#include <color_fragment>', '#include <color_fragment>\nfloat hf=holeF();diffuseColor.rgb=mix(uA,uB,hf);')
      .replace('#include <metalnessmap_fragment>', '#include <metalnessmap_fragment>\nmetalnessFactor=.85-.85*hf;')
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor=.35+.65*hf;');
  };
  m.customProgramCacheKey = () => 'perf' + S;
}
function floorMat(m) {
  m.onBeforeCompile = s => {
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vLoc;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvLoc=position;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
varying vec3 vLoc;
float fh(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float fn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(fh(i),fh(i+vec2(1,0)),f.x),mix(fh(i+vec2(0,1)),fh(i+1.),f.x),f.y);}`)
      .replace('#include <color_fragment>', `#include <color_fragment>
vec2 tp=vec2(vLoc.x,-vLoc.z)/.6;vec2 g=abs(fract(tp)-.5)*2.;vec2 dd=1.-g;   /* distance to the tile edge, in tile units*2 */
float w=max(fwidth(tp.x),fwidth(tp.y))*2.;
float gr=max(1.-smoothstep(.016-w,.016+w,dd.x),1.-smoothstep(.016-w,.016+w,dd.y));gr=mix(gr,.032,smoothstep(.3,1.,w*8.));
diffuseColor.rgb=mix(vec3(.11,.115,.12)*.55,vec3(.01),gr);
vec2 np=vec2(vLoc.x,-vLoc.z)*3.;float nz=fn(np)*.5+fn(np*2.1)*.3+fn(np*4.3)*.2;`)
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor=mix(.13,.24,nz)+gr*.3;');
  };
  m.customProgramCacheKey = () => 'floor';
}
/* LEDs: per-LED random (exported per island as _rnd) + per instance hash -> activity / status blink */
function ledMat(m, col) {
  m.emissive = new THREE.Color(...col); m.emissiveIntensity = 1; m.color = new THREE.Color(0, 0, 0); m.roughness = .3; m.metalness = 0;
  m.onBeforeCompile = s => {
    s.uniforms.uTime = uTime;
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute float aRnd;varying float vSeed;')
      .replace('#include <begin_vertex>', `#include <begin_vertex>
#ifdef USE_INSTANCING
vec3 ipos=(modelMatrix*instanceMatrix*vec4(0,0,0,1)).xyz;
#else
vec3 ipos=(modelMatrix*vec4(0,0,0,1)).xyz;
#endif
vSeed=fract(aRnd*182.+fract(sin(dot(ipos,vec3(12.9898,78.233,37.719)))*43758.5453)*57.);`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
uniform float uTime;varying float vSeed;
float lh(float x){return fract(sin(x*91.345)*47453.1);}
float ln(float x){float i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(lh(i),lh(i+1.),f);}`)
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
float k=vSeed;float on;
if(k<.22)on=step(.45,ln(uTime*(9.+k*30.)+k*311.))*step(.2,ln(uTime*23.+k*97.));      /* disk / link activity */
else if(k<.32)on=step(.55,ln(uTime*.9+k*50.));                                     /* slow status */
else on=step(.18,ln(uTime*(.6+k*1.4)+k*731.));                                     /* mostly on, rare blink */
totalEmissiveRadiance*=mix(1.08,19.,on);`);
  };
  m.customProgramCacheKey = () => 'led';
  ledMats.push(m);
}

/* walls, floor, ceiling: diffuse light baked in Cycles (direct + bounce, with the racks' shadows), specular stays live */
const LMK = { floor: 1.1, ceil: .5, wall: 2.0 }, LMF = { floor: 'lm_floor.png', ceil: 'lm_ceiling.png', wall: 'lm_endwall.png' };
let lmTex = {};
function lightmapped(m, key) {
  const prev = m.onBeforeCompile, prevKey = m.customProgramCacheKey && m.customProgramCacheKey();
  m.onBeforeCompile = (s, r) => {
    prev && prev.call(m, s, r);
    s.uniforms.uLm = { value: lmTex[key] }; s.uniforms.uLmK = { value: LMK[key] };
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec2 aLm;varying vec2 vLm;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvLm=aLm;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform sampler2D uLm;uniform float uLmK;varying vec2 vLm;')
      .replace('#include <lights_fragment_end>', '#include <lights_fragment_end>\nreflectedLight.directDiffuse=vec3(0);reflectedLight.indirectDiffuse=diffuseColor.rgb*texture2D(uLm,vLm).rgb*uLmK;');
  };
  m.customProgramCacheKey = () => 'lm' + key + (prevKey || '');
  m.userData.lm = key;
}
function fixMaterials(root) {
  const seen = new Set();
  root.traverse(o => {
    if (!o.isMesh) return;
    for (const m of (Array.isArray(o.material) ? o.material : [o.material])) {
      if (seen.has(m)) continue; seen.add(m);
      const n = m.name || '';
      if (m.transmission) { m.transmission = 0; m.roughness = Math.max(.3, m.roughness) }
      if (n === 'perf_mesh') perf(m, [.05, .052, .058], [.004, .004, .005], 230);
      else if (n === 'perf_silver') perf(m, [.55, .56, .58], [.004, .004, .005], 260);
      else if (n === 'floor') { m.metalness = 0; m.specularIntensity = .6; floorMat(m); lightmapped(m, 'floor') }
      else if (n === 'ceil' || n === 'wall') lightmapped(m, n);
      else if (n === 'chassis') m.roughness = .32;
      else if (n.startsWith('zirconia') || n === 'cladding_a' || n === 'epoxy_a') { m.envMapIntensity = .2; if (n.startsWith('zirconia')) m.color.multiplyScalar(n === 'zirconia_tip_a' ? .15 : .3) }
      else if (n === 'powder_black') m.roughness = .55;
      else if (n.startsWith('cord')) m.roughness = .45;
      else if (n.startsWith('led_')) ledMat(m, meta.emis[n][0]);
      else if (meta.emis[n] && !n.startsWith('led_')) { const [c, k] = meta.emis[n]; m.color = new THREE.Color(0, 0, 0); m.emissive = new THREE.Color(c[0], c[1], c[2]); m.emissiveIntensity = k; m.roughness = 1; m.metalness = 0 }
    }
  });
}

/* static batching: every node that shares geometry+material becomes one InstancedMesh */
function instance(root) {
  root.updateMatrixWorld(true);
  const groups = new Map();
  root.traverse(o => {
    if (!o.isMesh) return;
    const key = o.geometry.uuid + '|' + (Array.isArray(o.material) ? o.material.map(x => x.uuid).join(',') : o.material.uuid);
    let g = groups.get(key); if (!g) { g = { geo: o.geometry, mat: o.material, ms: [] }; groups.set(key, g) }
    if (o.isInstancedMesh) { for (let i = 0; i < o.count; i++) { o.getMatrixAt(i, m4); g.ms.push(o.matrixWorld.clone().multiply(m4)) } }
    else g.ms.push(o.matrixWorld.clone());
  });
  const out = new THREE.Group(); let draws = 0, inst = 0;
  for (const g of groups.values()) {
    if (g.geo.attributes.uv1) g.geo.setAttribute('aLm', g.geo.attributes.uv1);
    if (g.geo.attributes._rnd) g.geo.setAttribute('aRnd', g.geo.attributes._rnd);
    else if ((Array.isArray(g.mat) ? g.mat : [g.mat]).some(m => ledMats.includes(m))) g.geo.setAttribute('aRnd', new THREE.Float32BufferAttribute(new Float32Array(g.geo.attributes.position.count).fill(.5), 1));
    let mesh;
    if (g.ms.length === 1) { mesh = new THREE.Mesh(g.geo, g.mat); mesh.matrixAutoUpdate = false; mesh.matrix.copy(g.ms[0]); mesh.matrixWorldNeedsUpdate = true }
    else { mesh = new THREE.InstancedMesh(g.geo, g.mat, g.ms.length); g.ms.forEach((m, i) => mesh.setMatrixAt(i, m)); mesh.computeBoundingSphere() }
    out.add(mesh); draws++; inst += g.ms.length;
  }
  return { out, draws, inst };
}

function lights() {
  RectAreaLightUniformsLib.init();
  const strip = [[0, -.4, 10.4], [-1.6, .4, 11.2], [1.6, .4, 11.2]];
  const ax = new THREE.Vector3(1, 0, 0), qd = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(ax, new THREE.Vector3(0, 0, -1), new THREE.Vector3(0, 1, 0))),
    qu = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(ax, new THREE.Vector3(0, 0, 1), new THREE.Vector3(0, -1, 0)));
  for (const [x, y0, y1] of strip) {
    const L = new THREE.RectAreaLight(new THREE.Color(.85, .92, 1), Q.strip, .05, y1 - y0);   /* emits along local -Z: down */
    L.position.set(x, 3.03, -(y0 + y1) / 2); L.quaternion.copy(qd); scene.add(L); L.userData.k = 'strip';
    if (mob) continue;
    const U = new THREE.RectAreaLight(new THREE.Color(.85, .92, 1), Q.up, .05, y1 - y0);      /* the tubes also light the ceiling */
    U.position.set(x, 3.062, -(y0 + y1) / 2); U.quaternion.copy(qu); scene.add(U); U.userData.k = 'up';
  }
  for (const l of meta.lights) {
    if (l.type !== 'AREA') continue;
    const area = l.size[0] * l.size[0];   /* SQUARE */
    const L = new THREE.RectAreaLight(new THREE.Color(...l.color), l.energy / (area * Math.PI) * Q.fill, l.size[0], l.size[0]);
    m4.fromArray(l.m); m4.decompose(p0, q0, sc); L.position.copy(p0); L.quaternion.copy(q0); scene.add(L); L.userData.k = 'fill';
  }
}

/* ---------- post: DOF (physical CoC from the Blender camera) + bloom + AgX ---------- */
const VQ = `varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position.xy,0,1);}`;
function sm(fs, u) { return new THREE.ShaderMaterial({ vertexShader: VQ, fragmentShader: fs, uniforms: u, depthTest: false, depthWrite: false }) }
function buildPost() {
  quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2));
  quad.frustumCulled = false;
  mats.dof = sm(`varying vec2 vUv;uniform sampler2D tC,tD;uniform float uN,uF,uFd,uK,uMax;uniform vec2 uPx;
float lin(float d){float z=d*2.-1.;return 2.*uN*uF/(uF+uN-z*(uF-uN));}
float coc(float z){return clamp(uK*abs(z-uFd)/z,0.,uMax);}
void main(){float z0=lin(texture2D(tD,vUv).r),c0=coc(z0);vec4 col=texture2D(tC,vUv);
  if(uMax<.5){gl_FragColor=col;return;}
  vec3 acc=col.rgb;float wsum=1.;
  for(int i=0;i<32;i++){float a=float(i)*2.39996,r=sqrt((float(i)+.5)/32.);vec2 o=vec2(cos(a),sin(a))*r;
    float zs=lin(texture2D(tD,vUv+o*uMax*uPx).r),cs=coc(zs);float dist=r*uMax;
    float w=smoothstep(dist-1.,dist+1.,min(cs,zs<z0?cs:c0)+.5);  /* background can't bleed over sharp foreground */
    acc+=texture2D(tC,vUv+o*uMax*uPx).rgb*w;wsum+=w;}
  gl_FragColor=vec4(acc/wsum,1);}`, { tC: { value: null }, tD: { value: null }, uN: { value: .05 }, uF: { value: 40 }, uFd: { value: 1 }, uK: { value: 0 }, uMax: { value: 0 }, uPx: { value: new THREE.Vector2() } });
  mats.down = sm(`varying vec2 vUv;uniform sampler2D t;uniform vec2 p;
void main(){vec3 a=texture2D(t,vUv+p*vec2(-1,-1)).rgb+texture2D(t,vUv+p*vec2(1,-1)).rgb+texture2D(t,vUv+p*vec2(-1,1)).rgb+texture2D(t,vUv+p*vec2(1,1)).rgb;
vec3 b=texture2D(t,vUv).rgb;gl_FragColor=vec4(min(a*.125+b*.5,vec3(60.)),1);}`, { t: { value: null }, p: { value: new THREE.Vector2() } });
  mats.up = sm(`varying vec2 vUv;uniform sampler2D t;uniform vec2 p;
void main(){vec3 s=texture2D(t,vUv).rgb*4.+(texture2D(t,vUv+vec2(p.x,0)).rgb+texture2D(t,vUv-vec2(p.x,0)).rgb+texture2D(t,vUv+vec2(0,p.y)).rgb+texture2D(t,vUv-vec2(0,p.y)).rgb)*2.
+texture2D(t,vUv+p).rgb+texture2D(t,vUv-p).rgb+texture2D(t,vUv+vec2(p.x,-p.y)).rgb+texture2D(t,vUv+vec2(-p.x,p.y)).rgb;gl_FragColor=vec4(s/16.,1);}`, { t: { value: null }, p: { value: new THREE.Vector2() } });
  mats.up.blending = THREE.AdditiveBlending; mats.up.transparent = true;
  mats.out = sm(`#include <common>
#include <tonemapping_pars_fragment>
varying vec2 vUv;uniform sampler2D tC,tB;uniform float uBl,uT,uA;uniform vec2 uR;
void main(){vec3 c=texture2D(tC,vUv).rgb+texture2D(tB,vUv).rgb*uBl;
  c=AgXToneMapping(c);c=mix(vec3(dot(c,vec3(.2126,.7152,.0722))),c,1.05);c=clamp((c-.5)*1.12+.5,0.,1.);   /* "medium high contrast" look */
  vec2 q=(vUv-.5)*vec2(uR.x/max(uR.x,uR.y),uR.y/max(uR.x,uR.y))*2.;c*=1.-.32*smoothstep(.6,1.45,length(q));
  c=pow(c,vec3(1./2.2));float n=fract(sin(dot(gl_FragCoord.xy+fract(uT)*61.,vec2(12.9898,78.233)))*43758.5453);
  gl_FragColor=vec4(c+(n-.5)/255.,uA);}`, { tC: { value: null }, tB: { value: null }, uBl: { value: Q.bloom }, uT: { value: 0 }, uA: { value: 1 }, uR: { value: new THREE.Vector2() }, toneMappingExposure: { value: 1 } });
}
function pass(mat, target) { quad.material = mat; R.setRenderTarget(target); R.render(quad, cam2) }
const cam2 = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);

function makeTargets() {
  for (const t of [rtS, rtD, ...mips]) t && t.dispose();
  const o = { type: THREE.HalfFloatType, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: false };
  rtS = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, samples: mob ? 0 : 4, depthTexture: new THREE.DepthTexture(W, H, THREE.UnsignedIntType) });
  rtD = new THREE.WebGLRenderTarget(W, H, o);
  mips = []; let x = W, y = H;
  for (let i = 0; i < (mob ? 5 : 6); i++) { x = Math.max(1, x >> 1); y = Math.max(1, y >> 1); mips.push(new THREE.WebGLRenderTarget(x, y, o)) }
}

/* ---------- camera from the exported track (4 samples per frame) ---------- */
function camAt(f) {
  const C = meta.cam, k = Math.max(0, Math.min(C.length - 1.0001, (f - 1) * 4)), i = Math.floor(k), t = k - i, a = C[i], b = C[i + 1];
  m4.fromArray(a.m); m4.decompose(p0, q0, sc); m4.fromArray(b.m); m4.decompose(p1, q1, sc);
  cam.position.lerpVectors(p0, p1, t); cam.quaternion.slerpQuaternions(q0, q1, t);
  const lens = a.lens + (b.lens - a.lens) * t, fd = a.fd + (b.fd - a.fd) * t, fs = a.fs + (b.fs - a.fs) * t, asp = W / H, half = 18 / lens;
  cam.fov = THREE.MathUtils.radToDeg(2 * Math.atan(asp >= 1 ? half / asp : half));
  cam.aspect = asp; cam.near = f < 40 ? .05 : f < 52 ? .01 : .0012; cam.far = 40; cam.updateProjectionMatrix();
  return { lens, fd, fs };
}

async function unpack(url) {
  const blob = await (await fetch(url)).blob();
  const bm = await createImageBitmap(blob, { premultiplyAlpha: 'none', colorSpaceConversion: 'none' });
  const c = document.createElement('canvas'); c.width = bm.width; c.height = bm.height;
  const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(bm, 0, 0);
  const d = g.getImageData(0, 0, bm.width, bm.height).data, n = bm.width * bm.height, out = new Uint8Array(n * 3);
  for (let i = 0, j = 0; i < n; i++, j += 4) { out[i * 3] = d[j]; out[i * 3 + 1] = d[j + 1]; out[i * 3 + 2] = d[j + 2] }
  bm.close && bm.close();
  const len = (out[0] | out[1] << 8 | out[2] << 16 | out[3] << 24) >>> 0;
  return out.buffer.slice(4, 4 + len);
}
async function init(canvas, base, onProgress) {
  R = new THREE.WebGLRenderer({ canvas, antialias: false, alpha: true, powerPreference: 'high-performance', stencil: false, depth: true });
  R.toneMapping = THREE.NoToneMapping; R.outputColorSpace = THREE.LinearSRGBColorSpace; R.autoClear = true;
  mob = Math.min(innerWidth, innerHeight) <= 760 || matchMedia('(pointer:coarse)').matches;
  scene = new THREE.Scene(); cam = new THREE.PerspectiveCamera(40, 1, .05, 40);
  meta = await (await fetch(base + 'A_meta.json')).json();
  scene.background = new THREE.Color(...meta.world[0].slice(0, 3)).multiplyScalar(meta.world[1]);
  /* the .glb and the .hdr travel as lossless PNG images (3 bytes per pixel, length first) */
  const [glbBuf, hdrBuf] = await Promise.all([unpack(base + 'A_room.png'), unpack(base + 'A_env.png')]);
  const gltf = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parseAsync(glbBuf, base);
  const hd = new HDRLoader().setDataType(THREE.HalfFloatType).parse(hdrBuf);
  const hdr = new THREE.DataTexture(hd.data, hd.width, hd.height, THREE.RGBAFormat, hd.type);
  hdr.colorSpace = THREE.LinearSRGBColorSpace; hdr.minFilter = hdr.magFilter = THREE.LinearFilter; hdr.generateMipmaps = false; hdr.flipY = true; hdr.needsUpdate = true;
  const tl = new THREE.TextureLoader();
  await Promise.all(Object.entries(LMF).map(async ([k, f]) => { const t = await tl.loadAsync(base + f); t.flipY = false; t.colorSpace = THREE.SRGBColorSpace; t.channel = 0; lmTex[k] = t }));
  fixMaterials(gltf.scene);
  const { out, draws, inst } = instance(gltf.scene);
  scene.add(out);
  const pm = new THREE.PMREMGenerator(R); hdr.mapping = THREE.EquirectangularReflectionMapping;
  scene.environment = pm.fromEquirectangular(hdr).texture; hdr.dispose(); pm.dispose();
  scene.environmentRotation.set(0, Math.PI / 2, 0); scene.environmentIntensity = Q.env;
  lights(); buildPost();
  /* compile every program now so the first scroll never stutters */
  camAt(1); R.compile(scene, cam);
  ready = true;
  return { draws, inst };
}
function resize(w, h, dpr) {
  if (!R) return;
  const cap = mob ? 1.1e6 : 2.4e6; pr = Math.min(dpr, Math.sqrt(cap / (w * h)));
  const bw = Math.max(2, Math.round(w * pr)), bh = Math.max(2, Math.round(h * pr));
  if (bw === W && bh === H && rtS) return; W = bw; H = bh;
  R.setPixelRatio(1); R.setSize(bw, bh, false); makeTargets();
}
/* the macro shots were lit by the rack's own shadowing in Cycles: match their brightness */
const EXK = [[1, 1], [50, 1], [54, .78], [56, .55], [58, .38], [60, .26], [64, .24]];
function expAt(f) { if (f <= EXK[0][0]) return 1; for (let i = 1; i < EXK.length; i++) if (f <= EXK[i][0]) { const [a, va] = EXK[i - 1], [b, vb] = EXK[i]; return va + (vb - va) * (f - a) / (b - a) } return EXK[EXK.length - 1][1] }
function render(f, ts) {
  if (!ready) return;
  uTime.value = ts; scene.environmentIntensity = Q.env;
  for (const o of scene.children) if (o.isRectAreaLight) { if (o.userData.k === 'strip') o.intensity = Q.strip; else if (o.userData.k === 'up') o.intensity = Q.up }
  const { lens, fd, fs } = camAt(f);
  R.setRenderTarget(rtS); R.clear(); R.render(scene, cam);
  /* circle of confusion in px: (A * f/(fd-f)) / sensor * width, A = f/N  (mm -> m) */
  const fm = lens / 1000, A = fm / fs, sens = .036 * (W >= H ? 1 : W / H);
  const K = A * fm / Math.max(1e-5, fd - fm) / sens * W * .5;   /* radius */
  const D = mats.dof.uniforms; D.tC.value = rtS.texture; D.tD.value = rtS.depthTexture; D.uN.value = cam.near; D.uF.value = cam.far; D.uFd.value = fd; D.uK.value = K;
  D.uMax.value = Math.min(mob ? 14 : 22, K * 4) * (K > .08 ? 1 : 0); D.uPx.value.set(1 / W, 1 / H);
  pass(mats.dof, rtD);
  let src = rtD;
  for (const m of mips) { mats.down.uniforms.t.value = src.texture; mats.down.uniforms.p.value.set(1 / src.width, 1 / src.height); pass(mats.down, m); src = m }
  for (let i = mips.length - 1; i > 0; i--) { mats.up.uniforms.t.value = mips[i].texture; mats.up.uniforms.p.value.set(1 / mips[i].width, 1 / mips[i].height); R.autoClear = false; pass(mats.up, mips[i - 1]); R.autoClear = true }
  const O = mats.out.uniforms; O.tC.value = rtD.texture; O.tB.value = mips[0].texture; O.uBl.value = Q.bloom / mips.length; O.uT.value = ts; O.uR.value.set(W, H); O.toneMappingExposure.value = Q.exp * expAt(f);
  pass(mats.out, null);
}
window.ROOM = { init, resize, render, Q, get ready() { return ready }, get cam() { return cam }, get scene() { return scene } };
