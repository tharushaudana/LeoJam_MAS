// 3D view of the Yala Block 1 MAS (Three.js). World coordinates: x = east, z = south (metres).
import * as THREE from 'three';
import { OrbitControls } from '/static/vendor/OrbitControls.js';

const $ = (id) => document.getElementById(id);
const STATE_COLOR = { ROAM: 0xd8c9a0, GOING: 0xf0a830, VIEWING: 0x4fd68a, SPEED: 0xff3b30, TURN: 0x9b59b6 };
const BEAM_COLOR = { phone: 0xff5a4a, cfp: 0xe8c46a, propose: 0xc9a7ff, 'accept-proposal': 0x7ff0ae,
                     inform: 0x8cc8ff, cancel: 0xff9b8f, failure: 0xff9b8f };
const SPECIES = { leopard: 'Leopard', elephant: 'Elephant', 'sloth bear': 'Sloth bear' };
const SYMBOL = { leopard: '\u{1F406}', elephant: '\u{1F418}', 'sloth bear': '\u{1F43B}' };

// ------------------------------------------------------------------ graphics quality
const autoLow = (navigator.hardwareConcurrency || 4) <= 4 || (navigator.deviceMemory || 8) <= 4;
const QUALITY = localStorage.getItem('yala-quality') || (autoLow ? 'low' : 'high');
const HIGH = QUALITY === 'high';
const GFX = { dpr: HIGH ? Math.min(devicePixelRatio, 1.5) : 1, aa: HIGH, trees: HIGH ? 40000 : 12000,
              fps: HIGH ? 60 : 30, groundSeg: HIGH ? 160 : 64 };

// ------------------------------------------------------------------ renderer / scene
const renderer = new THREE.WebGLRenderer({ antialias: GFX.aa, logarithmicDepthBuffer: true,
                                           powerPreference: 'high-performance' });
renderer.setPixelRatio(GFX.dpr);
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
const lambert = (color) => new THREE.MeshLambertMaterial({ color });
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
// Scanline mask: for each row, the x-intervals inside the polygon. Inside test is then O(log n).
function scanMask(poly, y0, y1, step) {
  const rows = [];
  for (let y = y0; y <= y1; y += step) {
    const xs = [];
    for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
      const [xi, yi] = poly[i], [xj, yj] = poly[j];
      if ((yi > y) !== (yj > y)) xs.push(((xj - xi) * (y - yi)) / (yj - yi) + xi);
    }
    rows.push(xs.sort((a, b) => a - b));
  }
  return (x, y) => {
    const xs = rows[Math.round((y - y0) / step)];
    if (!xs) return false;
    let n = 0; while (n < xs.length && xs[n] < x) n++;
    return n % 2 === 1;
  };
}
function textSprite(text, { size = 44, color = '#fff', bg = 'rgba(14,20,17,.82)', scale = 0.04 } = {}) {
  const c = document.createElement('canvas'), x = c.getContext('2d');
  const font = `600 ${size}px Segoe UI, Segoe UI Emoji, Apple Color Emoji, Noto Color Emoji, system-ui, sans-serif`;
  x.font = font;
  const w = Math.ceil(x.measureText(text).width) + 28;
  c.width = w; c.height = size + 20;
  x.font = font;
  x.fillStyle = bg; x.beginPath(); x.roundRect(0, 0, w, size + 20, 10); x.fill();
  x.fillStyle = color; x.textBaseline = 'middle'; x.fillText(text, 14, (size + 20) / 2 + 2);
  const sp = new THREE.Sprite(new THREE.SpriteMaterial({
    map: new THREE.CanvasTexture(c), sizeAttenuation: false, depthTest: false, transparent: true }));
  sp.scale.set(scale * w / (size + 20), scale, 1);
  sp.renderOrder = 10;
  return sp;
}
function disposeSprite(sp) { sp.material.map.dispose(); sp.material.dispose(); }
const DOT_TEX = (() => {
  const c = document.createElement('canvas'); c.width = c.height = 32;
  const x = c.getContext('2d');
  x.fillStyle = '#0d1410'; x.beginPath(); x.arc(16, 16, 15, 0, 7); x.fill();
  x.fillStyle = '#fff'; x.beginPath(); x.arc(16, 16, 11, 0, 7); x.fill();
  return new THREE.CanvasTexture(c);
})();
// soft glow (no outline) for message pulses, so they never look like jeep markers
const GLOW_TEX = (() => {
  const c = document.createElement('canvas'); c.width = c.height = 32;
  const x = c.getContext('2d'), g = x.createRadialGradient(16, 16, 0, 16, 16, 16);
  g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(0.35, 'rgba(255,255,255,.5)'); g.addColorStop(1, 'rgba(255,255,255,0)');
  x.fillStyle = g; x.fillRect(0, 0, 32, 32);
  return new THREE.CanvasTexture(c);
})();
function dotSprite(color) {
  const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: DOT_TEX, color, sizeAttenuation: false, depthTest: false }));
  sp.scale.set(0.011, 0.011, 1);
  sp.renderOrder = 9;
  return sp;
}

// ------------------------------------------------------------------ static world
let STATIC = null, GATE = null;
const pickables = [], rockMeshes = [];

async function buildWorld() {
  STATIC = await (await fetch('/api/static')).json();
  const gg = new THREE.PlaneGeometry(60000, 60000, GFX.groundSeg, GFX.groundSeg);
  gg.rotateX(-Math.PI / 2);
  const col = [], c1 = new THREE.Color(0x5f7b34), c2 = new THREE.Color(0x8f8a50), tmp = new THREE.Color();
  const pos = gg.attributes.position;
  for (let i = 0; i < pos.count; i++) {
    const n = Math.sin(pos.getX(i) * 0.0011) * Math.cos(pos.getZ(i) * 0.0013) +
              Math.sin(pos.getX(i) * 0.004 + pos.getZ(i) * 0.003) * 0.5;
    tmp.copy(c1).lerp(c2, 0.5 + n * 0.35); col.push(tmp.r, tmp.g, tmp.b);
  }
  gg.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  // Flat layers (ground, sea, water, roads) cannot hide anything, so they are painted
  // bottom-up in a fixed order without writing depth: no z-fighting at any zoom.
  const flat = (mesh, order) => { mesh.renderOrder = order; mesh.material.depthWrite = false; scene.add(mesh); return mesh; };
  flat(new THREE.Mesh(gg, new THREE.MeshLambertMaterial({ vertexColors: true })), -10);

  if (STATIC.sea.length) flat(flatMesh(STATIC.sea, 0x2b6f8f, 0.2), -9);
  const ring = (w) => (w.length > 1 && w[0][0] === w[w.length - 1][0] && w[0][1] === w[w.length - 1][1] ? w.slice(0, -1) : w);
  const waterGeo = new THREE.ShapeGeometry(STATIC.water.filter((w) => w.length > 3).map((w) => shapeOf(ring(w))));
  waterGeo.rotateX(-Math.PI / 2);
  const water = flat(new THREE.Mesh(waterGeo, lambert(0x3d7ea6)), -8);     // one opaque mesh for all lagoons
  water.position.y = 0.3;

  // rounded granite domes fitted to each OSM rock outcrop
  const domeGeo = new THREE.DodecahedronGeometry(1, HIGH ? 2 : 1);
  const dp = domeGeo.attributes.position;
  for (let i = 0; i < dp.count; i++) {
    const x = dp.getX(i), y = dp.getY(i), z = dp.getZ(i);
    const n = 1 + 0.12 * Math.sin(x * 5.1 + z * 3.7) + 0.08 * Math.cos(y * 6.3 + x * 2.1);
    dp.setXYZ(i, x * n, Math.max(y, -0.15) * n, z * n);
  }
  domeGeo.computeVertexNormals();
  const rockMats = [0.42, 0.45, 0.48, 0.51].map((l) => lambert(new THREE.Color().setHSL(0.08, 0.08, l)));
  // road points, so that no dome grows over a track and hides the jeeps or the animal
  const roadPts = [];
  for (const pts of STATIC.edges) for (let i = 0; i < pts.length; i++) {
    roadPts.push(pts[i]);
    if (i) for (let k = 1; k < 4; k++)                     // fill long straight segments
      roadPts.push([pts[i - 1][0] + (pts[i][0] - pts[i - 1][0]) * k / 4, pts[i - 1][1] + (pts[i][1] - pts[i - 1][1]) * k / 4]);
  }
  for (const r of STATIC.rocks) {
    if (r.length < 4) continue;
    const [x0, y0, x1, y1] = bbox(r);
    const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
    let clear = 1e9;
    for (const [px, py] of roadPts) clear = Math.min(clear, Math.hypot(px - cx, py - cy));
    const room = Math.max(2.5, (clear - 6) / 1.25);          // keep the dome 6 m off the track
    const w = Math.min(Math.max(x1 - x0, 6) * 0.4, room), d = Math.min(Math.max(y1 - y0, 6) * 0.4, room);
    const size = Math.max(w, d) * 2.5;
    const m = new THREE.Mesh(domeGeo, rockMats[Math.floor(size) % 4].clone());   // own material: can fade
    m.scale.set(w, Math.min(4 + size * 0.2, 30, Math.max(3, room * 1.2)), d);
    m.position.set(cx, 0, cy);
    m.userData.c = new THREE.Vector3(cx, m.scale.y * 0.4, cy);
    m.userData.r = Math.max(m.scale.x, m.scale.y, m.scale.z) * 1.15;
    m.updateMatrixWorld(); m.matrixAutoUpdate = false;
    scene.add(m);
    rockMeshes.push(m);
  }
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
  flat(new THREE.Mesh(rg, new THREE.MeshLambertMaterial({ color: 0xd9b98a, side: THREE.DoubleSide })), -7);
  flat(new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(lines),
                              new THREE.LineBasicMaterial({ color: 0xf6e2b4 })), -6);
  for (const p of STATIC.places) {          // real OSM place names
    if (!/Junction|Entrance|Patanangala|Uraniya|Buthawa|Sithulpawwa/.test(p.name)) continue;
    const s = textSprite(p.name, { size: 30, color: '#f3ead2', bg: 'rgba(30,30,20,.5)', scale: 0.017 });
    s.position.copy(v3(p.x, p.y, 25));
    scene.add(s);
  }
  plantTrees();
  // Ranger Control at the Palatupana entrance
  const st = await (await fetch('/api/state')).json();
  GATE = v3(st.ranger.x, st.ranger.y);
  const hq = new THREE.Group();
  const hut = new THREE.Mesh(new THREE.BoxGeometry(14, 5, 9), lambert(0xb5651d)); hut.position.y = 2.5;
  const roof = new THREE.Mesh(new THREE.ConeGeometry(11, 4, 4), lambert(0x6b3d1f));
  roof.position.y = 7; roof.rotation.y = Math.PI / 4;
  const mast = new THREE.Mesh(new THREE.CylinderGeometry(0.2, 0.2, 18), lambert(0xcccccc)); mast.position.set(8, 9, 0);
  hq.add(hut, roof, mast);
  hq.position.copy(GATE).add(new THREE.Vector3(-25, 0, -20));
  const lab = textSprite('Ranger Control', { size: 40, color: '#ffe9a8', scale: 0.022 });
  lab.position.set(0, 28, 0); hq.add(lab);
  scene.add(hq);
}

function plantTrees() {
  const ring = STATIC.boundary.reduce((a, b) => (b.length > a.length ? b : a));
  const [x0, y0, x1, y1] = bbox(ring);
  const inPark = scanMask(ring, y0, y1, 10);
  const inSea = STATIC.sea.length ? scanMask(STATIC.sea, y0, y1, 10) : () => false;
  const road = new Set(), cell = 20, key = (x, y) => Math.floor(x / cell) * 100000 + Math.floor(y / cell);
  for (const pts of STATIC.edges)
    for (let i = 1; i < pts.length; i++) {
      const [ax, ay] = pts[i - 1], [bx, by] = pts[i], n = Math.ceil(Math.hypot(bx - ax, by - ay) / 6);
      for (let k = 0; k <= n; k++) {
        const x = ax + (bx - ax) * k / n, y = ay + (by - ay) * k / n;
        for (const dx of [-cell, 0, cell]) for (const dy of [-cell, 0, cell]) road.add(key(x + dx, y + dy));
      }
    }
  const waters = STATIC.water.filter((w) => w.length > 3).map((w) => [bbox(w), w]);
  const N = GFX.trees;
  const canopy = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(1, 0), lambert(0xffffff), N);
  const trunk = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.18, 0.28, 1, 5), lambert(0x5a4632), N);
  const m = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3(), p = new THREE.Vector3();
  const greens = [0x4f6b2c, 0x5d7a33, 0x6b7d3a, 0x3f5a2a, 0x7a8445].map((c) => new THREE.Color(c));
  let n = 0, tries = 0, seed = 7;
  const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  while (n < N && tries < N * 6) {
    tries++;
    const x = x0 + rnd() * (x1 - x0), y = y0 + rnd() * (y1 - y0);
    if (road.has(key(x, y)) || !inPark(x, y) || inSea(x, y)) continue;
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

// ------------------------------------------------------------------ jeeps (shared geometry)
const jeeps = new Map();
const JG = {
  body: new THREE.BoxGeometry(4.4, 0.75, 1.85), hood: new THREE.BoxGeometry(1.3, 0.35, 1.8),
  glass: new THREE.BoxGeometry(0.08, 0.6, 1.7), roof: new THREE.BoxGeometry(3.1, 0.09, 1.95),
  post: new THREE.BoxGeometry(0.07, 1.25, 0.07), wheel: new THREE.CylinderGeometry(0.42, 0.42, 0.3, HIGH ? 12 : 6),
  head: new THREE.SphereGeometry(0.17, 6, 4),
};
const JM = {
  paint: [0x3e5f3a, 0xe8e2d0, 0x2f4d5c, 0x7a5c2e, 0x4d4d4d, 0x8c2f2f].map(lambert),
  dark: lambert(0x1c1c1c), glass: lambert(0x9fc6d8),
  skin: [0xf1c27d, 0xc68642, 0x8d5524, 0xffdbac].map(lambert),
  roof: Object.fromEntries(Object.entries(STATE_COLOR).map(([k, c]) => [k, lambert(c)])),
};
function makeJeep(name) {
  const g = new THREE.Group();
  const idx = parseInt(name.slice(4)) || 0, paint = JM.paint[idx % JM.paint.length];
  const add = (geo, mat, x, y, z) => { const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); g.add(m); return m; };
  add(JG.body, paint, 0, 0.85, 0);
  add(JG.hood, paint, 1.5, 1.35, 0);
  add(JG.glass, JM.glass, 0.85, 1.75, 0);
  const roof = add(JG.roof, JM.roof.ROAM, -0.6, 2.45, 0);
  if (HIGH) for (const [x, z] of [[0.8, 0.9], [0.8, -0.9], [-2.0, 0.9], [-2.0, -0.9]]) add(JG.post, JM.dark, x, 1.85, z);
  for (const [x, z] of [[1.35, 0.95], [1.35, -0.95], [-1.35, 0.95], [-1.35, -0.95]])
    add(JG.wheel, JM.dark, x, 0.42, z).rotation.x = Math.PI / 2;
  for (let k = 0; k < (HIGH ? 4 : 2); k++)     // tourists
    add(JG.head, JM.skin[(idx + k) % 4], -0.2 - (k >> 1) * 1.0, 1.75, k % 2 ? 0.45 : -0.45);
  const marker = dotSprite(STATE_COLOR.ROAM); marker.position.y = 7;
  const label = textSprite(name.slice(4), { size: 40, scale: 0.02 }); label.position.y = 11;
  g.add(marker, label);
  g.userData = { name, roof, marker, label, key: 'ROAM' };
  scene.add(g);
  pickables.push(g);
  return g;
}

// ------------------------------------------------------------------ animals
const animals = new Map();
const downRay = new THREE.Raycaster(), DOWN = new THREE.Vector3(0, -1, 0);
const RING_GEO = new THREE.RingGeometry(66, 70, 64);
function makeAnimal(a) {
  const g = new THREE.Group();
  const add = (geo, mat, x, y, z) => { const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); g.add(m); return m; };
  if (a.sp === 'leopard') {
    const fur = lambert(0xd9a441), spot = lambert(0x3b2a14);
    add(new THREE.CapsuleGeometry(0.32, 1.1, 4, 10), fur, 0, 0.75, 0).rotation.z = Math.PI / 2;
    add(new THREE.SphereGeometry(0.26, 12, 10), fur, 0.85, 0.95, 0);
    add(new THREE.CylinderGeometry(0.05, 0.07, 1.0), fur, -1.05, 0.7, 0).rotation.z = 1.1;
    const leg = new THREE.CylinderGeometry(0.07, 0.07, 0.6);
    for (const [x, z] of [[0.45, 0.18], [0.45, -0.18], [-0.45, 0.18], [-0.45, -0.18]]) add(leg, fur, x, 0.3, z);
    const sg = new THREE.SphereGeometry(0.07, 6, 4);
    for (let k = 0; k < 10; k++) add(sg, spot, -0.6 + k * 0.13, 0.95 + (k % 2) * 0.08, (k % 3 - 1) * 0.22);
    g.scale.setScalar(1.3);
  } else if (a.sp === 'elephant') {
    const skin = lambert(0x7d7774);
    add(new THREE.SphereGeometry(1, 16, 12), skin, 0, 2.2, 0).scale.set(1.8, 1.25, 1.15);
    add(new THREE.SphereGeometry(0.75, 14, 10), skin, 1.95, 2.6, 0);
    add(new THREE.CylinderGeometry(0.14, 0.25, 2.0), skin, 2.55, 1.6, 0).rotation.z = 0.25;
    const ear = new THREE.CircleGeometry(0.65, 12);
    for (const z of [0.65, -0.65]) add(ear, skin, 1.7, 2.7, z).rotation.y = Math.PI / 2;
    const leg = new THREE.CylinderGeometry(0.32, 0.32, 1.6);
    for (const [x, z] of [[1, 0.6], [1, -0.6], [-1, 0.6], [-1, -0.6]]) add(leg, skin, x, 0.8, z);
  } else {
    const fur = lambert(0x1d1a18);
    add(new THREE.SphereGeometry(0.6, 12, 10), fur, 0, 0.7, 0).scale.set(1.4, 0.9, 0.9);
    add(new THREE.SphereGeometry(0.33, 10, 8), fur, 0.9, 0.85, 0);
    add(new THREE.SphereGeometry(0.15, 8, 6), lambert(0xbfa88a), 1.2, 0.8, 0);
  }
  const ringMat = new THREE.MeshBasicMaterial({ color: 0x4fd68a, transparent: true, opacity: 0.5, side: THREE.DoubleSide });
  const ring = new THREE.Mesh(RING_GEO, ringMat);
  ring.rotation.x = -Math.PI / 2; ring.position.y = 0.6;
  scene.add(ring);
  g.userData = { name: a.n, ring, ringMat, badge: null, badgeText: '', h: 0, hx: null };
  scene.add(g);
  pickables.push(g);
  return g;
}
function animalBadge(g, text, color) {
  const u = g.userData;
  if (u.badgeText === text + color) return;
  if (u.badge) { g.remove(u.badge); disposeSprite(u.badge); }
  u.badge = textSprite(text, { size: 40, bg: color, scale: 0.022 });
  u.badge.position.y = 14; g.add(u.badge);
  u.badgeText = text + color;
}

// ------------------------------------------------------------------ message beams
const beams = [];
let lastBeam = -1;
function posOf(name) {
  const n = name.toLowerCase();
  if (n === 'ranger') return GATE ? GATE.clone().add(new THREE.Vector3(-25, 18, -20)) : null;
  const j = jeeps.get(n);
  if (j && j.visible) return j.position.clone().add(new THREE.Vector3(0, 3, 0));
  for (const [an, g] of animals) if (an.toLowerCase() === n) return g.position.clone().add(new THREE.Vector3(0, 3, 0));
  return null;
}
function arc(p0, p1) {
  const d = p0.distanceTo(p1), mid = p0.clone().lerp(p1, 0.5); mid.y += 30 + d * 0.18;
  return new THREE.QuadraticBezierCurve3(p0, mid, p1);
}
function addBeams(list) {
  const now = performance.now(), cam = camera.position.distanceTo(controls.target);
  for (const b of list) {
    if (b.id <= lastBeam) continue;
    lastBeam = b.id;
    const p0 = posOf(b.from); if (!p0) continue;
    const color = BEAM_COLOR[b.perf] || 0xffffff, phone = b.perf === 'phone';
    for (const t of b.to.slice(0, phone ? 120 : 40)) {
      const p1 = posOf(t); if (!p1) continue;
      const curve = arc(p0, p1);
      const mat = new THREE.MeshBasicMaterial({ color, transparent: true, depthTest: false, fog: false, toneMapped: false });
      let obj;
      // tubes sized to the zoom so messages stay visible from the park overview;
      // phone calls are thicker than the ranger's protocol messages
      const r = Math.min(Math.max(0.2, cam * (phone ? 0.0016 : 0.0007)), p0.distanceTo(p1) * 0.01 + 0.2);
      obj = new THREE.Mesh(new THREE.TubeGeometry(curve, phone ? 24 : 16, r, 3, false), mat);
      obj.renderOrder = 8;
      scene.add(obj);
      beams.push({ obj, born: now, life: phone ? 4500 : 2200 });
      if (phone) {     // a pulse travels from caller to receiver: the message itself
        const dot = new THREE.Sprite(new THREE.SpriteMaterial({ map: GLOW_TEX, color: 0xffc4bc, transparent: true,
          opacity: 0.45, sizeAttenuation: false, depthTest: false, depthWrite: false, fog: false }));
        dot.scale.set(0.009, 0.009, 1); dot.renderOrder = 7;
        scene.add(dot);
        beams.push({ obj: dot, born: now, life: 4500, curve, sprite: true });
      }
    }
    if (phone) {       // expanding ring around the caller
      const r = new THREE.Mesh(new THREE.RingGeometry(0.9, 1, 48),
        new THREE.MeshBasicMaterial({ color, transparent: true, side: THREE.DoubleSide, depthTest: false, fog: false }));
      r.rotation.x = -Math.PI / 2; r.position.copy(p0).setY(2); r.renderOrder = 8;
      scene.add(r);
      beams.push({ obj: r, born: now, life: 3000, grow: Math.min(900, cam * 0.35) });
    }
  }
}
function clearBeams() {
  for (const b of beams) { scene.remove(b.obj); if (!b.sprite) b.obj.geometry.dispose(); b.obj.material.dispose(); }
  beams.length = 0;
}
function updateBeams(now) {
  for (let i = beams.length - 1; i >= 0; i--) {
    const b = beams[i], k = (now - b.born) / b.life;
    if (k >= 1) { scene.remove(b.obj); if (!b.sprite) b.obj.geometry.dispose(); b.obj.material.dispose(); beams.splice(i, 1); continue; }
    b.obj.material.opacity = (b.sprite ? 0.45 : 1) * (k < 0.6 ? 1 : 1 - (k - 0.6) / 0.4);
    if (b.curve) b.obj.position.copy(b.curve.getPoint(Math.min(1, (k % 0.33) / 0.3)));
    if (b.grow) b.obj.scale.setScalar(b.grow * (0.05 + k));
  }
}

// ------------------------------------------------------------------ camera moves
let fly = null, following = null;
function flyTo(target, offset, ms = 1400) {
  following = null; $('follow').value = '';
  fly = { t0: performance.now(), ms, from: controls.target.clone(), to: target.clone(),
          cfrom: camera.position.clone(), cto: target.clone().add(offset) };
}
window.view = (which) => {
  if (which === 'overview') flyTo(new THREE.Vector3(0, 0, 1000), new THREE.Vector3(0, 15000, 10000));
  if (which === 'gate' && GATE) flyTo(GATE, new THREE.Vector3(-150, 120, 170));
};
function followJeep(name) {
  if (!name) { following = null; return; }
  const j = jeeps.get(name); if (!j || !j.visible) return;
  fly = null; following = name;
  controls.target.copy(j.position);
  camera.position.copy(j.position).add(new THREE.Vector3(-35, 22, 35));
}
$('follow').onchange = (e) => followJeep(e.target.value);
function focusAnimal(name, dist = 1) {
  const g = animals.get(name); if (!g) return;
  flyTo(g.position, new THREE.Vector3(-110, 70, 110).multiplyScalar(dist));
}

// ------------------------------------------------------------------ controls
const api = (path) => fetch(path, { method: 'POST' }).then((r) => r.json());
let paused = false, epoch = null;
const PLAY = '<svg viewBox="0 0 24 24"><path d="M6 4l14 8-14 8z" fill="currentColor"/></svg>';
const PAUSE = '<svg viewBox="0 0 24 24"><path d="M7 4v16M17 4v16"/></svg>';
$('pauseBtn').innerHTML = PAUSE;
async function run(mode) {
  const seed = $('sameSeed').checked ? '&seed=5' : '';
  resetView();
  await api(`/api/reset?mode=${mode}&jeeps=${$('jeeps').value}${seed}`);
  if (paused) togglePause();
}
for (const b of $('modeSeg').querySelectorAll('button')) b.onclick = () => run(b.dataset.mode);
const setSpeed = () => api(`/api/speed?x=${$('speed').value}&pause=${paused ? 1 : 0}`);
function togglePause() { paused = !paused; $('pauseBtn').innerHTML = paused ? PLAY : PAUSE; setSpeed(); }
$('speed').onchange = setSpeed;
$('pauseBtn').onclick = togglePause;
$('callBtn').onclick = async () => {
  const r = await api('/api/call');
  setTimeout(() => focusAnimal(r.animal, 9), 150);    // wide enough to see the calls spread
};
$('jeeps').oninput = (e) => ($('jv').textContent = e.target.value);
$('quality').value = QUALITY;
$('quality').onchange = (e) => { localStorage.setItem('yala-quality', e.target.value); location.reload(); };
$('setBtn').onclick = (e) => { e.stopPropagation(); $('settings').classList.toggle('open'); };
$('settings').onclick = (e) => e.stopPropagation();
addEventListener('click', () => $('settings').classList.remove('open'));
$('panelBtn').onclick = () => $('side').classList.toggle('hidden');
let tab = 'overview', logKind = 'events';
for (const b of $('tabs').querySelectorAll('button')) b.onclick = () => {
  tab = b.dataset.tab;
  for (const x of $('tabs').querySelectorAll('button')) x.classList.toggle('on', x === b);
  for (const p of document.querySelectorAll('.pane')) p.classList.toggle('on', p.id === 'p-' + tab);
  hudPanel(true);
};
for (const b of $('logChips').querySelectorAll('button')) b.onclick = () => {
  logKind = b.dataset.log;
  for (const x of $('logChips').querySelectorAll('button')) x.classList.toggle('on', x === b);
  hudPanel(true);
};

// A new run: drop every jeep and beam so nothing slides across the map to the gate.
function resetView() {
  for (const g of jeeps.values()) { g.visible = false; g.userData.to = null; }
  clearBeams();
  for (const t of [...$('toasts').children]) t.remove();
  following = null; $('follow').value = '';
  roadJam = false;
}

// ------------------------------------------------------------------ state sync
let S = null, lastPoll = performance.now(), pollGap = 100, lastEvent = null;
async function poll() {
  try {
    const t0 = performance.now();
    S = await (await fetch('/api/state')).json();
    pollGap = Math.min(400, Math.max(60, t0 - lastPoll)); lastPoll = t0;
    if (S.epoch !== epoch) {
      if (epoch !== null) resetView();
      epoch = S.epoch; lastEvent = null;
    }
    syncJeeps(); syncAnimals(); addBeams(S.beams); toasts(); hudTop();
  } catch (e) { window.__err = String(e && e.stack); console.warn(e); }
  setTimeout(poll, 100);
}
function syncJeeps() {
  const now = performance.now();
  for (const j of S.jeeps) {
    let g = jeeps.get(j.n);
    if (!g) {
      g = makeJeep(j.n); jeeps.set(j.n, g); g.visible = false;
      const o = document.createElement('option'); o.value = o.textContent = j.n; $('follow').appendChild(o);
    }
    const u = g.userData;
    if (!g.visible || !u.to) {        // just entered the park: appear at the gate, no sliding
      g.position.set(j.x, 0.55, j.y); g.rotation.y = -j.yaw;
      u.from = { x: j.x, z: j.y, yaw: j.yaw };
    } else {
      u.from = { x: g.position.x, z: g.position.z, yaw: -g.rotation.y };
    }
    u.to = { x: j.x, z: j.y, yaw: j.yaw };
    u.t0 = now;
    const key = j.ut ? 'TURN' : j.sp ? 'SPEED' : j.st;
    if (key !== u.key && STATE_COLOR[key]) {
      u.key = key; u.roof.material = JM.roof[key]; u.marker.material.color.setHex(STATE_COLOR[key]);
    }
    u.info = j;
    g.visible = true;
  }
  const alive = new Set(S.jeeps.map((j) => j.n));
  for (const [n, g] of jeeps) if (!alive.has(n) && g.visible) { g.visible = false; g.userData.to = null; }
}
function syncAnimals() {
  const now = performance.now();
  for (const a of S.animals) {
    let g = animals.get(a.n);
    if (!g) { g = makeAnimal(a); animals.set(a.n, g); g.position.set(a.x, 0, a.y); }
    const u = g.userData;
    u.from = { x: g.position.x, z: g.position.z }; u.to = { x: a.x, z: a.y }; u.t0 = now;
    if (u.hx !== a.x || u.hy !== a.y) {   // stand on a rock outcrop if there is one (raycast only when moved)
      downRay.set(new THREE.Vector3(a.x, 400, a.y), DOWN);
      const hit = downRay.intersectObjects(rockMeshes, false)[0];
      u.h = hit ? hit.point.y : 0; u.hx = a.x; u.hy = a.y;
    }
    g.rotation.y = -a.yaw;
    g.visible = a.st !== 'HIDDEN';
    u.ring.visible = a.st === 'VISIBLE' || a.st === 'ONROAD';
    u.ring.position.set(a.x, 0.6, a.y);
    const k = Math.min(1, a.stress / a.flee_at);
    u.ringMat.color.setHSL((1 - k) * 0.33, 0.85, 0.5);
    const txt = a.st === 'FLEEING' ? `${SYMBOL[a.sp]} ↗` :
                `${SYMBOL[a.sp]} ${a.crowd}/${a.ok}${a.st === 'ONROAD' ? ' ⛔' : ''}`;
    animalBadge(g, txt, a.st === 'FLEEING' ? 'rgba(160,30,20,.9)' : a.crowd > a.ok ? 'rgba(190,60,40,.88)' : 'rgba(30,100,60,.88)');
    u.info = a;
  }
}

// ------------------------------------------------------------------ toasts (key events only)
const TOAST_KINDS = { call: 'call', flee: 'flee', jam: '', road: '', scenario: '', report: 'award', handover: 'award' };
function toasts() {
  const ev = S.events;
  if (lastEvent === null) { lastEvent = ev.length ? ev[ev.length - 1] : 'none'; watchJams([]); return; }
  let i = ev.length; while (i > 0 && ev[i - 1] !== lastEvent && JSON.stringify(ev[i - 1]) !== JSON.stringify(lastEvent)) i--;
  const fresh = ev.slice(i).filter((e) => e.kind in TOAST_KINDS).slice(-3);
  if (ev.length) lastEvent = ev[ev.length - 1];
  watchJams(fresh);
  for (const e of fresh) {
    const el = document.createElement('div');
    el.className = 'toast ' + TOAST_KINDS[e.kind];
    el.innerHTML = `<span class="muted">${e.t}</span>&nbsp; ${e.text}`;
    $('toasts').prepend(el);
    while ($('toasts').children.length > 3) $('toasts').lastChild.remove();
    setTimeout(() => { el.style.opacity = 0; setTimeout(() => el.remove(), 450); }, 4500);
  }
}

// ------------------------------------------------------------------ HUD (cheap: top bar every poll, panel twice a second)
const setHTML = (el, html) => { if (el._h !== html) { el.innerHTML = html; el._h = html; } };
function hudTop() {
  for (const b of $('modeSeg').querySelectorAll('button')) b.classList.toggle('on', b.dataset.mode === S.mode);
  $('clock').textContent = S.clock + (S.running ? '' : ' end');
  $('prog').style.width = (100 * S.t / S.session) + '%';
  hudAnimals();
}
let animalRows = null;
function hudAnimals() {
  if (!animalRows) {          // built once, so clicks are never lost to a re-render
    animalRows = {};
    for (const a of S.animals) {
      const row = document.createElement('div');
      row.className = 'animal';
      row.innerHTML = `<div>${SPECIES[a.sp]} ${a.n.split('_')[1]}<span class="s"></span></div><div class="meter" title="stress"><u></u></div>`;
      row.onclick = () => focusAnimal(a.n);
      $('animals').appendChild(row);
      animalRows[a.n] = { s: row.querySelector('.s'), m: row.querySelector('u') };
    }
  }
  for (const a of S.animals) {
    const r = animalRows[a.n]; if (!r) continue;
    const k = Math.min(1, a.stress / a.flee_at);
    const st = { HIDDEN: 'hidden', VISIBLE: `${a.crowd}/${a.ok} jeeps`, FLEEING: 'fleeing', ONROAD: 'blocking the road' }[a.st];
    if (r.s.textContent !== st) r.s.textContent = st;
    r.m.style.width = (k * 100) + '%';
    r.m.style.background = `hsl(${Math.round((1 - k) * 120)},70%,50%)`;
  }
}
const KPI = [['peak_crowd', 'peak jeeps at an animal'], ['flee_events', 'animals fled'],
             ['speeding_trips', 'speeding trips'], ['wasted_trips', 'wasted trips'],
             ['crowded_min', 'crowded minutes'], ['jam_min', 'jeep-minutes stuck'],
             ['leopard_seen_pct', 'saw a leopard', '%'], ['messages', 'ACL messages']];
const CMP = [['jeeps', 'Jeeps in park', 0], ['peak_crowd', 'Peak jeeps at an animal', -1],
  ['flee_events', 'Animals fled', -1], ['crowded_min', 'Crowded minutes', -1],
  ['speeding_trips', 'Speeding trips', -1], ['wasted_trips', 'Wasted trips', -1],
  ['jam_min', 'Jeep-minutes stuck', -1], ['leopard_seen_pct', 'Saw a leopard (%)', 1],
  ['any_seen_pct', 'Saw any animal (%)', 1], ['messages', 'Messages exchanged', 0]];
function hudPanel(force) {
  if (!S || ($('side').classList.contains('hidden') && !force)) return;
  if (tab === 'overview') {
    setHTML($('kpis'), KPI.map(([k, l, u]) => `<div class="kpi"><b>${S.kpi[k]}${u || ''}</b><small>${l}</small></div>`).join(''));
    setHTML($('chains'), S.cascades.length ? S.cascades.slice(-3).reverse().map(chain).join('') :
      '<div class="muted">No sighting yet. Press Phone call to start one.</div>');
  } else if (tab === 'compare') {
    const R = S.results, f = R.free;
    const cell = (m, k, better) => {           // coloured against the free-for-all baseline
      const v = R[m] ? R[m][k] : '-';
      const cls = m !== 'free' && f && R[m] && better ? (better * (v - f[k]) > 0 ? 'good' : v === f[k] ? '' : 'bad') : '';
      return `<td class="${cls}">${v}</td>`;
    };
    setHTML($('cmp'), !Object.keys(R).length ? '<tr><td>Run the modes with the same scenario to compare.</td></tr>' :
      '<tr><th></th><th>Free</th><th>Central</th><th>Decentral</th></tr>' + CMP.map(([k, l, better]) =>
        `<tr><td>${l}</td>${cell('free', k, better)}${cell('coord', k, better)}${cell('peer', k, better)}</tr>`).join(''));
  } else if (tab === 'ranger') {
    setHTML($('board'), S.board.length ? S.board.slice().reverse().map((b) =>
      `<div><span class="${b.status === 'active' ? 'good' : 'bad'}">${b.status}</span> ${b.species} ${b.place}<br>` +
      `<span class="muted">host ${b.host || 'none'} · ${b.used}/${b.ok} spots · since ${b.since}</span></div>`).join('') :
      `<div class="muted">${S.mode === 'free' ? 'Not used in free-for-all mode.' : 'No sighting posted yet.'}</div>`);
    setHTML($('instr'), S.instructions.length ? S.instructions.slice().reverse().map((t) => `<div>${t}</div>`).join('') :
      `<div class="muted">${S.mode === 'free' ? 'No coordination in free-for-all mode. Drivers phone each other and race.' : 'Waiting for the first sighting.'}</div>`);
  } else {
    setHTML($('log'), logKind === 'events'
      ? S.events.slice().reverse().map((e) => `<div><span class="t">${e.t}</span><span class="k-${e.kind}">${e.text}</span></div>`).join('')
      : S.messages.slice().reverse().map((m) => `<div><span class="t">${m.t}</span><span class="p-${m.perf}">${m.perf}</span> ${m.from} → ${m.to}<br><span class="muted">${m.text}</span></div>`).join(''));
  }
}
setInterval(() => hudPanel(false), 500);
function chain(c) {
  const free = c.kind === 'phone call';
  const steps = [`<b>${c.t}</b> ${c.origin} sees ${c.species} ${c.place}`];
  if (free) {
    steps.push(`phones <b>${c.calls}</b> drivers`);
    steps.push(`<b>${c.responders.length}</b> jeeps race there, <span class="bad">${c.speeding} speeding</span>`);
  } else if (c.kind === 'local host') {
    steps.push('hosts it and posts it on the sightings board');
    steps.push(`local Contract-Net with nearby jeeps gives <b>${c.responders.length}</b> viewing slots`);
  } else {
    steps.push('reports only to Ranger Control');
    steps.push(`Contract-Net gives <b>${c.responders.length}</b> jeeps viewing slots`);
  }
  steps.push(`peak <b class="${c.peak_crowd > 3 ? 'bad' : 'good'}">${c.peak_crowd}</b> jeeps at the animal`);
  steps.push(c.fled ? `<span class="bad">animal fled at ${c.fled}</span>` : '<span class="good">animal stays calm</span>');
  steps.push(`${c.wasted} wasted trips, ${c.jam_min} jeep-min stuck`);
  return `<div class="chain ${free ? '' : 'coord'}">` + steps.map((s) => `<div>${s}</div>`).join('') + '</div>';
}

// ------------------------------------------------------------------ hover tooltip (throttled)
const ray = new THREE.Raycaster(), mouse = new THREE.Vector2();
let hoverAt = 0;
renderer.domElement.addEventListener('mousemove', (e) => {
  const now = performance.now(); if (now - hoverAt < 80) return; hoverAt = now;
  mouse.set((e.clientX / innerWidth) * 2 - 1, -(e.clientY / innerHeight) * 2 + 1);
  ray.setFromCamera(mouse, camera);
  const hit = ray.intersectObjects(pickables.filter((p) => p.visible), true)[0];
  const tip = $('tip');
  let o = hit && hit.object; while (o && !o.userData.name) o = o.parent;
  const i = o && o.userData.info; if (!i) { tip.style.display = 'none'; return; }
  tip.innerHTML = i.n.startsWith('jeep')
    ? `<b>${i.n}</b> · ${i.st}${i.pk ? ' (parked)' : ''}<br>${(i.v * 3.6).toFixed(0)} km/h${i.tg ? ' · to ' + i.tg : ''}`
    : `<b>${i.n}</b> · ${i.st}<br>stress ${i.stress}/${i.flee_at} · ${i.crowd}/${i.ok} jeeps<br>${i.place}`;
  tip.style.left = e.clientX + 14 + 'px'; tip.style.top = e.clientY + 10 + 'px'; tip.style.display = 'block';
});
renderer.domElement.addEventListener('mouseleave', () => ($('tip').style.display = 'none'));

// ------------------------------------------------------------------ jams: find them, frame them
// A jam = jeeps standing close together, chained up to `link` metres apart along the road.
function clusterAround(seed, pts, link) {
  const out = [seed], left = pts.filter((p) => p !== seed);
  for (let k = 0; k < out.length; k++) {
    for (let i = left.length - 1; i >= 0; i--) if (out[k].distanceTo(left[i]) < link) out.push(left.splice(i, 1)[0]);
  }
  return out;
}
// Fly to a jam near point p (ground coordinates); `obj` = a jeep or animal that was clicked.
function frameJam(p, obj = null) {
  const cur = camera.position.distanceTo(controls.target);
  const pts = [...jeeps.values()].filter((g) => g.visible).map((g) => g.position.clone().setY(0));
  const reach = Math.max(60, cur * 0.08);
  const seed = pts.reduce((b, q) => (q.distanceTo(p) < reach && (!b || q.distanceTo(p) < b.distanceTo(p)) ? q : b), null);
  const grp = seed ? clusterAround(seed, pts, 35) : [];
  let target, dist, elev = 0.7;
  if (grp.length >= 2) {
    const box = new THREE.Box3().setFromPoints(grp);
    const c = box.getCenter(new THREE.Vector3());
    for (const a of animals.values())                       // keep the animal in the picture
      if (a.visible && a.position.distanceTo(c) < 90) box.expandByPoint(a.position.clone().setY(0));
    target = box.getCenter(new THREE.Vector3());
    const r = box.getSize(new THREE.Vector3()).length() / 2 + 12;
    dist = THREE.MathUtils.clamp(r / Math.sin(THREE.MathUtils.degToRad(camera.fov / 2)) * 1.05, 45, 900);
    elev = 0.95;                                            // steeper view: the whole queue is visible
  } else if (obj) {
    target = obj.position.clone(); dist = 45;
  } else {
    target = p.clone(); dist = Math.min(220, cur * 0.5);
  }
  if (cur <= dist * 1.15 && cur > 30) dist = Math.max(25, cur * 0.45);   // already framed: zoom closer
  target.y = 0;
  const dir = camera.position.clone().sub(controls.target); dir.y = 0;   // keep the viewing direction
  if (dir.lengthSq() < 1) dir.set(-1, 0, 1);
  dir.normalize();
  const off = dir.multiplyScalar(dist * Math.cos(elev)).add(new THREE.Vector3(0, dist * Math.sin(elev), 0));
  flyTo(target, off, 1100);
}
const GROUND = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0);
renderer.domElement.addEventListener('dblclick', (e) => {
  mouse.set((e.clientX / innerWidth) * 2 - 1, -(e.clientY / innerHeight) * 2 + 1);
  ray.setFromCamera(mouse, camera);
  const hit = ray.intersectObjects(pickables.filter((q) => q.visible), true)[0];
  let o = hit && hit.object; while (o && !o.userData.name) o = o.parent;
  const p = o ? o.position.clone() : ray.ray.intersectPlane(GROUND, new THREE.Vector3());
  if (p) frameJam(p.setY(0), o);
});

// Auto slow-down for presenting: a new jam (crowd at an animal, or 6+ jeeps stuck together
// on a road) drops the speed to 5x and offers a click-to-view toast.
$('autoSlow').checked = localStorage.getItem('yala-autoslow') !== '0';
$('autoSlow').onchange = (e) => localStorage.setItem('yala-autoslow', e.target.checked ? '1' : '0');
let roadJam = false, jamCheck = 0;
function onJam(p, label) {
  if (!$('autoSlow').checked || paused || +$('speed').value <= 5) return;
  $('speed').value = '5'; setSpeed();
  const el = document.createElement('div');
  el.className = 'toast go';
  el.innerHTML = `<b>Jam ${label}</b>: slowed to 5×. Click to view`;
  el.onclick = () => { frameJam(p); el.remove(); };
  $('toasts').prepend(el);
  while ($('toasts').children.length > 3) $('toasts').lastChild.remove();
  setTimeout(() => { el.style.opacity = 0; setTimeout(() => el.remove(), 450); }, 9000);
}
function watchJams(fresh) {
  for (const e of fresh) {
    if (e.kind !== 'jam') continue;
    const a = S.animals.find((x) => e.text.includes(x.n));
    if (a) onJam(new THREE.Vector3(a.x, 0, a.y), `at the ${a.sp} ${a.place}`);
  }
  if (++jamCheck % 10) return;                               // road check about once a second
  let pool = S.jeeps.filter((j) => (j.st === 'ROAM' || j.st === 'GOING') && !j.pk && j.v < 0.3)
    .map((j) => new THREE.Vector3(j.x, 0, j.y));
  let big = null;
  while (pool.length) {
    const g = clusterAround(pool[0], pool, 25);
    pool = pool.filter((q) => !g.includes(q));
    if (g.length >= 6 && (!big || g.length > big.length)) big = g;
  }
  if (big && !roadJam) {
    const c = big.reduce((s, q) => s.add(q), new THREE.Vector3()).divideScalar(big.length);
    onJam(c, `on the road (${big.length} jeeps stuck)`);
  }
  roadJam = !!big;
}

// ------------------------------------------------------------------ see-through rocks
// A rock standing between the camera and what is being watched (the view centre, the jeeps
// and animals around it) fades out, so a big outcrop never hides a jam.
const _seg = new THREE.Line3(), _cp = new THREE.Vector3();
let fadeAt = 0;
function fadeRocks(now) {
  if (now - fadeAt < 150) return;
  fadeAt = now;
  const cam = camera.position, tgt = controls.target, near = cam.distanceTo(tgt) < 2500;
  const goals = [tgt];
  if (near) for (const set of [jeeps, animals]) for (const g of set.values())
    if (g.visible && g.position.distanceTo(tgt) < 160) goals.push(g.position);
  for (const m of rockMeshes) {
    const u = m.userData;
    let hide = false;
    if (near && cam.distanceTo(u.c) < cam.distanceTo(tgt) + u.r) {
      for (const p of goals) {
        _seg.set(cam, p).closestPointToPoint(u.c, true, _cp);
        if (_cp.distanceTo(u.c) < u.r) { hide = true; break; }
      }
    }
    if (hide !== !!u.faded) {
      u.faded = hide;
      m.material.transparent = hide; m.material.opacity = hide ? 0.2 : 1; m.material.depthWrite = !hide;
      m.material.needsUpdate = true;
    }
  }
}

// ------------------------------------------------------------------ render loop
function lerpAngle(a, b, k) { let d = b - a; while (d > Math.PI) d -= 2 * Math.PI; while (d < -Math.PI) d += 2 * Math.PI; return a + d * k; }
let lastFrame = 0;
function animate(now) {
  requestAnimationFrame(animate);
  if (now - lastFrame < 1000 / GFX.fps - 2) return;
  lastFrame = now;
  for (const g of jeeps.values()) {
    const u = g.userData; if (!g.visible || !u.to) continue;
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
    const k = Math.min(1, (now - fly.t0) / fly.ms), e = k * k * (3 - 2 * k);
    controls.target.lerpVectors(fly.from, fly.to, e);
    camera.position.lerpVectors(fly.cfrom, fly.cto, e);
    if (k >= 1) fly = null;
  } else if (following) {
    const g = jeeps.get(following);
    if (g && g.visible) { const d = g.position.clone().sub(controls.target); controls.target.add(d); camera.position.add(d); }
  }
  updateBeams(now);
  fadeRocks(now);
  controls.update();
  renderer.render(scene, camera);
}

// ------------------------------------------------------------------ boot
poll();                         // start syncing state while the map builds
await buildWorld();
// start at the entrance, where the first jeeps arrive
controls.target.copy(GATE); camera.position.copy(GATE).add(new THREE.Vector3(-150, 120, 170));
const qs = new URLSearchParams(location.search);
setTimeout(() => {
  if (qs.get('follow')) { $('follow').value = qs.get('follow'); followJeep(qs.get('follow')); }
  if (qs.get('focus')) { fly = null; const g = animals.get(qs.get('focus'));
    if (g) { controls.target.copy(g.position); camera.position.copy(g.position).add(new THREE.Vector3(-90, 55, 90)); } }
  if (qs.get('dist')) { const d = +qs.get('dist'), off = camera.position.clone().sub(controls.target).setLength(d);
    camera.position.copy(controls.target).add(off); }
}, 1500);
$('loading').style.opacity = 0; setTimeout(() => $('loading').remove(), 450);
requestAnimationFrame(animate);
