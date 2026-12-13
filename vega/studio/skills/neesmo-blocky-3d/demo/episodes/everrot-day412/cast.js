// Everrot "Day 412": Luca (survivor) and the moss variant, from the user's character sheet, in the blocky 3D reel look.
import * as THREE from 'three';
import * as K from '../../engine/kit.js';
import * as M from '../../engine/kit_more.js';
const { box, canvasTex, rrect, seg, ease, easeOut } = K, { shade } = M;
const glow = (c, i = .9) => new THREE.MeshLambertMaterial({ color: c, emissive: c, emissiveIntensity: i });

// ---------- Luca's faces (kit stroke weights) with the cheek scratch from the sheet ----------
const SKIN = '#e2b48c', FT = {};
function lucaTex(kind) {
  if (FT[kind]) return FT[kind];
  return FT[kind] = canvasTex(256, 256, (g, W) => {
    g.fillStyle = SKIN; g.fillRect(0, 0, W, W);
    const L = 90, R = 166, Y = 128;
    const eye = (x, y, lid = 0) => { g.fillStyle = '#1d1410'; rrect(g, x - 15, y - 22 + lid, 30, 44 - lid, 13); g.fill();
      g.fillStyle = '#fff'; g.beginPath(); g.arc(x + 5, y - 9 + lid * .5, 6, 0, 7); g.fill(); };
    const brow = (x, y, a) => { g.save(); g.translate(x, y); g.rotate(a); g.fillStyle = '#2e1c10'; rrect(g, -24, -7, 48, 14, 7); g.fill(); g.restore(); };
    const ln = (pts, w = 8) => { g.strokeStyle = '#4a2418'; g.lineWidth = w; g.lineCap = 'round'; g.beginPath(); g.moveTo(...pts[0]); if (pts.length === 3) g.quadraticCurveTo(...pts[1], ...pts[2]); else g.lineTo(...pts[1]); g.stroke(); };
    if (kind === 'focused') { eye(L, Y, 8); eye(R, Y, 8); brow(L, 92, .28); brow(R, 92, -.28); ln([[108, 186], [148, 186]]); }
    else if (kind === 'worried') { eye(L, Y); eye(R, Y); brow(L, 84, -.3); brow(R, 84, .3); ln([[106, 190], [128, 178], [150, 190]]); }
    else if (kind === 'surprised') { eye(L, Y - 4); eye(R, Y - 4); brow(L, 72, -.12); brow(R, 72, .12); g.fillStyle = '#5a1f1f'; g.beginPath(); g.ellipse(128, 190, 14, 18, 0, 0, 7); g.fill(); }
    else if (kind === 'determined') { eye(L, Y, 10); eye(R, Y, 10); brow(L, 94, .34); brow(R, 94, -.34);
      g.fillStyle = '#5a1f1f'; rrect(g, 102, 178, 52, 20, 8); g.fill(); g.fillStyle = '#fff'; g.fillRect(108, 180, 40, 7); }
    else { eye(L, Y); eye(R, Y); brow(L, 86, -.05); brow(R, 86, .05); ln([[108, 182], [128, 192], [148, 182]]); }
    g.strokeStyle = '#9a4a32'; g.lineWidth = 5; g.beginPath(); g.moveTo(186, 150); g.lineTo(214, 128); g.stroke();   // scratch
    g.beginPath(); g.moveTo(196, 158); g.lineTo(216, 142); g.stroke();
  });
}

// ---------- Luca: green field jacket over grey shirt, brown strap, dark trousers, brown boots, big backpack ----------
export function luca() {
  const P = K.person({ skin: SKIN, hair: '#3a2416', shirt: '#5c6e3c', pants: '#2c2b2e', shoe: '#7a5232' });
  const fm = new THREE.MeshLambertMaterial({ map: lucaTex('neutral') });
  P.head.children[0].material[4] = fm; P.face = k => { fm.map = lucaTex(k); };
  box(1.4, .3, .5, '#3a2416', 0, .5, .45, P.head);                          // fuller fringe like the sheet
  box(.5, 1.05, .06, '#5a5e64', 0, .62, .41, P.torso);                      // grey shirt between the jacket fronts
  box(1.42, .3, .9, '#6c7378', 0, 1.24, 0, P.torso);                        // grey collar / scarf
  const strap = box(.16, 1.75, .06, '#6a4628', 0, .62, .45, P.torso); strap.rotation.z = .72;
  box(.4, .5, .08, '#4c5e30', -.35, .9, .43, P.torso);                      // chest pocket
  for (const s of [P.legL.s, P.legR.s]) box(.3, .3, .1, '#4a4340', 0, -.4, .33, s);   // thigh pockets
  const pack = new THREE.Group(); pack.position.set(0, .7, -.68); P.torso.add(pack);
  box(1.15, 1.35, .6, '#7a5232', 0, 0, 0, pack); box(1.0, .45, .5, '#5e3e24', 0, .78, 0, pack);
  box(.7, .5, .2, '#8a6240', 0, -.2, -.36, pack); box(.24, .5, .24, '#3a7ad8', .7, -.3, 0, pack);   // water bottle
  box(.85, .28, .28, '#4a5a30', 0, -.82, 0, pack);                          // bedroll
  box(.2, .34, .12, '#2a2a2a', .18, -.05, .22, P.armR.hand);               // walkie-talkie (hidden until used)
  P.radio = P.armR.hand.children[P.armR.hand.children.length - 1]; P.radio.visible = false;
  return P;
}

// ---------- the moss variant: Luca's kind, overgrown. Pale skin, moss clumps, glowing yellow eyes ----------
function mossFace() {
  return canvasTex(256, 256, (g, W) => {
    g.fillStyle = '#c9bfa6'; g.fillRect(0, 0, W, W);
    g.fillStyle = '#6f8f2a'; for (let i = 0; i < 14; i++) { g.beginPath(); g.arc((i * 83) % W, (i * 31) % 90, 14 + (i % 3) * 8, 0, 7); g.fill(); }
    g.fillStyle = '#8a7a62'; g.fillRect(20, 200, 40, 30); g.fillRect(190, 60, 30, 40);
    for (const x of [86, 170]) { g.fillStyle = '#2a2a18'; rrect(g, x - 24, 104, 48, 40, 10); g.fill(); g.fillStyle = '#fff3a0'; rrect(g, x - 16, 112, 32, 24, 8); g.fill(); }
    g.fillStyle = '#2a2014'; rrect(g, 98, 170, 60, 52, 12); g.fill(); g.fillStyle = '#e6dcc0'; for (let i = 0; i < 4; i++) g.fillRect(104 + i * 13, 170, 8, 9);
  });
}
export function mossling() {
  const skin = '#c9bfa6';
  const P = K.person({ skin, hair: '#4a3a26', shirt: '#4e5838', pants: '#3a3530', shoe: '#5a4430' });
  const sk = K.mat(skin), fm = new THREE.MeshLambertMaterial({ map: mossFace() });
  P.head.children[0].material = [sk, sk, sk, sk, fm, sk]; P.face = () => {};
  for (const x of [-.27, .27]) box(.3, .18, .04, glow('#fff07a', 1.2), x, .02, .585, P.head);   // glow
  const moss = ['#6f8f2a', '#8fb03a', '#5a7a22'];
  const clump = (par, x, y, z, s, i) => box(.5 * s, .32 * s, .5 * s, moss[i % 3], x, y, z, par);
  [[-.4, .8, .1, 1.1], [.3, .82, -.2, 1.3], [0, .9, .3, .8], [.55, .4, .2, .7], [-.6, .3, -.2, .8]].forEach((c, i) => clump(P.head, ...c, i));
  [[-.5, 1.3, .2, 1.2], [.6, 1.25, 0, 1.3], [.2, .5, .42, .9], [-.3, .1, .4, .7], [0, .8, -.42, 1.1]].forEach((c, i) => clump(P.torso, ...c, i + 1));
  for (const a of [P.armL, P.armR]) { clump(a.s, 0, .05, 0, 1, 0); clump(a.el, 0, -.3, .1, .8, 2); }
  clump(P.legL.kn, 0, -.1, .2, .7, 1);
  P.torso.rotation.x = .3; P.armL.s.rotation.x = P.armR.s.rotation.x = -1.25;
  return P;
}

const walk = (P, ph, amp = .55, run = false) => {
  P.legL.s.rotation.x = Math.sin(ph) * amp; P.legR.s.rotation.x = -Math.sin(ph) * amp;
  P.legL.kn.rotation.x = Math.max(0, -Math.sin(ph)) * amp * 1.4; P.legR.kn.rotation.x = Math.max(0, Math.sin(ph)) * amp * 1.4;
  P.armL.s.rotation.x = -Math.sin(ph) * amp * .9; P.armR.s.rotation.x = Math.sin(ph) * amp * .9;
  if (run) { P.armL.el.rotation.x = P.armR.el.rotation.x = -1.1; P.torso.rotation.x = .28; }
  P.hips.position.y = 1.2 + Math.abs(Math.cos(ph)) * (run ? .16 : .06);
};
function skyTex(stops) { return canvasTex(64, 256, (g, W, H) => { const gr = g.createLinearGradient(0, 0, 0, H); stops.forEach(([o, c]) => gr.addColorStop(o, c)); g.fillStyle = gr; g.fillRect(0, 0, W, H); }); }
function addSky(scene, stops, z = -90) { const s = new THREE.Mesh(new THREE.PlaneGeometry(260, 110), new THREE.MeshBasicMaterial({ map: skyTex(stops), fog: false })); s.position.set(0, 30, z); scene.add(s); }
function cloud(scene, x, y, z, s, c = '#ffffff') { const g = new THREE.Group(); box(6 * s, 1.6 * s, 2.5 * s, c, 0, 0, 0, g); box(3.6 * s, 1.4 * s, 2.2 * s, c, -.6 * s, 1.1 * s, 0, g); box(2.4 * s, 1 * s, 2 * s, c, 1.8 * s, .8 * s, 0, g); g.position.set(x, y, z); scene.add(g); g.traverse(m => m.castShadow = false); return g; }
function ruin(scene, x, z, w, h, d, wall, side, seed) {
  box(w, h, d, wall, x, h / 2, z, scene);
  const fx = x - side * (w / 2 + .02);
  for (let fy = 2; fy < h - 1; fy += 2.6) for (let fz = -d / 2 + 1.4; fz <= d / 2 - 1.2; fz += 2.2) box(.12, 1.4, 1.2, (fy * 7 + fz * 3 + seed) % 5 < 2 ? '#1a1816' : '#2e3a40', fx, fy, z + fz, scene);
  for (let v = 0; v < 6; v++) box(.35, h * (.25 + (v % 3) * .2), .7 + (v % 2) * .5, ['#5f8a2a', '#4a7424', '#79a238'][v % 3], fx - side * .1, h * (.12 + (v % 3) * .1), z - d / 2 + .8 + v * (d / 6), scene);
  box(w + .4, .6, d + .4, '#5f8a2a', x, h + .1, z, scene);   // moss roof
  box(w * .4, 1.2, d * .3, '#4a7424', x + .8, h + .7, z - 1, scene);
}

// ---------- 1. overgrown street with the rusted bus, day ----------
function street(p) {
  const scene = new THREE.Scene(); scene.fog = new THREE.Fog('#b9d8e6', 30, 90);
  K.lights(scene, { sky: '#fff2d8', ground: '#5a7a3a', hemi: 1.45, sunI: 1.7, sun: '#ffe2b0', dir: [-9, 12, 7] });
  addSky(scene, [[0, '#3f8fd8'], [.6, '#8fd3ff'], [1, '#d8f0ff']]);
  cloud(scene, -14, 26, -70, 2.2); cloud(scene, 16, 30, -75, 2.8); cloud(scene, 2, 34, -80, 1.8);
  box(16, .2, 120, '#4f4d4b', 0, -.1, -40, scene);
  for (const s of [-1, 1]) box(4, .3, 120, '#77736c', s * 9, 0, -40, scene);
  for (let i = 0; i < 7; i++) box(1.6 + (i % 3), .03, 1.2 + (i % 2), '#7ab0cc', ((i * 41) % 11) - 5.5, .02, -i * 6 + 2, scene);   // puddles
  for (let i = 0; i < 34; i++) box(.7, .25 + (i % 3) * .25, .7, ['#5f8a2a', '#4a7424', '#79a238'][i % 3], ((i * 53) % 15) - 7.5, .1, -i * 2.6 + 6, scene);
  [[-1, 0, 13, '#7e786e'], [-1, -11, 19, '#6e6a64'], [-1, -22, 15, '#878070'], [1, 2, 17, '#6a6660'], [1, -10, 23, '#7e786e'], [1, -22, 14, '#726c62'], [-1, -34, 25, '#6a665e'], [1, -34, 20, '#827a6c']]
    .forEach(([s, z, h, c], i) => ruin(scene, s * 15, z, 10, h, 10, c, s, i));
  // the rusted bus, mossy roof, on the left
  const bus = new THREE.Group(); bus.position.set(-4.4, 0, -6); bus.rotation.y = .12; scene.add(bus);
  box(2.8, 2.6, 9.5, '#b8862e', 0, 1.9, 0, bus); box(2.84, .5, 9.54, '#7a5422', 0, .85, 0, bus); box(2.9, .5, 9.6, '#6f8f2a', 0, 3.35, 0, bus);
  for (let z = -3.8; z <= 3.8; z += 1.6) box(2.86, .9, 1.2, '#2a3236', 0, 2.4, z, bus);
  box(2.4, 1.0, .1, '#2a3236', 0, 2.3, 4.76, bus); box(.5, .3, .1, '#fff0c0', -.9, 1.1, 4.77, bus);
  for (const z of [-3, 3]) for (const x of [-1.45, 1.45]) box(.3, .9, .9, '#1d1d1d', x, .45, z, bus);
  box(1.2, .6, 3, '#5f8a2a', .5, 3.7, -1, bus);
  const car = M.car('#7a6a50'); car.position.set(4.2, 0, -14); car.rotation.set(0, -.7, .05); scene.add(car); box(3.2, .35, 2.1, '#5f8a2a', -.2, 2.5, 0, car);
  [[6, -4], [-6.5, -20], [6.5, -26]].forEach(([x, z], i) => { const t = K.tree(5, ['#5f8a2a', '#4a7424'][i % 2]); t.position.set(x, 0, z); t.scale.setScalar(1.5); scene.add(t); });
  const L = luca(); L.root.rotation.y = -.15; scene.add(L.root);
  const camera = new THREE.PerspectiveCamera(40, 1080 / 1920, .1, 400);
  return { scene, camera, update(t) {
    const k = seg(t, p._t0, p._t1);
    L.reset(); L.root.position.set(.6 - k * .8, 0, -1.5 + k * 3.6); walk(L, t * 6.2);
    L.head.rotation.y = Math.sin(t * .9) * .35; L.face(t > 1.6 ? 'focused' : 'neutral');
    camera.position.set(1.6 - k * .6, 1.6 + k * .3, 13 - k * 3.2); camera.lookAt(-.2, 3.6, -4);
  } };
}

// ---------- 2. the hideout: dark ruin, sun shaft, faded wing-and-leaf banner ----------
function hideout(p) {
  const scene = new THREE.Scene(); scene.background = new THREE.Color('#1e1a16');
  K.lights(scene, { sky: '#ffd9a0', ground: '#3a3228', hemi: .9, sunI: 2.1, sun: '#ffc880', dir: [9, 9, -4] });
  box(24, .3, 22, '#55504a', 0, -.15, 0, scene);
  box(24, 14, .6, '#4a4640', 0, 7, -7, scene); box(.6, 14, 22, '#4f4a44', -9, 7, 0, scene);
  // right wall: window grid open to the sun
  for (let y = 0; y < 14; y += 4.7) for (let z = -6; z < 8; z += 4.7) box(.6, .5, 4.7, '#3e3a35', 9, y, z, scene);
  for (let z = -6; z < 8; z += 4.7) box(.6, 14, .5, '#3e3a35', 9, 7, z, scene);
  const shaft = new THREE.Mesh(new THREE.BoxGeometry(3.2, 16, 3.2), new THREE.MeshBasicMaterial({ color: '#ffe6a8', transparent: true, opacity: .13, depthWrite: false }));
  shaft.position.set(4.5, 5, -1.5); shaft.rotation.z = .75; scene.add(shaft);
  const sunPool = box(5, .02, 4, '#a89060', 2.4, .02, -1, scene); sunPool.receiveShadow = false;
  // banner
  const ban = canvasTex(256, 320, (g, W, H) => { g.fillStyle = '#3e5a2a'; g.fillRect(0, 0, W, H); g.fillStyle = '#d8d0b8';
    g.save(); g.translate(128, 150); for (const s of [-1, 1]) { g.save(); g.scale(s, 1); for (let i = 0; i < 4; i++) { g.beginPath(); g.moveTo(10, -10 + i * 16); g.lineTo(100 - i * 14, -60 + i * 22); g.lineTo(90 - i * 16, -40 + i * 24); g.closePath(); g.fill(); } g.restore(); }
    g.beginPath(); g.ellipse(0, -20, 16, 42, 0, 0, 7); g.fill(); g.fillStyle = '#3e5a2a'; g.fillRect(-2, -56, 4, 70); g.restore(); });
  const bm = new THREE.Mesh(new THREE.PlaneGeometry(4, 5), new THREE.MeshLambertMaterial({ map: ban })); bm.position.set(-3.5, 6.5, -6.65); scene.add(bm);
  for (let v = 0; v < 7; v++) box(.4, 3 + (v % 3) * 2, .4, ['#5f8a2a', '#4a7424'][v % 2], 8.6, 9 - (v % 3), -6 + v * 2, scene);
  const c1 = M.crate(1.6, '#7a5a34'); c1.position.set(.2, 0, -.6); scene.add(c1);
  const c2 = M.crate(1.2, '#6a4c2c'); c2.position.set(-1.6, 0, -2.2); scene.add(c2);
  const c3 = M.crate(1.0, '#6a4c2c'); c3.position.set(-1.6, 1.25, -2.2); c3.rotation.y = .4; scene.add(c3);
  for (let i = 0; i < 10; i++) box(.5 + (i % 3) * .3, .3, .5, '#6a645a', ((i * 37) % 14) - 7, .1, ((i * 23) % 10) - 4, scene);   // rubble
  // doorway at the back left, dark
  box(3, 5.2, .1, '#0c0a08', -6.2, 2.6, -6.66, scene);
  const L = luca(); L.root.position.set(1.4, 0, 2.2); L.root.rotation.y = .35; scene.add(L.root);
  const Z = mossling(); Z.root.position.set(-6.2, 0, -6.2); scene.add(Z.root);
  const camera = new THREE.PerspectiveCamera(40, 1080 / 1920, .1, 200);
  const scare = typeof p.scareAt === 'number' ? p.scareAt : 5.0;
  return { scene, camera, update(t) {
    const k = seg(t, p._t0, p._t1), s = seg(t, scare - .3, scare + .5);
    L.reset(); L.hips.position.y = .85; L.legL.s.rotation.x = -1.0; L.legR.s.rotation.x = -.4; L.legL.kn.rotation.x = 1.5; L.legR.kn.rotation.x = 1.1;
    L.torso.rotation.x = .35 - s * .3; L.armR.s.rotation.x = -1.1 + Math.sin(t * 2) * .05; L.armR.el.rotation.x = -.6; L.radio.visible = true;
    L.head.rotation.y = .1 - easeOut(s) * .6; L.head.rotation.x = .25 - s * .3;
    L.face(t < scare - .2 ? 'worried' : 'surprised');
    // the moss variant steps out of the dark doorway and lurches forward
    const z = seg(t, scare - .9, p._t1);
    Z.root.position.set(-6.2 + z * 2.4, 0, -6.2 + z * 3.2); Z.root.rotation.y = .5;
    walk(Z, t * 5, .35); Z.armL.s.rotation.x = Z.armR.s.rotation.x = -1.25 + Math.sin(t * 7) * .1; Z.head.rotation.z = Math.sin(t * 11) * .08;
    camera.position.set(5.6 - k * .8, 4.0, 14 - k * 2.6); camera.lookAt(-1.6, 2.4, -1.8);
  } };
}

// ---------- 3. the bridge at dusk: Luca runs at camera, the infected behind, title ----------
function bridge(p) {
  const scene = new THREE.Scene(); scene.fog = new THREE.Fog('#c08a9a', 30, 110);
  K.lights(scene, { sky: '#ffc8a0', ground: '#4a4a6a', hemi: 1.35, sunI: 1.5, sun: '#ffa870', dir: [-6, 6, -10] });
  addSky(scene, [[0, '#3a3a7a'], [.45, '#8a6ab0'], [.8, '#f09a7a'], [1, '#ffd08a']], -120);
  cloud(scene, -20, 24, -100, 3.4, '#6a5a8a'); cloud(scene, 18, 30, -105, 3, '#7a6a96');
  box(300, .2, 300, '#3e5a8a', 0, -4, -60, scene);                              // river
  for (let i = 0; i < 16; i++) { const h = 10 + (i * 7) % 18; box(5, h, 5, ['#4a4a6a', '#55557a', '#3e3e5e'][i % 3], -60 + i * 8 + (i % 2) * 3, h / 2 - 4, -70 - (i % 3) * 8, scene); }
  // the deck: mossy concrete, rails, pillars
  box(7, .8, 140, '#7a766e', 0, -.4, -50, scene);
  for (const s of [-1, 1]) { box(.5, 1.2, 140, '#8a857a', s * 3.4, .6, -50, scene); for (let z = 15; z > -110; z -= 9) box(.9, .5, 3 + (z % 2), '#5f8a2a', s * 3.4, 1.3, z, scene); }
  for (let z = 10; z > -110; z -= 14) for (const s of [-1, 1]) box(1.6, 8, 1.6, '#6a665e', s * 2.6, -4.6, z, scene);
  for (let i = 0; i < 18; i++) box(.6, .2 + (i % 3) * .1, .6, ['#5f8a2a', '#79a238'][i % 2], ((i * 31) % 5) - 2.5, .05, -i * 5 + 8, scene);
  const L = luca(); scene.add(L.root);
  const Z = [mossling(), mossling(), mossling()]; Z.forEach(z => scene.add(z.root));
  const camera = new THREE.PerspectiveCamera(42, 1080 / 1920, .1, 400);
  const T = p.titleAt ?? 8.3;
  return { scene, camera, update(t) {
    const u = t - p._t0, zL = -6 + u * 4.2;
    L.reset(); L.root.position.set(0, 0, zL); walk(L, t * 11, .9, true); L.face(t > 7.6 ? 'determined' : 'surprised');
    L.head.rotation.x = -.1;
    Z.forEach((z, i) => { z.root.position.set([-1.6, 1.4, .2][i], 0, zL - 7 - i * 3.2 + Math.sin(t * 2 + i) * .3); walk(z, t * 8 + i, .6, true); z.torso.rotation.x = .4; z.armL.s.rotation.x = z.armR.s.rotation.x = -1.4; });
    camera.position.set(1.2, 2.6 + Math.sin(t * 11) * .04, zL + 8.5); camera.lookAt(-.2, 3.0, zL - 5);
  }, overlay2d(g, t) {
    const k = seg(t, T, T + .35); if (k <= 0) return;
    g.fillStyle = `rgba(10,12,8,${.55 * k})`; g.fillRect(0, 0, 1080, 1920);
    const s = K.pop(k); g.save(); g.translate(540, 860); g.scale(s, s); g.textAlign = 'center'; g.textBaseline = 'middle';
    g.font = '800 190px "Baloo 2", Baloo'; g.lineJoin = 'round';
    g.lineWidth = 34; g.strokeStyle = '#1a1408'; g.strokeText('EVERROT', 0, 0);
    const gr = g.createLinearGradient(0, -80, 0, 80); gr.addColorStop(0, '#d9f07a'); gr.addColorStop(1, '#6f8f2a'); g.fillStyle = gr; g.fillText('EVERROT', 0, 0);
    g.font = '900 54px Nunito'; g.lineWidth = 12; g.strokeText('DAY 412', 0, 150); g.fillStyle = '#ffe56b'; g.fillText('DAY 412', 0, 150);
    g.restore();
  } };
}
export const SCENES = { street, hideout, bridge };
