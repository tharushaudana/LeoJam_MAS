// 3D view of the Yala Block 1 MAS (Three.js). World coordinates: x = east, z = south (metres).
import * as THREE from 'three';
import { OrbitControls } from '/static/vendor/OrbitControls.js';

const $ = (id) => document.getElementById(id);
const STATE_COLOR = { ROAM: 0xd8c9a0, GOING: 0xf0a830, VIEWING: 0x4fd68a, SPEED: 0xff3b30, TURN: 0x9b59b6 };
const BEAM_COLOR = { phone: 0xff6b5b, cfp: 0xe8c46a, propose: 0xc9a7ff, 'accept-proposal': 0x7ff0ae,
                     inform: 0x8cc8ff, cancel: 0xff9b8f, failure: 0xff9b8f };
const ICON = { leopard: '🐆', elephant: '🐘', 'sloth bear': '🐻' };

// ------------------------------------------------------------------ renderer / scene
const renderer = new THREE.WebGLRenderer({ antialias: true, logarithmicDepthBuffer: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.setSize(innerWidth, innerHeight);
$('scene').appendChild(renderer.domElement);
const scene = new THREE.Scene();
scene.background = new THREE.Color(0xa9c6d3);
scene.fog = new THREE.Fog(0xa9c6d3, 30000, 80000);
const camera = new THREE.PerspectiveCamera(50, innerWidth / innerHeight, 0.5, 90000);
camera.position.set(0, 15000, 11000);
const controls = new OrbitControls(camera, renderer.domElement);
controls.target.set(0, 0, 1000);
controls.maxPolarAngle = Math.PI * 0.47;
controls.minDistance = 8;
controls.maxDistance = 40000;
controls.enableDamping = true;
addEventListener('resize', () => {
  camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix();
  renderer.setSize(innerWidth, innerHeight);
});
scene.add(new THREE.HemisphereLight(0xeaf4ff, 0x5c4a2c, 1.0));
const sun = new THREE.DirectionalLight(0xffe2b0, 1.6);
sun.position.set(-4000, 6000, 3000);
scene.add(sun);

// ------------------------------------------------------------------ helpers
const v3 = (x, y, h = 0) => new THREE.Vector3(x, h, y);
function shapeOf(poly) {
  const s = new THREE.Shape();
  poly.forEach(([x, y], i) => (i ? s.lineTo(x, -y) : s.moveTo(x, -y)));
  return s;
}
function flatMesh(poly, color, h, opacity = 1) {
  const g = new THREE.ShapeGeometry(shapeOf(poly));
  g.rotateX(-Math.PI / 2);
  const m = new THREE.Mesh(g, new THREE.MeshLambertMaterial({ color, transparent: opacity < 1, opacity }));
  m.position.y = h;
  return m;
}
function pip([x, y], poly) {
  let c = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [xi, yi] = poly[i], [xj, yj] = poly[j];
    if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) c = !c;
  }
  return c;
}
function bbox(poly) {
  let a = [1e9, 1e9, -1e9, -1e9];
  for (const [x, y] of poly) a = [Math.min(a[0], x), Math.min(a[1], y), Math.max(a[2], x), Math.max(a[3], y)];
  return a;
}
function textSprite(text, { size = 48, color = '#fff', bg = 'rgba(10,20,14,.75)', scale = 0.045 } = {}) {
  const c = document.createElement('canvas'), x = c.getContext('2d');
  x.font = `600 ${size}px Segoe UI, Segoe UI Emoji`;
  const w = Math.ceil(x.measureText(text).width) + 24;
  c.width = w; c.height = size + 20;
  x.font = `600 ${size}px Segoe UI, Segoe UI Emoji`;
  x.fillStyle = bg; x.beginPath(); x.roundRect(0, 0, w, size + 20, 14); x.fill();
  x.fillStyle = color; x.textBaseline = 'middle'; x.fillText(text, 12, (size + 20) / 2 + 2);
  const sp = new THREE.Sprite(new THREE.SpriteMaterial({
    map: new THREE.CanvasTexture(c), sizeAttenuation: false, depthTest: false, transparent: true }));
  sp.scale.set(scale * w / (size + 20), scale, 1);
  sp.renderOrder = 10;
  return sp;
}
function dotSprite(color) {
  const c = document.createElement('canvas'); c.width = c.height = 32;
  const x = c.getContext('2d');
  x.fillStyle = '#0d1410'; x.beginPath(); x.arc(16, 16, 15, 0, 7); x.fill();
  x.fillStyle = '#fff'; x.beginPath(); x.arc(16, 16, 11, 0, 7); x.fill();
  const sp = new THREE.Sprite(new THREE.SpriteMaterial({
    map: new THREE.CanvasTexture(c), color, sizeAttenuation: false, depthTest: false }));
  sp.scale.set(0.011, 0.011, 1);
  sp.renderOrder = 9;
  return sp;
}

// ------------------------------------------------------------------ static world
let STATIC = null, RANGER = null, GATE = null;
const pickables = [], rockMeshes = [];

async function buildWorld() {
  STATIC = await (await fetch('/api/static')).json();
  // ground with gentle colour variation (dry-zone scrub)
  const gg = new THREE.PlaneGeometry(60000, 60000, 240, 240);
  gg.rotateX(-Math.PI / 2);
  const col = [], c1 = new THREE.Color(0x5f7b34), c2 = new THREE.Color(0x8f8a50), tmp = new THREE.Color();
  const pos = gg.attributes.position;
  for (let i = 0; i < pos.count; i++) {
    const n = Math.sin(pos.getX(i) * 0.0011) * Math.cos(pos.getZ(i) * 0.0013) +
              Math.sin(pos.getX(i) * 0.004 + pos.getZ(i) * 0.003) * 0.5;
    tmp.copy(c1).lerp(c2, 0.5 + n * 0.35); col.push(tmp.r, tmp.g, tmp.b);
  }
  gg.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  scene.add(new THREE.Mesh(gg, new THREE.MeshLambertMaterial({ vertexColors: true })));

  if (STATIC.sea.length) scene.add(flatMesh(STATIC.sea, 0x2b6f8f, 0.2));
  for (const w of STATIC.water) if (w.length > 3) scene.add(flatMesh(w, 0x3d7ea6, 0.3, 0.85));
  // rock outcrops (Yala's granite inselbergs)
  // rounded granite domes fitted to each OSM outcrop
  const domeGeo = new THREE.DodecahedronGeometry(1, 2);
  const dp = domeGeo.attributes.position;
  for (let i = 0; i < dp.count; i++) {           // lumpy surface, flat bottom
    const x = dp.getX(i), y = dp.getY(i), z = dp.getZ(i);
    const n = 1 + 0.12 * Math.sin(x * 5.1 + z * 3.7) + 0.08 * Math.cos(y * 6.3 + x * 2.1);
    dp.setXYZ(i, x * n, Math.max(y, -0.15) * n, z * n);
  }
  domeGeo.computeVertexNormals();
  for (const r of STATIC.rocks) {
    if (r.length < 4) continue;
    const [x0, y0, x1, y1] = bbox(r);
    const w = Math.max(x1 - x0, 6), d = Math.max(y1 - y0, 6), size = Math.max(w, d);
    const m = new THREE.Mesh(domeGeo, new THREE.MeshLambertMaterial({
      color: new THREE.Color().setHSL(0.08, 0.08, 0.42 + (size % 7) * 0.025) }));
    m.scale.set(w * 0.4, Math.min(4 + size * 0.2, 30), d * 0.4);
    m.position.set((x0 + x1) / 2, 0, (y0 + y1) / 2);
    scene.add(m);
    rockMeshes.push(m);
  }
  // park boundary
  for (const ring of STATIC.boundary) {
    const g = new THREE.BufferGeometry().setFromPoints(ring.map(([x, y]) => v3(x, y, 2)));
    scene.add(new THREE.Line(g, new THREE.LineDashedMaterial({ color: 0xffa94d, dashSize: 80, gapSize: 50 }))
      .computeLineDistances());
  }
  // roads: 7.2 m dirt ribbons + thin lines for the far view
  const rp = [], ri = [], lines = [];
  for (const pts of STATIC.edges) {
    const base = rp.length / 3;
    for (let i = 0; i < pts.length; i++) {
      const a = pts[Math.max(i - 1, 0)], b = pts[Math.min(i + 1, pts.length - 1)];
      let tx = b[0] - a[0], ty = b[1] - a[1]; const L = Math.hypot(tx, ty) || 1; tx /= L; ty /= L;
      const [x, y] = pts[i];
      rp.push(x + ty * 3.6, 0.55, y - tx * 3.6, x - ty * 3.6, 0.55, y + tx * 3.6);
      if (i) ri.push(base + 2 * i - 2, base + 2 * i - 1, base + 2 * i, base + 2 * i - 1, base + 2 * i + 1, base + 2 * i);
      if (i) lines.push(v3(...pts[i - 1], 0.7), v3(x, y, 0.7));
    }
  }
  const rg = new THREE.BufferGeometry();
  rg.setAttribute('position', new THREE.Float32BufferAttribute(rp, 3));
  rg.setIndex(ri); rg.computeVertexNormals();
  scene.add(new THREE.Mesh(rg, new THREE.MeshLambertMaterial({ color: 0xd9b98a, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -2 })));
  scene.add(new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(lines),
                                   new THREE.LineBasicMaterial({ color: 0xf6e2b4 })));
  // place names (real OSM names)
  for (const p of STATIC.places) {
    if (!/Junction|Entrance|Patanangala|Uraniya|Buthawa|Sithulpawwa/.test(p.name)) continue;
    const s = textSprite(p.name, { size: 30, color: '#f3ead2', bg: 'rgba(30,30,20,.5)', scale: 0.017 });
    s.position.copy(v3(p.x, p.y, 25));
    scene.add(s);
  }
  plantTrees();
  // Ranger Control at the Palatupana entrance
  const st = await (await fetch('/api/state')).json();
  RANGER = st.ranger; GATE = v3(RANGER.x, RANGER.y);
  const hq = new THREE.Group();
  const hut = new THREE.Mesh(new THREE.BoxGeometry(14, 5, 9), new THREE.MeshLambertMaterial({ color: 0xb5651d }));
  hut.position.y = 2.5;
  const roof = new THREE.Mesh(new THREE.ConeGeometry(11, 4, 4), new THREE.MeshLambertMaterial({ color: 0x6b3d1f }));
  roof.position.y = 7; roof.rotation.y = Math.PI / 4;
  const mast = new THREE.Mesh(new THREE.CylinderGeometry(0.2, 0.2, 18), new THREE.MeshLambertMaterial({ color: 0xcccccc }));
  mast.position.set(8, 9, 0);
  hq.add(hut, roof, mast);
  hq.position.copy(GATE).add(new THREE.Vector3(-25, 0, -20));
  const lab = textSprite('📡 Ranger Control', { size: 40, color: '#ffe9a8', scale: 0.022 });
  lab.position.set(0, 28, 0); hq.add(lab);
  scene.add(hq);
}

function plantTrees() {
  const ring = STATIC.boundary.reduce((a, b) => (b.length > a.length ? b : a));
  const [x0, y0, x1, y1] = bbox(ring);
  const road = new Set(), cell = 20, key = (x, y) => `${Math.floor(x / cell)},${Math.floor(y / cell)}`;
  for (const pts of STATIC.edges)
    for (let i = 1; i < pts.length; i++) {
      const [ax, ay] = pts[i - 1], [bx, by] = pts[i], n = Math.ceil(Math.hypot(bx - ax, by - ay) / 6);
      for (let k = 0; k <= n; k++) {
        const x = ax + (bx - ax) * k / n, y = ay + (by - ay) * k / n;
        for (const dx of [-cell, 0, cell]) for (const dy of [-cell, 0, cell]) road.add(key(x + dx, y + dy));
      }
    }
  const waters = STATIC.water.filter((w) => w.length > 3).map((w) => [bbox(w), w]);
  const N = 60000;
  const canopy = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(1, 0),
                                         new THREE.MeshLambertMaterial({ color: 0xffffff }), N);
  const trunk = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.18, 0.28, 1, 5),
                                        new THREE.MeshLambertMaterial({ color: 0x5a4632 }), N);
  const m = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3(), p = new THREE.Vector3();
  const greens = [0x4f6b2c, 0x5d7a33, 0x6b7d3a, 0x3f5a2a, 0x7a8445].map((c) => new THREE.Color(c));
  let n = 0, tries = 0, seed = 7;
  const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  while (n < N && tries < N * 6) {
    tries++;
    const x = x0 + rnd() * (x1 - x0), y = y0 + rnd() * (y1 - y0);
    if (road.has(key(x, y)) || !pip([x, y], ring)) continue;
    if (STATIC.sea.length && pip([x, y], STATIC.sea)) continue;
    if (waters.some(([b, w]) => x > b[0] && x < b[2] && y > b[1] && y < b[3] && pip([x, y], w))) continue;
    const h = 3 + rnd() * 6, r = 1.8 + rnd() * 3.2;
    q.identity(); p.set(x, h * 0.6, y); s.set(r, r * 0.75, r);
    canopy.setMatrixAt(n, m.compose(p, q, s));
    canopy.setColorAt(n, greens[Math.floor(rnd() * greens.length)]);
    p.set(x, h * 0.3, y); s.set(1, h * 0.6, 1);
    trunk.setMatrixAt(n, m.compose(p, q, s));
    n++;
  }
  canopy.count = trunk.count = n;
  scene.add(canopy, trunk);
}

// ------------------------------------------------------------------ jeeps
const jeeps = new Map();
const JEEP_PAINT = [0x3e5f3a, 0xe8e2d0, 0x2f4d5c, 0x7a5c2e, 0x4d4d4d, 0x8c2f2f];
function makeJeep(name) {
  const g = new THREE.Group();
  const idx = parseInt(name.slice(4)) || 0;
  const paint = new THREE.MeshLambertMaterial({ color: JEEP_PAINT[idx % JEEP_PAINT.length] });
  const dark = new THREE.MeshLambertMaterial({ color: 0x1c1c1c });
  const body = new THREE.Mesh(new THREE.BoxGeometry(4.4, 0.75, 1.85), paint); body.position.y = 0.85;
  const hood = new THREE.Mesh(new THREE.BoxGeometry(1.3, 0.35, 1.8), paint); hood.position.set(1.5, 1.35, 0);
  const glass = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.6, 1.7),
                               new THREE.MeshLambertMaterial({ color: 0x9fc6d8 })); glass.position.set(0.85, 1.75, 0);
  const roofMat = new THREE.MeshLambertMaterial({ color: STATE_COLOR.ROAM });
  const roof = new THREE.Mesh(new THREE.BoxGeometry(3.1, 0.09, 1.95), roofMat); roof.position.set(-0.6, 2.45, 0);
  g.add(body, hood, glass, roof);
  for (const [x, z] of [[0.8, 0.9], [0.8, -0.9], [-2.0, 0.9], [-2.0, -0.9]]) {
    const post = new THREE.Mesh(new THREE.BoxGeometry(0.07, 1.25, 0.07), dark); post.position.set(x, 1.85, z); g.add(post);
  }
  for (const [x, z] of [[1.35, 0.95], [1.35, -0.95], [-1.35, 0.95], [-1.35, -0.95]]) {
    const w = new THREE.Mesh(new THREE.CylinderGeometry(0.42, 0.42, 0.3, 12), dark);
    w.rotation.x = Math.PI / 2; w.position.set(x, 0.42, z); g.add(w);
  }
  const skin = [0xf1c27d, 0xc68642, 0x8d5524, 0xffdbac];
  for (let k = 0; k < 4; k++) {        // tourists' heads
    const h = new THREE.Mesh(new THREE.SphereGeometry(0.17, 8, 6),
                             new THREE.MeshLambertMaterial({ color: skin[(idx + k) % 4] }));
    h.position.set(-0.2 - (k >> 1) * 1.0, 1.75, k % 2 ? 0.45 : -0.45); g.add(h);
  }
  const marker = dotSprite(STATE_COLOR.ROAM); marker.position.y = 7;
  const label = textSprite(name.slice(4), { size: 40, scale: 0.02 }); label.position.y = 11;
  g.add(marker, label);
  g.userData = { name, roofMat, marker, label };
  scene.add(g);
  pickables.push(g);
  return g;
}

// ------------------------------------------------------------------ animals
const animals = new Map();
const downRay = new THREE.Raycaster(), DOWN = new THREE.Vector3(0, -1, 0);
function makeAnimal(a) {
  const g = new THREE.Group();
  const mat = (c) => new THREE.MeshLambertMaterial({ color: c });
  if (a.sp === 'leopard') {
    const fur = mat(0xd9a441);
    const body = new THREE.Mesh(new THREE.CapsuleGeometry(0.32, 1.1, 4, 10), fur);
    body.rotation.z = Math.PI / 2; body.position.y = 0.75;
    const head = new THREE.Mesh(new THREE.SphereGeometry(0.26, 12, 10), fur); head.position.set(0.85, 0.95, 0);
    const tail = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.07, 1.0), fur);
    tail.position.set(-1.05, 0.7, 0); tail.rotation.z = 1.1;
    g.add(body, head, tail);
    for (const [x, z] of [[0.45, 0.18], [0.45, -0.18], [-0.45, 0.18], [-0.45, -0.18]]) {
      const l = new THREE.Mesh(new THREE.CylinderGeometry(0.07, 0.07, 0.6), fur); l.position.set(x, 0.3, z); g.add(l);
    }
    const spot = mat(0x3b2a14);
    for (let k = 0; k < 10; k++) {
      const s = new THREE.Mesh(new THREE.SphereGeometry(0.07, 6, 4), spot);
      s.position.set(-0.6 + k * 0.13, 0.95 + (k % 2) * 0.08, (k % 3 - 1) * 0.22); g.add(s);
    }
    g.scale.setScalar(1.3);
  } else if (a.sp === 'elephant') {
    const skin = mat(0x7d7774);
    const body = new THREE.Mesh(new THREE.SphereGeometry(1, 16, 12), skin);
    body.scale.set(1.8, 1.25, 1.15); body.position.y = 2.2;
    const head = new THREE.Mesh(new THREE.SphereGeometry(0.75, 14, 10), skin); head.position.set(1.95, 2.6, 0);
    const trunk = new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.25, 2.0), skin);
    trunk.position.set(2.55, 1.6, 0); trunk.rotation.z = 0.25;
    g.add(body, head, trunk);
    for (const z of [0.65, -0.65]) {
      const ear = new THREE.Mesh(new THREE.CircleGeometry(0.65, 12), skin);
      ear.position.set(1.7, 2.7, z); ear.rotation.y = Math.PI / 2; g.add(ear);
    }
    for (const [x, z] of [[1, 0.6], [1, -0.6], [-1, 0.6], [-1, -0.6]]) {
      const l = new THREE.Mesh(new THREE.CylinderGeometry(0.32, 0.32, 1.6), skin); l.position.set(x, 0.8, z); g.add(l);
    }
  } else {
    const fur = mat(0x1d1a18);
    const body = new THREE.Mesh(new THREE.SphereGeometry(0.6, 12, 10), fur);
    body.scale.set(1.4, 0.9, 0.9); body.position.y = 0.7;
    const head = new THREE.Mesh(new THREE.SphereGeometry(0.33, 10, 8), fur); head.position.set(0.9, 0.85, 0);
    const snout = new THREE.Mesh(new THREE.SphereGeometry(0.15, 8, 6), mat(0xbfa88a)); snout.position.set(1.2, 0.8, 0);
    g.add(body, head, snout);
  }
  const ringMat = new THREE.MeshBasicMaterial({ color: 0x4fd68a, transparent: true, opacity: 0.5, side: THREE.DoubleSide });
  const ring = new THREE.Mesh(new THREE.RingGeometry(66, 70, 72), ringMat);
  ring.rotation.x = -Math.PI / 2; ring.position.y = 0.6;
  scene.add(ring);
  g.userData = { name: a.n, ring, ringMat, badge: null, badgeText: '' };
  scene.add(g);
  pickables.push(g);
  return g;
}
function animalBadge(g, text, color) {
  if (g.userData.badgeText === text) return;
  if (g.userData.badge) g.remove(g.userData.badge);
  const b = textSprite(text, { size: 40, bg: color, scale: 0.032 });
  b.position.y = 14; g.add(b);
  g.userData.badge = b; g.userData.badgeText = text;
}

// ------------------------------------------------------------------ message beams
const beams = [];
let lastBeam = 0;
function posOf(name) {
  const n = name.toLowerCase();
  if (n === 'ranger') return GATE ? GATE.clone().add(new THREE.Vector3(-25, 18, -20)) : null;
  const j = jeeps.get(n);
  if (j) return j.position.clone().add(new THREE.Vector3(0, 3, 0));
  for (const [an, g] of animals) if (an.toLowerCase() === n) return g.position.clone().add(new THREE.Vector3(0, 3, 0));
  return null;
}
function addBeams(list) {
  for (const b of list) {
    if (b.id <= lastBeam) continue;
    lastBeam = b.id;
    const p0 = posOf(b.from); if (!p0) continue;
    const color = BEAM_COLOR[b.perf] || 0xffffff;
    const targets = b.to.slice(0, 120);
    for (const t of targets) {
      const p1 = posOf(t); if (!p1) continue;
      const d = p0.distanceTo(p1);
      const mid = p0.clone().lerp(p1, 0.5); mid.y += 30 + d * 0.18;
      const pts = new THREE.QuadraticBezierCurve3(p0, mid, p1).getPoints(28);
      const line = new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts),
        new THREE.LineBasicMaterial({ color, transparent: true, opacity: 1, depthTest: false }));
      line.renderOrder = 8;
      scene.add(line);
      beams.push({ obj: line, born: performance.now(), life: b.perf === 'phone' ? 2600 : 1600 });
    }
    if (b.perf === 'phone') {        // expanding ring around the caller
      const r = new THREE.Mesh(new THREE.RingGeometry(0.9, 1, 48),
        new THREE.MeshBasicMaterial({ color, transparent: true, side: THREE.DoubleSide, depthTest: false }));
      r.rotation.x = -Math.PI / 2; r.position.copy(p0).setY(2);
      scene.add(r);
      beams.push({ obj: r, born: performance.now(), life: 2600, grow: true });
    }
  }
}
function updateBeams(now) {
  for (let i = beams.length - 1; i >= 0; i--) {
    const b = beams[i], k = (now - b.born) / b.life;
    if (k >= 1) { scene.remove(b.obj); b.obj.geometry.dispose(); beams.splice(i, 1); continue; }
    b.obj.material.opacity = 1 - k;
    if (b.grow) b.obj.scale.setScalar(20 + k * 900);
  }
}

// ------------------------------------------------------------------ camera moves
let fly = null, following = null;
function flyTo(target, offset) {
  following = null; $('follow').value = '';
  fly = { t0: performance.now(), from: controls.target.clone(), to: target.clone(),
          cfrom: camera.position.clone(), cto: target.clone().add(offset) };
}
window.view = (which) => {
  if (which === 'overview') flyTo(new THREE.Vector3(0, 0, 1000), new THREE.Vector3(0, 15000, 10000));
  if (which === 'gate' && GATE) flyTo(GATE, new THREE.Vector3(-220, 160, 260));
};
window.followJeep = (name) => {
  if (!name) { following = null; return; }
  const j = jeeps.get(name); if (!j) return;
  fly = null; following = name;
  controls.target.copy(j.position);
  camera.position.copy(j.position).add(new THREE.Vector3(-35, 22, 35));
};
function focusAnimal(name) {
  const g = animals.get(name); if (!g) return;
  flyTo(g.position, new THREE.Vector3(-110, 70, 110));
}

// ------------------------------------------------------------------ controls (HUD)
window.run = async (mode) => {
  const seed = $('sameSeed').checked ? '&seed=7' : '';
  await fetch(`/api/reset?mode=${mode}&jeeps=${$('jeeps').value}${seed}`, { method: 'POST' });
  for (const b of beams) scene.remove(b.obj);
  beams.length = 0;
};
let paused = false;
window.setSpeed = async () => {
  await fetch(`/api/speed?x=${$('speed').value}&pause=${paused ? 1 : 0}`, { method: 'POST' });
};
window.togglePause = async () => { paused = !paused; $('pause').textContent = paused ? '▶' : '⏸'; setSpeed(); };
window.phoneCall = async () => {
  const r = await (await fetch('/api/call', { method: 'POST' })).json();
  setTimeout(() => focusAnimal(r.animal), 300);
};

// ------------------------------------------------------------------ state sync
let S = null, lastPoll = performance.now(), pollGap = 100;
async function poll() {
  try {
    const t0 = performance.now();
    S = await (await fetch('/api/state')).json();
    pollGap = Math.min(400, Math.max(60, t0 - lastPoll)); lastPoll = t0;
    syncJeeps(); syncAnimals(); addBeams(S.beams); hud();
  } catch (e) { /* server restarting */ }
  setTimeout(poll, 100);
}
function syncJeeps() {
  const alive = new Set();
  for (const j of S.jeeps) {
    alive.add(j.n);
    let g = jeeps.get(j.n);
    if (!g) {
      g = makeJeep(j.n); jeeps.set(j.n, g);
      g.position.set(j.x, 0, j.y); g.rotation.y = -j.yaw;
      const o = document.createElement('option'); o.value = o.textContent = j.n; $('follow').appendChild(o);
    }
    const u = g.userData;
    u.from = { x: g.position.x, z: g.position.z, yaw: -g.rotation.y };
    u.to = { x: j.x, z: j.y, yaw: j.yaw };
    u.t0 = performance.now();
    const key = j.ut ? 'TURN' : j.sp ? 'SPEED' : j.st;
    u.roofMat.color.setHex(STATE_COLOR[key] || STATE_COLOR.ROAM);
    u.marker.material.color.setHex(STATE_COLOR[key] || STATE_COLOR.ROAM);
    u.info = j;
    g.visible = true;
  }
  for (const [n, g] of jeeps) if (!alive.has(n)) g.visible = false;
}
function syncAnimals() {
  for (const a of S.animals) {
    let g = animals.get(a.n);
    if (!g) { g = makeAnimal(a); animals.set(a.n, g); g.position.set(a.x, 0, a.y); }
    const u = g.userData;
    u.from = { x: g.position.x, z: g.position.z }; u.to = { x: a.x, z: a.y }; u.t0 = performance.now();
    // stand on top of a rock outcrop if there is one (leopards love them)
    downRay.set(new THREE.Vector3(a.x, 400, a.y), DOWN);
    const hit = downRay.intersectObjects(rockMeshes, false)[0];
    u.h = hit ? hit.point.y : 0;
    g.rotation.y = -a.yaw;
    const shown = a.st !== 'HIDDEN';
    g.visible = shown; u.ring.visible = a.st === 'VISIBLE' || a.st === 'ONROAD';
    u.ring.position.set(a.x, 0.6, a.y);
    const k = Math.min(1, a.stress / a.flee_at);
    u.ringMat.color.setHSL((1 - k) * 0.33, 0.85, 0.5);
    const over = a.crowd > a.ok;
    const txt = a.st === 'FLEEING' ? `${ICON[a.sp]} 💨 fleeing` :
                `${ICON[a.sp]} ${a.crowd}/${a.ok} 🚙${a.st === 'ONROAD' ? ' ⛔ on road' : ''}`;
    animalBadge(g, txt, a.st === 'FLEEING' ? 'rgba(160,30,20,.9)' : over ? 'rgba(200,60,40,.85)' : 'rgba(30,110,60,.85)');
    u.info = a;
  }
}

// ------------------------------------------------------------------ HUD
const KPI = [['peak_crowd', 'peak jeeps at one animal'], ['flee_events', 'animals fled'],
             ['speeding_trips', 'speeding trips'], ['wasted_trips', 'wasted trips'],
             ['crowded_min', 'crowded minutes'], ['jam_min', 'jeep-min stuck'],
             ['leopard_seen_pct', '% saw a leopard', '%'], ['messages', 'messages']];
function hud() {
  const b = $('mode');
  b.className = 'badge ' + S.mode;
  b.textContent = S.mode === 'free' ? 'FREE-FOR-ALL' : 'COORDINATED (Ranger CNP)';
  $('clock').textContent = S.clock + (S.running ? '' : ' · session over');
  $('prog').style.width = (100 * S.t / S.session) + '%';
  $('kpis').innerHTML = KPI.map(([k, l, u]) => `<div class="kpi"><b>${S.kpi[k]}${u || ''}</b><small>${l}</small></div>`).join('');
  // comparison
  const R = S.results, f = R.free, c = R.coord;
  const rows = [['jeeps', 'jeeps in park', 0], ['peak_crowd', 'peak jeeps at one animal', -1],
    ['flee_events', 'animals fled', -1], ['crowded_min', 'crowded minutes', -1],
    ['speeding_trips', 'speeding trips', -1], ['wasted_trips', 'wasted trips', -1],
    ['jam_min', 'jeep-minutes stuck', -1], ['leopard_seen_pct', '% saw a leopard', 1],
    ['any_seen_pct', '% saw any animal', 1], ['messages', 'messages exchanged', 0]];
  $('cmp').innerHTML = (!f && !c) ? '<tr><td class="muted">Run both modes (same scenario) to compare.</td></tr>' :
    '<tr><th></th><th>free-for-all</th><th>coordinated</th></tr>' + rows.map(([k, l, better]) => {
      const fv = f ? f[k] : '–', cv = c ? c[k] : '–';
      const cls = f && c && better ? (better * (cv - fv) > 0 ? 'good' : cv === fv ? '' : 'bad') : '';
      return `<tr><td>${l}</td><td>${fv}</td><td class="${cls}">${cv}</td></tr>`;
    }).join('');
  // butterfly chains
  $('chains').innerHTML = S.cascades.length ? S.cascades.slice().reverse().map(chain).join('') :
    '<div class="muted">Waiting for the first sighting… (or press 📞 Phone call)</div>';
  // lists
  $('instr').innerHTML = S.instructions.length ? S.instructions.slice().reverse().map((t) => `<div>${t}</div>`).join('') :
    `<div class="muted">${S.mode === 'free' ? 'No coordinator in free-for-all: drivers phone each other and race.' : 'Waiting for the first sighting report…'}</div>`;
  $('events').innerHTML = S.events.slice().reverse().map((e) =>
    `<div><span class="muted">${e.t}</span> <span class="ev-${e.kind}">${e.text}</span></div>`).join('');
  $('msgs').innerHTML = S.messages.slice().reverse().map((m) =>
    `<div><span class="muted">${m.t}</span> <span class="perf p-${m.perf}">${m.perf}</span>${m.from} → ${m.to}: <span class="muted">${m.text}</span></div>`).join('');
  // animals panel
  $('animals').innerHTML = S.animals.map((a) => {
    const k = Math.min(1, a.stress / a.flee_at), hue = Math.round((1 - k) * 120);
    const st = { HIDDEN: 'not seen yet / hiding', VISIBLE: `${a.crowd}/${a.ok} jeeps`, FLEEING: 'fleeing!', ONROAD: 'ON THE ROAD' }[a.st];
    return `<div class="animal" onclick="focusAnimal('${a.n}')"><span>${ICON[a.sp]} ${a.n}<br><small class="muted">${st}</small></span>
            <div class="bar" title="stress"><div style="width:${k * 100}%;background:hsl(${hue},80%,50%)"></div></div></div>`;
  }).join('');
}
window.focusAnimal = focusAnimal;
function chain(c) {
  const free = c.kind === 'phone call';
  const steps = [`<b>${c.t}</b> ${c.origin} sees ${ICON[c.species]} ${c.species} ${c.place}`];
  if (free) {
    steps.push(`📞 phones <b>${c.calls}</b> drivers`);
    steps.push(`<b>${c.responders.length}</b> jeeps race there (<span class="bad">${c.speeding} speeding</span>)`);
  } else {
    steps.push('📡 reports only to Ranger Control');
    steps.push(`Contract-Net: <b>${c.responders.length}</b> jeeps given viewing slots`);
  }
  steps.push(`peak <b class="${c.peak_crowd > 3 ? 'bad' : 'good'}">${c.peak_crowd}</b> jeeps at the animal`);
  steps.push(c.fled ? `<span class="bad">animal FLED at ${c.fled}</span>` : '<span class="good">animal stays calm</span>');
  steps.push(`${c.wasted} wasted trips · ${c.jam_min} jeep-min stuck`);
  return `<div class="chain ${free ? '' : 'coord'}">` +
    steps.map((s, i) => `<div class="step">${i ? '<span class="arrow">↳</span>' : ''}<span>${s}</span></div>`).join('') + '</div>';
}

// ------------------------------------------------------------------ hover tooltip
const ray = new THREE.Raycaster(), mouse = new THREE.Vector2();
addEventListener('mousemove', (e) => {
  mouse.set((e.clientX / innerWidth) * 2 - 1, -(e.clientY / innerHeight) * 2 + 1);
  ray.setFromCamera(mouse, camera);
  const hit = ray.intersectObjects(pickables.filter((p) => p.visible), true)[0];
  const tip = $('tip');
  if (!hit) { tip.style.display = 'none'; return; }
  let o = hit.object; while (o && !o.userData.name) o = o.parent;
  const i = o && o.userData.info; if (!i) { tip.style.display = 'none'; return; }
  tip.innerHTML = i.st && i.v !== undefined && i.n.startsWith('jeep')
    ? `<b>${i.n}</b> · ${i.st}${i.pk ? ' (parked)' : ''}<br>${(i.v * 3.6).toFixed(0)} km/h${i.tg ? ' · target ' + i.tg : ''}`
    : `<b>${i.n}</b> · ${i.st}<br>stress ${i.stress}/${i.flee_at} · ${i.crowd}/${i.ok} jeeps<br>${i.place}`;
  tip.style.left = e.clientX + 14 + 'px'; tip.style.top = e.clientY + 10 + 'px'; tip.style.display = 'block';
});

// ------------------------------------------------------------------ render loop
function lerpAngle(a, b, k) { let d = b - a; while (d > Math.PI) d -= 2 * Math.PI; while (d < -Math.PI) d += 2 * Math.PI; return a + d * k; }
function animate(now) {
  requestAnimationFrame(animate);
  for (const g of jeeps.values()) {
    const u = g.userData; if (!u.to) continue;
    const k = Math.min(1, (now - u.t0) / pollGap);
    g.position.set(u.from.x + (u.to.x - u.from.x) * k, 0.55, u.from.z + (u.to.z - u.from.z) * k);
    g.rotation.y = -lerpAngle(u.from.yaw, u.to.yaw, k);
    const d = camera.position.distanceTo(g.position);
    u.marker.visible = d > 90; u.label.visible = d < 2500;
  }
  for (const g of animals.values()) {
    const u = g.userData; if (!u.to) continue;
    const k = Math.min(1, (now - u.t0) / pollGap);
    g.position.set(u.from.x + (u.to.x - u.from.x) * k, u.h || 0, u.from.z + (u.to.z - u.from.z) * k);
  }
  if (fly) {
    const k = Math.min(1, (now - fly.t0) / 1400), e = k * k * (3 - 2 * k);
    controls.target.lerpVectors(fly.from, fly.to, e);
    camera.position.lerpVectors(fly.cfrom, fly.cto, e);
    if (k >= 1) fly = null;
  } else if (following) {
    const g = jeeps.get(following);
    if (g) { const d = g.position.clone().sub(controls.target); controls.target.add(d); camera.position.add(d); }
  }
  updateBeams(now);
  controls.update();
  renderer.render(scene, camera);
}

await buildWorld();
poll();
const qs = new URLSearchParams(location.search);
setTimeout(() => {
  if (qs.get('follow')) followJeep(qs.get('follow'));
  if (qs.get('focus')) { fly = null; const g = animals.get(qs.get('focus'));
    if (g) { controls.target.copy(g.position); camera.position.copy(g.position).add(new THREE.Vector3(-90, 55, 90)); } }
  if (qs.get('dist')) { const d = +qs.get('dist'), off = camera.position.clone().sub(controls.target).setLength(d);
    camera.position.copy(controls.target).add(off); }
}, 1500);
requestAnimationFrame(animate);
