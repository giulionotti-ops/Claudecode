// Story cast + sets for "survivor-ruins": an original scavenger, an original fungal infected, an overgrown city.
import * as THREE from 'three';
import * as K from '../../engine/kit.js';
import * as M from '../../engine/kit_more.js';
const { box, canvasTex, rrect, seg, ease } = K, { shade } = M;

// ---------- Wren: scavenger, orange beanie, patched green parka, big backpack, goggles, pipe wrench ----------
export function wren() {
  const P = K.person({ skin: '#c98d62', hair: '#2b1d14', shirt: '#4f6b3a', pants: '#5a4a3a', shoe: '#3a2a20', cap: null });
  const H = P.head;
  box(1.36, .4, 1.26, '#e8742c', 0, .66, 0, H); box(1.38, .14, 1.28, shade('#e8742c', -.12), 0, .46, 0, H);   // beanie
  box(.3, .3, .3, '#e8742c', 0, .98, 0, H);
  box(1.3, .2, .12, '#2a2a2a', 0, .28, .6, H); for (const x of [-.3, .3]) box(.34, .26, .14, '#7fd0d8', x, .28, .63, H);   // goggles on forehead
  box(1.42, 1.3, .9, '#4f6b3a', 0, .6, 0, P.torso);                            // parka over shirt
  box(.36, .36, .92, '#7a8c4a', -.4, .25, 0, P.torso); box(.3, .26, .92, '#a8573a', .38, .95, 0, P.torso);   // patches
  box(1.5, .3, 1.0, '#c74b3a', 0, 1.25, 0, P.torso);                           // red scarf
  const pack = new THREE.Group(); pack.position.set(0, .7, -.7); P.torso.add(pack);
  box(1.1, 1.3, .6, '#8a6a3a', 0, 0, 0, pack); box(1.0, .4, .5, '#6a5030', 0, .75, 0, pack);
  box(.9, .3, .3, '#3c5a8a', 0, -.75, .05, pack);                              // bedroll
  box(.14, 1.1, .14, '#9aa0a6', 0, -.55, .18, P.armR.hand);                    // pipe wrench
  box(.36, .2, .2, '#9aa0a6', 0, -1.1, .18, P.armR.hand);
  return P;
}

// ---------- Sporeling: original fungal infected. Grey-green skin, moss, glowing caps, empty glowing eyes ----------
function sporeFace(skin) {
  return canvasTex(256, 256, (g, W) => {
    g.fillStyle = skin; g.fillRect(0, 0, W, W);
    g.fillStyle = '#5d6b3c'; for (let i = 0; i < 26; i++) { g.beginPath(); g.arc((i * 71) % W, (i * 37) % W, 8 + (i % 4) * 5, 0, 7); g.fill(); }   // moss blotches
    for (const x of [90, 166]) { g.fillStyle = '#1a1f10'; rrect(g, x - 20, 108, 40, 40, 12); g.fill(); g.fillStyle = '#d7ff5a'; g.beginPath(); g.arc(x, 128, 9, 0, 7); g.fill(); }
    g.fillStyle = '#1a1f10'; rrect(g, 92, 178, 72, 26, 10); g.fill(); g.fillStyle = '#e6e0c8'; for (let i = 0; i < 5; i++) g.fillRect(98 + i * 13, 180, 8, 10);
  });
}
const glow = c => new THREE.MeshLambertMaterial({ color: c, emissive: c, emissiveIntensity: .7 });
export function sporeling() {
  const skin = '#8f9a7a';
  const P = K.person({ skin, hair: null, shirt: '#5a5f6a', pants: '#3e3a36', shoe: '#2a2622' });
  const sk = K.mat(skin), fm = new THREE.MeshLambertMaterial({ map: sporeFace(skin) });
  P.head.children[0].material = [sk, sk, sk, sk, fm, sk];
  P.face = () => {};
  // caps: flat stacked boxes (stay inside the box rule), glowing undersides
  const cap = (parent, x, y, z, s, c = '#b07a4a') => { box(.24 * s, .34 * s, .24 * s, '#e6dcc0', x, y, z, parent); box(.5 * s, .07 * s, .5 * s, glow('#d7ff5a'), x, y + .2 * s, z, parent); box(.62 * s, .2 * s, .62 * s, c, x, y + .32 * s, z, parent); box(.36 * s, .14 * s, .36 * s, shade(c, .08), x, y + .46 * s, z, parent); };
  cap(P.head, -.28, .62, .1, 1.3); cap(P.head, .33, .6, -.2, 1); cap(P.head, .05, .58, -.45, .8); cap(P.head, .62, .2, .1, .7);
  cap(P.torso, -.7, 1.3, 0, 1.1); cap(P.torso, .5, .9, .42, .7); cap(P.torso, .2, 1.35, -.3, .9);
  box(.8, .5, .1, '#5d6b3c', -.2, .4, .41, P.torso); box(.5, .3, .1, '#5d6b3c', .3, .1, -.41, P.torso);   // moss
  box(.4, .2, .44, '#5d6b3c', 0, -.1, 0, P.armL.el); box(.3, .12, .46, '#4a4f58', 0, -.3, 0, P.armR.el);   // torn sleeve
  // hunched, arms reaching
  P.torso.rotation.x = .35; P.head.rotation.x = -.25; P.head.rotation.z = .18;
  P.armL.s.rotation.x = P.armR.s.rotation.x = -1.2; P.armR.s.rotation.z = .25;
  return P;
}

// ---------- the ruined, overgrown street at dusk ----------
function ruins(p, ctx) {
  const scene = new THREE.Scene(); scene.background = new THREE.Color('#e9925a'); scene.fog = new THREE.Fog('#d98a62', 18, 60);
  K.lights(scene, { sky: '#ffd2a0', ground: '#4f6b3a', hemi: 1.3, sunI: 1.5, sun: '#ffb070', dir: [-8, 7, 6] });
  const sky = new THREE.Mesh(new THREE.PlaneGeometry(200, 80), new THREE.MeshBasicMaterial({ map: canvasTex(64, 256, (g, W, H) => { const gr = g.createLinearGradient(0, 0, 0, H); gr.addColorStop(0, '#5a4a8a'); gr.addColorStop(.55, '#e9925a'); gr.addColorStop(1, '#ffd08a'); g.fillStyle = gr; g.fillRect(0, 0, W, H); }), fog: false }));
  sky.position.set(0, 25, -70); scene.add(sky);
  box(16, .2, 120, '#5a5856', 0, -.1, -40, scene);                         // cracked road
  for (const s of [-1, 1]) box(4, .3, 120, '#7a7670', s * 9, 0, -40, scene);   // sidewalks
  for (let i = 0; i < 18; i++) { const c = box(.4 + (i % 3) * .3, .02, 2 + (i % 4), '#3e3c3a', ((i * 37) % 13) - 6.5, .01, -i * 4.5 + 4, scene); c.rotation.y = i * .7; }
  for (let i = 0; i < 26; i++) box(.8, .25 + (i % 3) * .2, .8, ['#5f8a3a', '#4f7a32', '#76a046'][i % 3], ((i * 53) % 15) - 7.5, .1, -i * 3.3 + 4, scene);   // weeds through asphalt
  // buildings: dark broken windows, vines, one collapsed corner
  for (const side of [-1, 1]) for (let i = 0; i < 6; i++) {
    const h = 10 + ((i * 5 + (side > 0 ? 2 : 0)) % 4) * 4, z = 2 - i * 11, x = side * 15;
    const wall = ['#8a7a6a', '#7a6e66', '#9a8670'][i % 3];
    box(10, h, 9, wall, x, h / 2, z, scene);
    for (let fy = 2; fy < h - 1; fy += 2.6) for (let fz = -3; fz <= 3; fz += 2.2) { const broken = (fy * 7 + fz * 3 + i) % 5 < 2; box(.2, 1.4, 1.2, broken ? '#1d1a18' : '#3a4a52', x - side * 5.02, fy, z + fz, scene); }
    for (let v = 0; v < 5; v++) box(.3, h * (.3 + (v % 3) * .2), .6 + (v % 2) * .5, ['#4f7a32', '#3f6a2a'][v % 2], x - side * 5.1, h * (.15 + (v % 3) * .1), z - 3.5 + v * 1.8, scene);   // vines
    box(10.4, .5, 9.4, shade(wall, -.15), x, h, z, scene);
    if (i === 2) { const r = box(4, 3, 4, shade(wall, -.1), x - side * 3, 1.5, z + 6, scene); r.rotation.set(.3, .5, side * .4); }   // rubble
  }
  // trees bursting through, wrecked cars
  [[-6, -6], [6.5, -18], [-5.5, -30], [7, -40]].forEach(([x, z], i) => { const t = K.tree(5 + i % 2, ['#5f8a3a', '#4f7a32'][i % 2]); t.position.set(x, 0, z); t.scale.setScalar(1.4); scene.add(t); });
  const wreck = (x, z, ry, c) => { const car = M.car(c); car.position.set(x, 0, z); car.rotation.set(0, ry, .06); scene.add(car); box(3.4, .3, 2.2, '#5f8a3a', 0, 2.5, 0, car); return car; };
  const cover = wreck(-1.8, 2.5, .25, '#8a4a32'); wreck(3.5, -9, -.6, '#4a6a7a'); wreck(-4, -22, 1.2, '#7a7a5a');
  // traffic light bent over
  const pole = new THREE.Group(); box(.25, 6, .25, '#3a3a3a', 0, 3, 0, pole); box(.6, 1.6, .5, '#2a2a2a', .4, 6, 0, pole); pole.position.set(5.8, 0, -3); pole.rotation.z = .35; scene.add(pole);
  // spores: glowing motes drifting
  const motes = [...Array(60)].map((_, i) => { const m = box(.08, .08, .08, glow('#d7ff5a'), ((i * 29) % 16) - 8, (i * 13) % 6 + .5, -((i * 17) % 30) + 4, scene); m.castShadow = false; return m; });
  const W = wren(); W.root.position.set(-1.4, 0, 5.2); W.root.rotation.y = .5; scene.add(W.root);
  const S = sporeling(); S.root.position.set(4.5, 0, -6); S.root.rotation.y = -.9; scene.add(S.root);
  const camera = new THREE.PerspectiveCamera(42, 1080 / 1920, .1, 400);
  return {
    scene, camera, update(t) {
      const k = ease(seg(t, p._t0, p._t1));
      camera.position.set(-5 + k * 1.0, 4.2 - k * .3, 22 - k * 2.0); camera.lookAt(1.2, 2.6, -2);
      // Wren crouches behind the car, peeks
      W.reset(); W.hips.position.y = .75; W.legL.s.rotation.x = W.legR.s.rotation.x = -1.1; W.legL.kn.rotation.x = W.legR.kn.rotation.x = 1.6;
      W.torso.rotation.x = .25; W.head.rotation.y = .5 + Math.sin(t * 1.2) * .08; W.armR.s.rotation.x = -.6;
      W.face(t > (p.scareAt ?? 1e9) ? 'surprised' : 'neutral');
      // Sporeling shambles toward camera, twitching
      const step = t * 2.4; S.root.position.z = -6 + k * 3; S.root.position.x = 4.5 - k * 1.2;
      S.legL.s.rotation.x = Math.sin(step) * .4; S.legR.s.rotation.x = -Math.sin(step) * .4;
      S.head.rotation.z = .18 + Math.sin(t * 9) * .06 * (Math.sin(t * 1.7) > .6 ? 1 : 0);
      motes.forEach((m, i) => { m.position.y = ((i * 13) % 6 + .5 + t * .25 + i) % 6.5 + .3; m.position.x += Math.sin(t + i) * .002; });
    },
  };
}
export const SCENES = { ruins };
