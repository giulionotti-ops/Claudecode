// Design sheet PNG: node tools/sheet.mjs [out.png] [--sheet episodes/<ep>/sheet.js]
import { createRequire } from 'node:module'; import fs from 'node:fs';
import { serve } from './serve.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const a = process.argv.slice(2), i = a.indexOf('--sheet'), sheet = i >= 0 ? a.splice(i, 2)[1] : '';
const out = a[0] || 'design_sheet.png';
const srv = await serve(0), b = await chromium.launch({ args: ['--enable-unsafe-swiftshader', '--use-angle=swiftshader', '--ignore-gpu-blocklist'] });
const p = await b.newPage({ viewport: { width: 1600, height: 2400 } });
p.on('pageerror', e => { console.error('[page error]', e.message); process.exitCode = 1; });
await p.goto(`http://127.0.0.1:${srv.address().port}/engine/sheet.html${sheet ? '?sheet=/' + sheet : ''}`);
await p.waitForFunction(() => window.READY, null, { timeout: 120000 });
const d = await p.evaluate(() => document.getElementById('out').toDataURL('image/png'));
fs.writeFileSync(out, Buffer.from(d.split(',')[1], 'base64')); await b.close(); srv.close(); console.log(out);
