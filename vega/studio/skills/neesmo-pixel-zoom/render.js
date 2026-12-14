// Pixel Zoom frame renderer.
// Usage: node render.js <scene.html> <frames> <outdir> [fps=24]
// Serves the html's folder, this skill folder and a pixi.js fallback over http, draws frame i at t=i/fps via window.frameAt(t)
// (returns a PNG dataURL, 540x960) and writes <outdir>/f0000.png ... Page must set window.ready (Promise).
// ~300 frames take ~30 s headless. Upscale to 1080x1920 in encode.sh.
const path = require('path'), fs = require('fs'), http = require('http');
let chromium;
for (const m of ['playwright', '/root/.npm/_npx/9833c18b2d85bc59/node_modules/playwright', '/root/glazier-40k/pixel-test/node_modules/playwright']) {
  try { ({ chromium } = require(m)); break; } catch (e) {}
}
if (!chromium) { console.error('playwright not found: npm i playwright (or export NODE_PATH)'); process.exit(1); }
(async () => {
  const [html, framesA, out, fpsA] = process.argv.slice(2);
  if (!html || !framesA || !out) { console.error('usage: node render.js <scene.html> <frames> <outdir> [fps=24]'); process.exit(1); }
  const n = +framesA, fps = +(fpsA || 24);
  fs.mkdirSync(out, { recursive: true });
  const skill = __dirname, htmlAbs = path.resolve(html);
  // search roots for requests: html folder, skill folder; node_modules falls back to PIXI_ROOT or the prototype
  const roots = [path.dirname(htmlAbs), skill];
  const modRoots = [process.env.PIXI_ROOT, path.join(skill, 'node_modules'), '/root/glazier-40k/pixel-test/node_modules'].filter(Boolean);
  const types = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.png': 'image/png', '.webp': 'image/webp', '.json': 'application/json', '.map': 'application/json' };
  const srv = http.createServer((q, r) => {
    const u = decodeURIComponent(q.url.split('?')[0]);
    let cands = roots.map(d => path.join(d, u));
    if (u.startsWith('/node_modules/')) cands = modRoots.map(d => path.join(d, u.slice(14)));
    const f = cands.find(c => fs.existsSync(c) && fs.statSync(c).isFile());
    if (!f) { r.writeHead(404); r.end(); return; }
    r.writeHead(200, { 'Content-Type': types[path.extname(f)] || 'application/octet-stream' }); r.end(fs.readFileSync(f));
  }).listen(0);
  const port = srv.address().port;
  const b = await chromium.launch({ args: ['--allow-file-access-from-files', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const p = await b.newPage({ viewport: { width: 540, height: 960 } });
  p.on('console', m => console.log('page:', m.text())); p.on('pageerror', e => console.error('PAGE ERROR', e.message));
  await p.goto(`http://127.0.0.1:${port}/` + path.basename(htmlAbs), { timeout: 120000 });
  await p.waitForFunction(() => typeof window.frameAt === 'function' && window.ready, null, { timeout: 120000 });
  await p.evaluate(() => window.ready);
  for (let f = 0; f < n; f++) {
    const d = await p.evaluate(t => window.frameAt(t), f / fps);
    fs.writeFileSync(path.join(out, 'f' + String(f).padStart(4, '0') + '.png'), Buffer.from(d.split(',')[1], 'base64'));
  }
  await b.close(); srv.close();
  console.log('wrote', n, 'frames to', out);
})();
