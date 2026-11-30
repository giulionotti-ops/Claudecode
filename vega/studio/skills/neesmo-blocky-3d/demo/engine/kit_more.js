// More blocky-3D builders in the same look as kit.js: new characters, creatures and props.
// Rules (keep them for anything new): every solid is box() (rounded toy bevel, flat Lambert colour);
// origin at the floor, centred; 1 unit ≈ 30 cm (an adult stands 3.3); 2-4 flat colours per object,
// shades made with offsetHSL, never textures except faces, screens and labels (canvasTex);
// heads are boxes with a canvas face on the front; parts sit in Groups at their pivot so they can be posed.
import * as THREE from 'three';
import { box, mat, canvasTex, rrect, fitText, person, faceMaterial, geo } from './kit.js';

export const shade = (c, l = -.08) => new THREE.Color(c).offsetHSL(0, 0, l).getStyle();

// ---------- characters ----------
// Child: same rig as person(), smaller body, bigger head (reads as a kid at any distance).
export function kid(o = {}) {
  const P = person({ shirt: '#ff7a59', pants: '#3a6ea5', ...o });
  P.root.scale.setScalar(.72); P.head.scale.setScalar(1.25); return P;
}
// Grandparent: grey hair, moustache, optional cane in the right hand.
export function elder(o = {}) {
  const P = person({ hair: '#d9d9d9', shirt: '#8a6fb5', pants: '#4a4a5a', shoe: '#5a3a2a', skin: '#e9b48f', ...o });
  box(.7, .14, .1, o.hair || '#d9d9d9', 0, -.22, .6, P.head);
  if (o.cane !== false) { const c = box(.12, 1.9, .12, '#6b4426', 0, -.95, .15, P.armR.hand); c.position.y = -.9; }
  P.torso.rotation.x = .08; return P;
}
// Four-legged creature (dog, cat, fox, bear...). Origin at floor; length ≈ 2.6.
// o: {fur, belly, ear: 'up'|'flop'|'round', tail: 'up'|'down'|'bush', face, size}
export function critter(o = {}) {
  const C = { fur: '#d9944a', belly: '#f4e1c1', ear: 'flop', tail: 'up', face: 'happy', size: 1, ...o };
  const root = new THREE.Group(), body = new THREE.Group(); body.position.y = 1.0; root.add(body);
  box(1.1, .9, 2.0, C.fur, 0, 0, 0, body); box(.9, .2, 1.6, C.belly, 0, -.42, 0, body);
  const legs = [[-.35, .7], [.35, .7], [-.35, -.7], [.35, -.7]].map(([x, z]) => {
    const g = new THREE.Group(); g.position.set(x, -.35, z); body.add(g);
    box(.34, .7, .34, C.fur, 0, -.3, 0, g); box(.38, .14, .44, C.belly, 0, -.62, .04, g); return g;
  });
  const neck = new THREE.Group(); neck.position.set(0, .45, 1.0); body.add(neck);
  const head = new THREE.Group(); head.position.set(0, .35, .2); neck.add(head);
  const furM = mat(C.fur), faceM = faceMaterial(C.face, C.fur);
  const hm = new THREE.Mesh(geo(1.0, .9, .85), [furM, furM, furM, furM, faceM, furM]); hm.castShadow = hm.receiveShadow = true; head.add(hm);
  box(.46, .3, .3, C.belly, 0, -.25, .5, head); box(.18, .12, .1, '#2a1a12', 0, -.12, .66, head);
  for (const s of [-1, 1]) {
    if (C.ear === 'up') { const e = box(.24, .4, .14, C.fur, s * .32, .58, -.1, head); e.rotation.z = -s * .15; }
    else if (C.ear === 'round') box(.3, .3, .14, C.fur, s * .38, .5, -.1, head);
    else { const e = box(.18, .5, .34, shade(C.fur, -.1), s * .56, .1, -.05, head); e.rotation.z = s * .2; }
  }
  const tail = new THREE.Group(); tail.position.set(0, .25, -1.0); body.add(tail);
  const tl = C.tail === 'bush' ? box(.4, .4, 1.0, C.fur, 0, 0, -.45, tail) : box(.16, .16, .8, C.fur, 0, 0, -.38, tail);
  if (C.tail === 'bush') box(.42, .42, .3, C.belly, 0, 0, -.95, tail);
  tail.rotation.x = C.tail === 'down' ? .6 : -.7;
  root.scale.setScalar(C.size);
  return {
    root, body, head, neck, tail, legs, C,
    face(kind) { faceM.map = faceMaterial(kind, C.fur).map; },
    walk(t, speed = 1) { const a = Math.sin(t * 8 * speed) * .5; legs[0].rotation.x = legs[3].rotation.x = a; legs[1].rotation.x = legs[2].rotation.x = -a; body.position.y = 1.0 + Math.abs(Math.sin(t * 8 * speed)) * .06; tail.rotation.y = Math.sin(t * 10) * .4; },
    sit() { body.rotation.x = -.45; body.position.y = 1.15; legs[2].rotation.x = legs[3].rotation.x = 1.1; legs[0].rotation.x = legs[1].rotation.x = .45; },
  };
}

// ---------- props ----------
export function table(w = 3.2, d = 1.6, h = 1.9, c = '#a0663a') {
  const g = new THREE.Group(); box(w, .2, d, c, 0, h, 0, g);
  for (const x of [-1, 1]) for (const z of [-1, 1]) box(.2, h, .2, shade(c), x * (w / 2 - .2), h / 2, z * (d / 2 - .2), g); return g;
}
export function chair(c = '#e8384f') {
  const g = new THREE.Group(); box(1.2, .2, 1.2, c, 0, 1.2, 0, g); box(1.2, 1.3, .2, c, 0, 1.95, -.5, g);
  for (const x of [-1, 1]) for (const z of [-1, 1]) box(.16, 1.2, .16, shade(c, -.15), x * .48, .6, z * .48, g); return g;
}
export function lamp(shadeCol = '#ffd23f', on = true) {
  const g = new THREE.Group(); box(.8, .12, .8, '#2a2a33', 0, .06, 0, g); box(.12, 2.6, .12, '#2a2a33', 0, 1.36, 0, g);
  box(1.0, .7, 1.0, on ? new THREE.MeshLambertMaterial({ color: shadeCol, emissive: shadeCol, emissiveIntensity: .45 }) : shadeCol, 0, 2.8, 0, g);
  if (on) { const l = new THREE.PointLight(shadeCol, 6, 8); l.position.y = 2.6; g.add(l); } return g;
}
export function crate(s = 1, c = '#c9893f') {
  const g = new THREE.Group(); box(s, s, s, c, 0, s / 2, 0, g);
  for (const y of [.12, .88]) box(s * 1.02, s * .1, s * 1.02, shade(c, -.12), 0, s * y, 0, g); return g;
}
export function cup(c = '#ffffff', drink = '#6b3b1f') {
  const g = new THREE.Group(); box(.36, .44, .36, c, 0, .22, 0, g); box(.28, .02, .28, drink, 0, .43, 0, g); box(.08, .24, .18, c, .22, .22, 0, g); return g;
}
export function plant(pot = '#d9693a', leaf = '#4fbf4a') {
  const g = new THREE.Group(); box(.8, .7, .8, pot, 0, .35, 0, g); box(.9, .14, .9, shade(pot, -.1), 0, .72, 0, g);
  [[0, 1.3, 0, .5, 1.0], [-.3, 1.1, .1, .4, .7], [.3, 1.05, -.1, .4, .6]].forEach(([x, y, z, w, h], i) => { const b = box(w, h, .2, i ? shade(leaf, .06) : leaf, x, y, z, g); b.rotation.z = x * -1.2; }); return g;
}
export function bed(c = '#5aa0e8') {
  const g = new THREE.Group(); box(3, .7, 5, '#a0663a', 0, .35, 0, g); box(2.8, .4, 4.6, '#ffffff', 0, .9, 0, g);
  box(2.8, .45, 3.0, c, 0, 1.0, .8, g); box(1.8, .4, .9, '#f4f1ea', 0, 1.25, -1.8, g); box(3, 1.8, .3, '#8a5530', 0, .9, -2.5, g); return g;
}
export function door(c = '#c0573a') {
  const g = new THREE.Group(); box(2.2, 4.2, .3, '#f4f1ea', 0, 2.1, 0, g); box(1.8, 3.9, .32, c, 0, 1.95, .02, g);
  box(.16, .16, .2, '#ffd23f', .65, 1.9, .2, g); return g;
}
export function car(c = '#e8384f') {
  const g = new THREE.Group(); box(4.6, 1.1, 2.2, c, 0, .95, 0, g); box(2.6, 1.0, 2.0, c, -.2, 1.95, 0, g);
  const glass = new THREE.MeshLambertMaterial({ color: '#9fd8ff' });
  box(2.4, .8, 2.04, glass, -.2, 1.98, 0, g); box(.2, .3, .5, '#fff6d5', 2.3, 1.1, .6, g); box(.2, .3, .5, '#fff6d5', 2.3, 1.1, -.6, g);
  for (const x of [-1.5, 1.5]) for (const z of [-1, 1]) { const w = new THREE.Mesh(new THREE.CylinderGeometry(.48, .48, .4, 20), mat('#1d1d1d')); w.rotation.x = Math.PI / 2; w.position.set(x, .48, z * 1.05); w.castShadow = true; g.add(w); box(.3, .3, .42, '#cfcfcf', x, .48, z * 1.05, g); }
  return g;
}
export function house(wall = '#f4b183', roof = '#c0392b') {
  const g = new THREE.Group(); box(6, 4.5, 5, wall, 0, 2.25, 0, g);
  const r = new THREE.Mesh(new THREE.CylinderGeometry(0, 4.6, 2.4, 4, 1), mat(roof)); r.rotation.y = Math.PI / 4; r.position.y = 5.7; r.scale.z = .85; r.castShadow = true; g.add(r);
  const d = door('#8a4a2a'); d.scale.setScalar(.8); d.position.set(0, 0, 2.5); g.add(d);
  for (const x of [-1.9, 1.9]) { box(1.2, 1.2, .2, '#9fd8ff', x, 2.6, 2.5, g); box(1.4, .16, .3, '#ffffff', x, 1.95, 2.55, g); }
  box(.7, 1.4, .7, shade(roof, -.1), 1.6, 6.2, -.6, g); return g;
}
// Sign / screen / label with text, always flat colour + Nunito 900.
export function sign(text = 'OPEN', bg = '#ffd23f', ink = '#1d1d1d', w = 2.4, h = 1.0) {
  const t = canvasTex(512, Math.round(512 * h / w), (g, W, H) => { g.fillStyle = bg; rrect(g, 0, 0, W, H, 28); g.fill(); g.fillStyle = ink; g.textAlign = 'center'; g.textBaseline = 'middle'; fitText(g, text, W - 60, H * .6); g.fillText(text, W / 2, H / 2 + 4); });
  const g = new THREE.Group(); box(w + .16, h + .16, .14, '#1d1d1d', 0, 0, -.08, g);
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshLambertMaterial({ map: t })); m.position.z = .01; g.add(m); return g;
}
