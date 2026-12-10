// Pinterest in a headless browser (Playwright, installed by neesmo's setup). Called by studio/pinterest.py.
//   node pinterest_browser.mjs login  <login.json> <state.json>      -> {"ok": true} | {"ok": false, "error": "..."}
//   node pinterest_browser.mjs search <state.json|-> <query> <n>       -> {"ok": true, "pins": [{"img", "url", "title"}]}
// The login file holds the owner's email and password (mode 600); only the browser reads it. Nothing is printed
// but the result line.
import { createRequire } from 'module';
import { execSync } from 'child_process';
import fs from 'fs';
import path from 'path';

const require = createRequire(import.meta.url);
let chromium;
try { ({ chromium } = require('playwright')); } catch {
  const root = execSync('npm root -g').toString().trim();
  ({ chromium } = require(path.join(root, 'playwright')));
}

const out = (o) => { process.stdout.write(JSON.stringify(o) + '\n'); };
// the browser download can vanish (a cleared ~/.cache): fetch it again once, then launch
async function launch() {
  try { return await chromium.launch(); } catch (e) {
    if (!/Executable doesn't exist|playwright install/i.test(String(e && e.message))) throw e;
    const cli = path.join(path.dirname(require.resolve('playwright/package.json', { paths: [execSync('npm root -g').toString().trim()] })), 'cli.js');
    execSync(`node "${cli}" install chromium`, { stdio: 'ignore', timeout: 600000 });
    return await chromium.launch();
  }
}
const UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36';

async function login(credsFile, stateFile) {
  const { email, password } = JSON.parse(fs.readFileSync(credsFile, 'utf8'));
  const browser = await launch();
  try {
    const ctx = await browser.newContext({ userAgent: UA, locale: 'en-US', viewport: { width: 1280, height: 900 } });
    const page = await ctx.newPage();
    await page.goto('https://www.pinterest.com/login/', { waitUntil: 'domcontentloaded', timeout: 60000 });
    await page.locator('#email, input[name="id"], input[type="email"]').first().fill(email, { timeout: 30000 });
    await page.locator('#password, input[name="password"], input[type="password"]').first().fill(password);
    await page.locator('button[type="submit"], div[data-test-id="registerFormSubmitButton"] button').first().click();
    const deadline = Date.now() + 45000;
    let authed = false;
    while (Date.now() < deadline) {
      const cookies = await ctx.cookies('https://www.pinterest.com');
      if (cookies.some(c => c.name === '_auth' && c.value === '1')) { authed = true; break; }
      const err = await page.locator('[data-test-id="login-error"], #email-error, #password-error, div[role="alert"]').first()
        .textContent({ timeout: 500 }).catch(() => null);
      if (err && err.trim()) { out({ ok: false, error: err.trim().slice(0, 200) }); return; }
      const body = await page.locator('body').innerText({ timeout: 500 }).catch(() => '');
      if (/reset your password|may be compromised|strange activity/i.test(body)) {
        out({ ok: false, error: 'Pinterest locked this login for safety and reset the password. Open the email Pinterest sent, set a new password, log in once on your phone or computer, then try again here.' }); return; }
      if (/verification code|enter the code|confirm it's you|captcha/i.test(body)) {
        out({ ok: false, error: 'Pinterest wants a security check (a code or a captcha). Log in once on your phone or computer from the same network, then try again here.' }); return; }
      await page.waitForTimeout(1000);
    }
    if (!authed) { out({ ok: false, error: 'Pinterest did not accept the login (check the email and password, or a security check is asking for a code).' }); return; }
    await ctx.storageState({ path: stateFile });
    fs.chmodSync(stateFile, 0o600);
    out({ ok: true });
  } finally { await browser.close(); }
}

async function search(stateFile, query, n) {
  const browser = await launch();
  try {
    const opts = { userAgent: UA, locale: 'en-US', viewport: { width: 1280, height: 1600 } };
    if (stateFile !== '-' && fs.existsSync(stateFile)) opts.storageState = stateFile;
    const ctx = await browser.newContext(opts);
    const page = await ctx.newPage();
    await page.goto('https://www.pinterest.com/search/pins/?q=' + encodeURIComponent(query), { waitUntil: 'domcontentloaded', timeout: 60000 });
    const pins = new Map();
    for (let i = 0; i < 12 && pins.size < n; i++) {
      await page.waitForTimeout(1500);
      const found = await page.$$eval('img', ims => ims.map(img => {
        const a = img.closest('a[href*="/pin/"]');
        return { url: a ? a.href : '', img: img.currentSrc || img.src, title: img.alt || '' };
      }));
      for (const p of found) {   // pin images only (236x and up), not avatars (60x60, 75x75)
        if (!/i\.pinimg\.com\/(236x|474x|564x|736x|originals)\//.test(p.img)) continue;
        const big = p.img.replace(/\/(236x|474x|564x)\//, '/736x/');
        if (!pins.has(big)) pins.set(big, { ...p, img: big });
      }
      await page.mouse.wheel(0, 1400);
    }
    const loggedIn = (await ctx.cookies('https://www.pinterest.com')).some(c => c.name === '_auth' && c.value === '1');
    if (loggedIn && stateFile !== '-') await ctx.storageState({ path: stateFile });   // keep the session fresh
    out({ ok: true, logged_in: loggedIn, pins: [...pins.values()].slice(0, n) });
  } finally { await browser.close(); }
}

const [mode, a, b, c] = process.argv.slice(2);
try {
  if (mode === 'login') await login(a, b);
  else if (mode === 'search') await search(a, b, parseInt(c || '12', 10));
  else out({ ok: false, error: 'usage: login <login.json> <state.json> | search <state.json|-> <query> <n>' });
} catch (e) {
  out({ ok: false, error: String(e && e.message || e).split('\n')[0].slice(0, 200) });
}
