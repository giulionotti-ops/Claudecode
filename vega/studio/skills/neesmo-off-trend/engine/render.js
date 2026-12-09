// Shared frame renderer for style tests.
// Usage: node render.js <scene.html> <outdir> [fps=30] [seconds=5] [only=t1,t2,...]
// The page must draw into a 1080x1920 element #stage and expose
// window.frame(t) (may be async) which draws time t in seconds, and
// optionally window.ready (a Promise) for asset loading.
const { chromium } = require('playwright');
const path = require('path'), fs = require('fs');
(async () => {
  const [html, out, fpsA, secA, only] = process.argv.slice(2);
  const fps = +(fpsA || 30), secs = +(secA || 5);
  fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  p.on('pageerror', e => console.error('PAGE ERROR', e.message));
  p.on('console', m => { if (m.type() === 'error') console.error('console:', m.text()); });
  // serve this folder over http so ES modules (three.js) load
  const http = require('http'), root = path.join(__dirname, '..'), eng = __dirname;  // skill dir; /node_modules and /fonts fall back to engine/
  const types = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg', '.webp': 'image/webp', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.ttf': 'font/ttf' };
  const srv = http.createServer((q, r) => {
    const f = path.join(root, decodeURIComponent(q.url.split('?')[0]));
    const f2 = fs.existsSync(f) ? f : path.join(eng, decodeURIComponent(q.url.split('?')[0]));
    fs.readFile(f2, (e, d) => { if (e) { r.writeHead(404); r.end(); } else { r.writeHead(200, { 'Content-Type': types[path.extname(f2)] || 'application/octet-stream' }); r.end(d); } });
  }).listen(0);
  const port = srv.address().port;
  await p.goto(`http://127.0.0.1:${port}/` + path.relative(root, path.resolve(html)), {timeout:300000, waitUntil:'commit'});
  await p.waitForFunction(() => typeof window.frame === 'function', null, { timeout: 300000 });
  await p.evaluate(() => window.ready || null);
  const el = await p.$('#stage');
  const times = only ? only.split(',').map(Number) : [...Array(Math.round(fps * secs)).keys()].map(i => i / fps);
  for (let i = 0; i < times.length; i++) {
    await p.evaluate(t => window.frame(t), times[i]);
    const name = only ? `still_${times[i].toFixed(2)}.png` : `f${String(i).padStart(4, '0')}.png`;
    await el.screenshot({ path: path.join(out, name) });
  }
  await b.close(); srv.close();
  console.log('rendered', times.length, 'frames to', out);
})();
