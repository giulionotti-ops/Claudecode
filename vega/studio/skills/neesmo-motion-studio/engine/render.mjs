// Render a piece.html (canvas, pure render(f)) to mp4 with Playwright's preinstalled Chromium + ffmpeg.
//   node render.mjs piece.html --stills 0.5 3 7        -> stills/s_<sec>.png (cwd)
//   node render.mjs piece.html out.mp4 [fromSec toSec] -> one range (silent mp4)
//   node render.mjs piece.html out.mp4 --parallel 4     -> 4 frame ranges at once, joined with concat
// The page must define globals W,H,FPS,NF, render(f), and set window.READY=true when assets are built.
// If the page defines window.EVENTS, it is written to events.json next to the output (feeds score.mjs).
import { createRequire } from 'module';
import fs from 'fs';
import path from 'path';
import { spawn, spawnSync } from 'child_process';
import { pathToFileURL } from 'url';
const require = createRequire(import.meta.url);
let chromium;
try { ({ chromium } = require('playwright')); }
catch { ({ chromium } = require(process.env.PW_PATH || '/usr/local/lib/node_modules/playwright')); }

const [pageArg, out, ...rest] = process.argv.slice(2);
const page = path.resolve(pageArg);

async function open() {
  const br = await chromium.launch();
  const pg = await br.newPage();
  pg.on('pageerror', e => { console.error('PAGE ERROR', e.message); process.exit(1); });
  await pg.goto(pathToFileURL(page).href + '?render=1');
  await pg.waitForFunction('window.READY===true', null, { timeout: 300000 });
  return { br, pg };
}
const grabber = pg => async f => Buffer.from((await pg.evaluate(f => { render(f); return document.querySelector('canvas').toDataURL('image/png'); }, f)).split(',')[1], 'base64');

if (out === '--stills') {
  const { br, pg } = await open();
  const { FPS } = await pg.evaluate(() => ({ FPS }));
  const grab = grabber(pg);
  fs.mkdirSync('stills', { recursive: true });
  for (const s of rest) fs.writeFileSync(`stills/s_${s}.png`, await grab(Math.round(+s * FPS)));
  await br.close();
} else if (rest[0] === '--parallel') {
  const n = +rest[1] || 4;
  const { br, pg } = await open();
  const { FPS, NF } = await pg.evaluate(() => ({ FPS, NF }));
  const ev = await pg.evaluate(() => window.EVENTS || null);
  if (ev) fs.writeFileSync(path.join(path.dirname(path.resolve(out)), 'events.json'), JSON.stringify(ev));
  await br.close();
  const dir = path.resolve(path.dirname(out)), parts = [];
  await Promise.all([...Array(n)].map((_, i) => new Promise((res, rej) => {
    const a = Math.round(NF * i / n) / FPS, b = Math.round(NF * (i + 1) / n) / FPS, p = path.join(dir, `part${i}.mp4`);
    parts.push(p);
    const c = spawn('node', [new URL(import.meta.url).pathname, page, p, String(a), String(b), '--exact'], { stdio: 'inherit' });
    c.on('close', code => code ? rej(new Error('part ' + i)) : res());
  })));
  const list = path.join(dir, 'concat.txt');
  fs.writeFileSync(list, parts.sort().map(p => `file '${p}'`).join('\n'));
  spawnSync('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', list, '-c', 'copy', out], { stdio: 'inherit' });
  parts.forEach(p => fs.unlinkSync(p)); fs.unlinkSync(list);
} else {
  const { br, pg } = await open();
  const { FPS: fps, NF: nf } = await pg.evaluate(() => ({ FPS, NF }));
  const ev = await pg.evaluate(() => window.EVENTS || null);
  if (ev) fs.writeFileSync(path.join(path.dirname(path.resolve(out)), 'events.json'), JSON.stringify(ev));
  const grab = grabber(pg);
  const [a, b] = rest.filter(x => !x.startsWith('--')).map(Number);
  const f0 = a ? Math.round(a * fps) : 0, f1 = b ? Math.round(b * fps) : nf;
  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'png', '-i', '-',
    '-c:v', 'libx264', '-crf', '16', '-pix_fmt', 'yuv420p', out], { stdio: ['pipe', 'inherit', 'inherit'] });
  for (let f = f0; f < f1; f++) {
    if (!ff.stdin.write(await grab(f))) await new Promise(r => ff.stdin.once('drain', r));
    if (f % 60 === 0) console.log('frame', f);
  }
  ff.stdin.end(); await new Promise(r => ff.on('close', r));
  await br.close();
}
