// Design sheet for the blocky-3D style: cast in 3/4 view, the lead's face set, props, palette.
// sheet.html?sheet=/episodes/<ep>/sheet.js  (a module exporting SHEET = {title, cast:[{name, make}], props:[...], palette:[...]})
// Without ?sheet it shows the stock kit. Exposes window.READY; tools/sheet.mjs saves the PNG.
import * as THREE from 'three';
import * as K from './kit.js';
import * as M from './kit_more.js';
const W = 1600, H = 2400, Q = new URLSearchParams(location.search);
await Promise.all(['900 40px Nunito', '800 40px Nunito'].map(f => document.fonts.load(f)));
const { SHEET } = Q.get('sheet') ? await import(Q.get('sheet')) : { SHEET: {
  title: 'Blocky 3D · stock kit',
  cast: [
    { name: 'hero', make: () => K.person({}) },
    { name: 'friend', make: () => K.person({ skin: '#8d5a3b', hair: null, cap: '#1f2a66', shirt: '#f08a24', pants: '#2a2a2a' }) },
    { name: 'kid', make: () => M.kid({}) },
    { name: 'elder', make: () => M.elder({}) },
    { name: 'dog', make: () => M.critter({}) },
    { name: 'cat', make: () => M.critter({ fur: '#5a5a66', belly: '#e9e9f0', ear: 'up', tail: 'up', size: .8, face: 'smug' }) },
  ],
  props: [['sofa', () => K.sofa()], ['table', () => M.table()], ['chair', () => M.chair()], ['lamp', () => M.lamp()],
    ['crate', () => M.crate(1.4)], ['plant', () => M.plant()], ['bed', () => M.bed()], ['door', () => M.door()],
    ['car', () => M.car()], ['house', () => M.house()], ['tree', () => K.tree()], ['coin', () => K.coin('1')],
    ['phone', () => K.phoneMesh(K.canvasTex(64, 128, g => { g.fillStyle = '#3ad37a'; g.fillRect(0, 0, 64, 128); }))],
    ['cup', () => M.cup()], ['sign', () => M.sign('OPEN')]].map(([name, make]) => ({ name, make })),
  palette: ['#22a597', '#f08a24', '#d93a54', '#6c4bd1', '#ffd23f', '#33c26b', '#2a1f6e', '#f2c39b', '#8d5a3b', '#1d1d1d'],
} };
const gl = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
gl.setPixelRatio(1); gl.setSize(W, H, false); gl.shadowMap.enabled = true; gl.shadowMap.type = THREE.PCFSoftShadowMap;
gl.outputColorSpace = THREE.SRGBColorSpace; gl.setScissorTest(true);
const out = document.getElementById('out'), g = out.getContext('2d');
g.fillStyle = '#f6f1e7'; g.fillRect(0, 0, W, H);
const labels = [];
// one object in its own little stage, framed 3/4 from the front
function cell(obj, x, y, w, h, bg = '#ffe9a8', label = '') {
  const scene = new THREE.Scene(); scene.background = new THREE.Color(bg);
  K.lights(scene, { sky: '#fff1e0', ground: '#b9a6d8', hemi: 1.6, sunI: 1.6, dir: [4, 10, 8] });
  const o = obj.root || obj; scene.add(o);
  const b = new THREE.Box3().setFromObject(o), s = b.getSize(new THREE.Vector3()), c = b.getCenter(new THREE.Vector3());
  K.box(60, .2, 60, new THREE.Color(bg).offsetHSL(0, 0, -.08).getStyle(), 0, b.min.y - .1, 0, scene);
  const cam = new THREE.PerspectiveCamera(30, w / h, .1, 400), r = Math.max(s.y, (s.x * .85 + s.z * .5) * h / w, s.z * .6) * .5;
  const dist = r / Math.tan(THREE.MathUtils.degToRad(15)) * 1.25;
  cam.position.set(c.x + dist * .5, c.y + dist * .28, c.z + dist * .82); cam.lookAt(c);
  const yy = H - y - h; gl.setViewport(x, yy, w, h); gl.setScissor(x, yy, w, h); gl.render(scene, cam);
  labels.push([label, x + w / 2, y + h - 16]);
}
const head = (text, y) => { g.fillStyle = '#1d1d1d'; g.font = '900 44px Nunito'; g.textAlign = 'left'; g.fillText(text, 40, y); };
// title
head(SHEET.title || 'Design sheet', 70);
// cast row(s)
const cast = SHEET.cast || [], cw = Math.floor((W - 80) / Math.min(4, cast.length || 1));
head('CAST', 140);
cast.forEach((c, i) => cell(c.make(), 40 + (i % 4) * cw, 160 + Math.floor(i / 4) * 430, cw - 16, 410, '#ffe9a8', c.name));
let y = 160 + Math.ceil(cast.length / 4) * 430 + 60;
// faces of the lead
if (cast[0]) {
  head('FACES · ' + cast[0].name, y); y += 20;
  const fw = Math.floor((W - 80) / K.FACE_KINDS.length);
  K.FACE_KINDS.forEach((f, i) => { const P = cast[0].make(); P.face?.(f); const hd = P.head; hd.parent.remove(hd); hd.position.set(0, 0, 0); cell(hd, 40 + i * fw, y, fw - 12, 230, '#cfe8ff', f); });
  y += 290;
}
// props
const props = SHEET.props || [], PC = props.length > 12 ? 5 : 4, pw = Math.floor((W - 80) / PC);
head('PROPS', y); y += 20;
props.forEach((p, i) => cell(p.make(), 40 + (i % PC) * pw, y + Math.floor(i / PC) * 250, pw - 14, 236, '#e6f5d8', p.name));
y += Math.ceil(props.length / PC) * 250 + 50;
gl.setScissorTest(false);
g.drawImage(gl.domElement, 0, 0, W, H, 0, 0, W, H);
// redraw the paper around the cells (the renderer cleared only scissored cells, but copy brings black elsewhere)
g.textAlign = 'center'; g.font = '800 26px Nunito';
for (const [t, x, yy] of labels) { if (!t) continue; const w = g.measureText(t).width + 26; g.fillStyle = 'rgba(29,29,29,.78)'; K.rrect(g, x - w / 2, yy - 24, w, 34, 10); g.fill(); g.fillStyle = '#fff'; g.fillText(t, x, yy); }
if (SHEET.palette?.length) {
  head('PALETTE', y); const n = SHEET.palette.length, sw = Math.min(140, (W - 80) / n);
  SHEET.palette.forEach((c, i) => { g.fillStyle = c; K.rrect(g, 40 + i * sw, y + 20, sw - 10, 80, 14); g.fill(); g.fillStyle = '#1d1d1d'; g.font = '800 18px Nunito'; g.fillText(c, 40 + i * sw + (sw - 10) / 2, y + 124); });
}
window.SHEET_H = Math.min(H, y + (SHEET.palette?.length ? 160 : 20)); window.READY = true;
