// Neesmo Studio UI: first-run setup, channel agent dashboards, @tags on the home composer, Studio settings.
(() => {
const S = { st: null, ch: {}, chd: null, timer: 0 };
window.studioSt = () => S.st;   // read by index.html
const J = (path, body, method = 'POST') => api('/api/studio' + path, body instanceof FormData ? { method, body }
  : { method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body ?? {}) }).then(r => r.json());
const chp = id => '/channels/' + encodeURIComponent(id);
const G = path => api('/api/studio' + path).then(r => r.json());
const lines = x => Array.isArray(x) ? x.join('\n') : x;
const yt = () => S.st?.edition !== 'instagram';
const platform = () => S.st?.edition === 'director' ? 'Director' : yt() ? 'YouTube' : 'Instagram';
const PLAT = { youtube: 'YouTube', instagram: 'Instagram', facebook: 'Facebook', snapchat: 'Snapchat' };
const media = (aid, p) => `/api/studio/channels/${encodeURIComponent(aid)}/media?p=${encodeURIComponent(p)}`;
const ago = ts => { if (!ts) return ''; const m = Math.round((Date.now() - new Date(ts)) / 6e4);
  return m < 1 ? 'now' : m < 60 ? m + 'm' : m < 1440 ? Math.round(m / 60) + 'h' : Math.round(m / 1440) + 'd'; };
const STATUS = { making: 'Making', ready_for_review: 'Waiting for you', needs_owner: 'Needs you', stills_review: 'Stills for you', stage_review: 'Waiting for you', approved: 'Approved',
  scheduled: 'Scheduled', to_post: 'Ready for you to post', posted: 'Posted', rejected: 'Rejected', failed: 'Failed' };

document.body.insertAdjacentHTML('beforeend', `
<div id="onb" hidden role="dialog" aria-modal="true" aria-label="Neesmo setup"><div class="ob" id="onb-b"></div></div>
<button type="button" id="warm-pill" hidden></button>
<div id="tagbar" hidden role="listbox" aria-label="Tag an agent"></div>
<dialog class="chd" id="chd" aria-labelledby="chd-t"><div class="rp" id="chd-b"></div></dialog>`);

async function refresh() {
  try { S.st = await G('/state'); } catch { return; }
  if (!S.hinted && typeof loadNotes === 'function') { S.hinted = true; loadNotes(); }  // auto-permission tip needs the state
  const lab = $('#studio-label'); if (lab) { lab.textContent = S.st.studio_label || ''; lab.hidden = !S.st.studio_label; }   // shown even before setup is finished
  if (!S.st.studio) return;
  onboarding();
  settingsBlock();
}

// ------------------------------------------------------------------ first-run setup (once) + "New channel agent" wizard (per agent)
const STEP_N = ['install', 'intro', 'pinterest', 'permissions'];
const dots = (s, list = STEP_N) => `<div class="dots" aria-hidden="true">${list.map((x, i) => `<i class="${i <= list.indexOf(s) ? 'on' : ''}"></i>`).join('')}</div>`;
const step = s => J('/step', { step: s }).then(refresh);
const lnk = t => esc(t).replace(/https?:\/\/[^\s)]+/g, u => `<a href="${u}" target="_blank" rel="noopener">${u}</a>`);
const GLOBAL = ['install', 'intro', 'pinterest', 'permissions'];

function onboarding() {
  const st = S.st, box = $('#onb-b'), onb = $('#onb');
  $('#warm-pill').hidden = true;
  const s = st.step || 'install';
  if (GLOBAL.includes(s)) {   // install + intro + permissions: once for the whole app
    S.wiz = false;
    const typing = box.contains(document.activeElement) && document.activeElement.matches('input,textarea');
    if (box.dataset.step === s && !typing && s !== 'install') { onb.hidden = false; return; }
    if (box.dataset.step === s && typing) { onb.hidden = false; return; }
    if (box.dataset.step !== s) { S.polls = 0; clearInterval(S.gh); }
    box.dataset.step = s; box.dataset.aid = ''; onb.hidden = false;
    ({ install: vInstall, intro: vIntro, pinterest: vPin, permissions: vPerm }[s])(box, st);
    return;
  }
  // first agent: open the wizard by itself (older installs that already have agents are left alone)
  if (!S.wiz && !(st.channels || []).length && sessionStorage.getItem('neesmo-chan-later') !== '1' && !S.autoWiz) { S.autoWiz = true; openWizard(); }
  if (!S.wiz && !S.seo) onb.hidden = true;
}

// install bar: real progress (finished items / all items), eased so it runs fast early and slows near 90%;
// the last stretch only fills when the installer reports done. No item list: just the bar.
function installPct(items, done) {
  const rows = items.filter(i => i.group !== 'connect'); if (done) return 100; if (!rows.length) return 2;
  const fin = rows.filter(i => !['waiting', 'working'].includes(i.status)).length;
  const ease = f => 90 * (1 - Math.pow(1 - Math.min(1, f), 2));
  const now = ease(fin / rows.length), next = ease((fin + 1) / rows.length);
  // creep inside the current item's slice while it works, so a slow install never looks frozen
  S.bar = Math.max(now, Math.min((S.bar || 0) + 0.4, next - 0.5));
  return Math.max(2, Math.min(90, S.bar));
}
function vInstall(box, st) {
  const inst = st.install || {}, items = inst.items || [], c = st.connectors || {};
  const started = items.length > 0, done = inst.done && !st.install.running;
  const fine = ['done', 'done_optional', 'skipped'];
  const failed = items.filter(i => i.group !== 'connect' && i.status === 'failed');
  const okReq = items.filter(i => i.required).every(i => fine.includes(i.status));
  const conn = { github: c.github };
  // before anything: check what is already installed; if nothing is missing, skip this step
  if (!started && !S.instChecked) {
    S.instChecked = true;
    box.innerHTML = `${dots('install')}<h2>Setting up Neesmo</h2><p>Checking what's already installed…</p>
      <div class="ibar"><i style="width:2%"></i></div>`;
    G('/install/check').then(r => (r && r.missing === 0 ? step('intro') : vInstall(box, st)))
      .catch(() => vInstall(box, st));
    return;
  }
  const pct = started ? installPct(items, done) : 0;
  const bar = box.querySelector('.ibar i');
  if (started && !done && bar && box.dataset.ibar === '1') {   // keep the element so the width animates
    bar.style.width = pct + '%'; box.querySelector('.ibar-n').textContent = Math.round(pct) + '%'; poll(); return;
  }
  const logins = items.filter(i => i.login && i.login.action);
  const guides = logins.map(i => guide(i.login, conn[i.id])).join('');
  const free = items.find(i => i.id === 'omniroute')?.login;
  box.dataset.ibar = started && !done ? '1' : '';
  box.innerHTML = `${dots('install')}<h2>Setting up Neesmo</h2>
    <p>${done ? (okReq ? 'All set.' : 'Some parts did not install.') : 'Neesmo installs everything it needs by itself. Nothing here needs paid credits.'}</p>
    ${started ? `<div class="ibar"><i style="width:${done && S.bar ? S.bar : pct}%"></i></div><p class="ibar-n">${Math.round(pct)}%</p>` : '<p>This takes a few minutes.</p>'}
    ${done && failed.length ? `<p class="err">${failed.map(i => esc(i.label) + (i.msg ? ': ' + esc(i.msg) : '')).join('<br>')}</p>` : ''}
    ${done ? `<p><b>Connect GitHub</b> (optional, a private backup of every channel). Your YouTube, Instagram and Facebook accounts are connected later, one set for each channel agent.</p>${guides}` : ''}
    ${free && done ? `<details class="guide"><summary>${esc(free.title)}</summary><ol>${free.steps.map(x => `<li>${esc(x)}</li>`).join('')}</ol></details>` : ''}
    <p class="err" id="onb-err"></p>
    <div class="btns">${!started || (done && !okReq) ? `<button type="button" class="main" id="ob-run">${started ? 'Try again' : 'Start setup'}</button>` : ''}
    ${done ? `<button type="button" class="${conn.github ? 'main' : ''}" id="ob-next">${conn.github ? 'Continue' : 'Skip for now'}</button>` : ''}</div>`;
  if (done && S.bar) { const i = box.querySelector('.ibar i'); S.bar = 0; requestAnimationFrame(() => requestAnimationFrame(() => { i.style.width = '100%'; })); }   // finish the fill
  $('#ob-run') && ($('#ob-run').onclick = async () => { S.bar = 0; await J('/install'); poll(); });
  $('#ob-next') && ($('#ob-next').onclick = () => step('intro'));
  wireGuides(box);
  if (started && !done) poll();
}
function poll() {
  clearTimeout(S.timer);
  if ((S.polls = (S.polls || 0) + 1) > 240) {   // ~10 min: the server probably restarted mid-job
    const e = $('#onb-b').querySelector('.err') || $('#onb-b').appendChild(Object.assign(document.createElement('p'), { className: 'err' }));
    e.textContent = 'This is taking too long. Reload the page; if it still hangs, press "Draw new ones" or restart Neesmo.'; return;
  }
  S.timer = setTimeout(S.wiz ? renderWiz : refresh, 2500);
}

// one account guide. `l` = {title, action, steps, ...}; `start` = number of its first step (the steps run 1..7 across the Meta guides)
function guide(l, ok, start = 1) {
  const a = l.action;
  let act = '';
  if (ok) act = '<p>✓ Connected.</p>';
  else if (a === 'github') act = `<div class="btns"><button type="button" data-act="github">Connect GitHub</button></div><div data-out="github"></div>`;
  else if (a === 'youtube') return `<div class="guide yt">
    <b>Connect YouTube</b><p class="g-sub">So this agent can post to your channel. About 5 minutes, only once.</p>
    ${helpBtn('youtube')}
    <div class="g-step${l.client ? ' ok' : ''}"><b>1. Add your Google key file</b>
      ${l.client ? '<p>✓ Done. All your channels use the same file.</p>' : l.found ? `<p>Found one already on this computer: <code>${esc(l.found)}</code></p>
      <div class="btns"><button type="button" class="main" data-act="yt-found">Use this file</button></div>
      <details><summary>Use a different file</summary><input type="file" accept=".json,application/json" data-act="yt-file"></details>` : `<p>A small file from Google that lets Neesmo talk to YouTube.</p>
      <div class="g-row"><input type="file" accept=".json,application/json" data-act="yt-file"><button type="button" data-act="yt-claude" title="Neesmo asks Claude where the file is, checks it and goes on">It's already on Claude: fetch it</button></div>
      <details><summary>How do I get this file?</summary><ol>
        <li>Go to <a href="https://console.cloud.google.com" target="_blank" rel="noopener">console.cloud.google.com</a> and make a new project (free).</li>
        <li>Search for "YouTube Data API v3" and press Enable. Do the same for "YouTube Analytics API".</li>
        <li>Open "Google Auth Platform". Choose External, and add your own email as a test user.</li>
        <li>Make a new client, type "Desktop app". Download it: that's the file.</li></ol></details>`}</div>
    <div class="g-step"><b>2. Sign in with Google</b><p>Use the Google account that owns this channel, and press Allow.</p>
      <div class="btns"><button type="button" class="main" data-act="yt-url">Sign in with Google</button></div></div>
    <div class="g-step"><b>3. Paste the link</b><p>After you press Allow, you see an error page. That's normal. Copy the web address at the top of that page and paste it here.</p>
      <input data-in="yt-back" placeholder="Paste the address here" autocomplete="off">
      <div class="btns"><button type="button" class="main" data-act="yt-finish">Connect</button></div></div></div>`;
  else if (a === 'instagram') act = `<input data-in="ig" placeholder="Paste your access token" autocomplete="off">
    <div class="btns"><button type="button" data-act="ig">Connect</button>${helpBtn('instagram', true)}</div>`;
  else if (a === 'facebook') act = `<input data-in="fb" placeholder="Paste your Page access token" autocomplete="off">
    <input data-in="fb-page" placeholder="Page ID" autocomplete="off">
    <div class="btns"><button type="button" data-act="fb">Connect</button></div>`;
  const steps = ok || !l.steps ? '' : `<ol start="${start}">${l.steps.map(x => `<li>${lnk(x)}</li>`).join('')}</ol>`;
  return `<div class="guide${ok ? ' done' : ''}"><b>${esc(l.title)}</b>${steps}${act}</div>`;
}
// "Detailed guide + ask Claude": a popup with the click-by-click guide on one side and a chat with the owner's own
// Claude on the other. Questions and screenshots (attach, paste or drop) go to Claude, which says what to click.
const helpBtn = (p, inline) => `${inline ? '' : '<div class="btns">'}<button type="button" class="cx-open" data-act="help" data-p="${p}">Detailed guide + ask Claude</button>${inline ? '' : '</div>'}`;
const CXH = {};   // per platform: { session, msgs: [{who, text, imgs}] }
async function connectHelp(p) {
  const h = CXH[p] ||= { session: '', msgs: [] };
  let d = $('#cxh');
  if (!d) {
    document.body.insertAdjacentHTML('beforeend', `<dialog class="chd" id="cxh" aria-labelledby="cxh-t"><div class="rp cxh">
      <header><h2 id="cxh-t"></h2><button type="button" id="cxh-x" aria-label="Close">✕</button></header>
      <div class="cxh-body"><div class="cxh-guide" id="cxh-g"></div>
        <div class="cxh-chat"><b>Stuck? Ask Claude</b><p class="g-sub">Type a question or add a screenshot of your screen (📎, paste or drop it here). Claude tells you what to click. Never paste passwords or tokens here.</p>
          <div class="cxh-log" id="cxh-log" aria-live="polite"></div>
          <div class="cxh-att" id="cxh-att"></div>
          <p class="err" id="cxh-err"></p>
          <div class="cxh-in"><textarea id="cxh-q" rows="2" placeholder="e.g. I don't see the Create client button"></textarea>
            <label class="cxh-clip" title="Add screenshots" aria-label="Add screenshots">📎<input type="file" id="cxh-f" accept="image/png,image/jpeg,image/webp,image/gif" multiple hidden></label>
            <button type="button" class="main" id="cxh-send">Send</button></div></div></div></div></dialog>`);
    d = $('#cxh');
    $('#cxh-x').onclick = () => d.close();
    const add = fs => { for (const f of fs) if (/^image\//.test(f.type) && CXH.att.length < 4) CXH.att.push(f); cxAtt(); };
    $('#cxh-f').onchange = e => { add(e.target.files); e.target.value = ''; };
    $('#cxh-q').onpaste = e => { const fs = [...(e.clipboardData?.files || [])]; if (fs.length) { e.preventDefault(); add(fs); } };
    d.ondragover = e => e.preventDefault();
    d.ondrop = e => { e.preventDefault(); add(e.dataTransfer.files); };
    $('#cxh-q').onkeydown = e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); $('#cxh-send').click(); } };
    $('#cxh-send').onclick = () => cxSend(d.dataset.p);
  }
  CXH.att = [];
  d.dataset.p = p; cxAtt(); $('#cxh-err').textContent = '';
  $('#cxh-t').textContent = p === 'youtube' ? 'Connect YouTube' : 'Connect Instagram';
  $('#cxh-g').textContent = 'Loading the guide…';
  cxLog(p);
  if (!d.open) d.showModal();
  try { const g = await G('/connect-help/' + p); $('#cxh-t').textContent = g.title; $('#cxh-g').innerHTML = cxMd(g.text); }
  catch (x) { $('#cxh-g').textContent = 'Could not load the guide: ' + x.message; }
}
// guide text: ### headings, numbered steps and the chat's markdown subset
function cxMd(t) {
  const m = window.md || esc;
  return t.split(/\n(?=### )/).map(sec => {
    const [head, ...rest] = sec.split('\n');
    const h = head.startsWith('### ') ? `<h3>${esc(head.slice(4))}</h3>` : `<p>${m(head)}</p>`;
    const items = rest.filter(Boolean), num = items.filter(x => /^\d+\. /.test(x));
    const body = num.length === items.length && num.length
      ? `<ol start="${parseInt(num[0])}">${num.map(x => `<li>${m(x.replace(/^\d+\. /, ''))}</li>`).join('')}</ol>`
      : items.map(x => `<p>${m(x)}</p>`).join('');
    return h + body;
  }).join('');
}
function cxAtt() {
  const box = $('#cxh-att'); box.innerHTML = '';
  CXH.att.forEach((f, i) => {
    const s = document.createElement('span'); const im = new Image(); im.src = URL.createObjectURL(f); im.alt = f.name;
    const x = Object.assign(document.createElement('button'), { type: 'button', textContent: '✕', title: 'Remove' });
    x.onclick = () => { CXH.att.splice(i, 1); cxAtt(); };
    s.append(im, x); box.append(s);
  });
}
function cxLog(p) {
  const log = $('#cxh-log'), h = CXH[p];
  log.innerHTML = h.msgs.length ? '' : '<p class="cx-hint">Example: send a screenshot of the page you are on and ask "what now?"</p>';
  for (const m of h.msgs) {
    const el = document.createElement('div'); el.className = 'cx-m ' + m.who;
    if (m.who === 'you') el.textContent = m.text; else el.innerHTML = (window.md || esc)(m.text);
    for (const u of m.imgs || []) { const im = new Image(); im.src = u; im.alt = 'screenshot'; el.append(im); }
    log.append(el);
  }
  if (h.busy) log.insertAdjacentHTML('beforeend', '<div class="cx-m claude typing"><i></i><i></i><i></i></div>');
  log.scrollTop = 1e9;
}
async function cxSend(p) {
  const h = CXH[p], q = $('#cxh-q'), text = q.value.trim(), att = CXH.att;
  if (h.busy || (!text && !att.length)) return;
  $('#cxh-err').textContent = '';
  const fd = new FormData(); fd.append('text', text); fd.append('session', h.session);
  att.forEach(f => fd.append('files', f, f.name));
  h.msgs.push({ who: 'you', text, imgs: att.map(f => URL.createObjectURL(f)) });
  q.value = ''; CXH.att = []; cxAtt(); h.busy = true; cxLog(p);
  try { const r = await J('/connect-help/' + p, fd); h.session = r.session || ''; h.msgs.push({ who: 'claude', text: r.reply }); }
  catch (x) { $('#cxh-err').textContent = x.message; }
  h.busy = false; if ($('#cxh').dataset.p === p) cxLog(p);
}
// A fetch button that fills with Neesmo green as the key search really goes (the server reports progress). When the
// fill stops moving but the search still works, a light pulse runs from the left edge to the fill, so it reads as alive.
function busyBar(b) {
  b.classList.add('busy'); b.disabled = true;
  let last = 0, still = Date.now();
  const set = p => { if (p > last + 0.5) { last = p; still = Date.now(); }
    b.style.setProperty('--p', Math.max(4, last).toFixed(1) + '%'); b.classList.toggle('stall', Date.now() - still > 1500); };
  set(0); const iv = setInterval(() => set(last), 400);
  return { set, done: ok => { clearInterval(iv); b.classList.remove('stall');
    if (ok) { b.style.setProperty('--p', '100%'); return; }
    b.classList.remove('busy'); b.style.removeProperty('--p'); b.disabled = false; } };
}
// "It's already on Claude": start the search, show each stage under the button, return the result (or what went wrong).
async function fetchKey(kind, b, after) {
  let note = after.nextElementSibling?.classList.contains('kf-note') ? after.nextElementSibling : null;
  if (!note) { after.insertAdjacentHTML('afterend', '<p class="kf-note" aria-live="polite"></p>'); note = after.nextElementSibling; }
  note.classList.remove('bad'); note.textContent = '';
  const label = b.textContent; b.textContent = 'Fetching…'; const bar = busyBar(b);
  let r;
  try {
    let st = await J(`/keys/${kind}/fetch`, {});
    while (!st.done) {
      bar.set(st.pct || 0); note.textContent = (st.stage || '') + (st.checked ? ` (${st.checked.toLocaleString()} files checked)` : '');
      await new Promise(res => setTimeout(res, 700)); st = await G(`/keys/${kind}/fetch`);
    }
    r = st.result || { ok: false, msg: 'The search ended without an answer. Try again.' };
  } catch (x) { r = { ok: false, msg: `Lost touch with Neesmo while searching (${x.message}). Is Neesmo still running? Try again.` }; }
  bar.done(r.ok);
  b.textContent = r.ok ? '✓ Found it' : label;
  if (r.ok) note.innerHTML = `✓ Found in <code>${esc(r.where)}</code> and it works.`;
  else { note.classList.add('bad'); note.textContent = r.msg; }
  return r;
}
function wireGuides(box, onDone) {
  const err = t => { const e = box.querySelector('#onb-err') || box.querySelector('.err'); if (e) e.textContent = t || ''; };
  const A = () => encodeURIComponent(box.dataset.aid || '');
  const after = onDone || refresh;
  box.onclick = async e => {
    const b = e.target.closest('[data-act]'); if (!b || b.tagName === 'INPUT') return;
    err(''); b.disabled = true;
    try {
      if (b.dataset.act === 'github') {
        const r = await J('/github/start');
        box.querySelector('[data-out="github"]').innerHTML = `<p>Open <a href="${/^https:\/\//.test(r.url || '') ? esc(r.url) : 'https://github.com/login/device'}" target="_blank" rel="noopener">github.com/login/device</a> and type:</p><p class="code">${esc(r.code)}</p><p>Neesmo notices by itself when you're done.</p>`;
        clearInterval(S.gh); let n = 0;
        S.gh = setInterval(async () => { if (++n > 150) return clearInterval(S.gh); try { const st = await G('/state'); if (st.connectors.github) { clearInterval(S.gh); refresh(); } } catch {} }, 4000);
      } else if (b.dataset.act === 'help') {
        connectHelp(b.dataset.p);
      } else if (b.dataset.act === 'yt-claude') {
        const r = await fetchKey('google', b, b.closest('.g-row') || b);
        if (r.ok) {
          await new Promise(res => setTimeout(res, 1200)); await after();
          const nx = box.querySelector('[data-act="yt-url"]'); if (nx) { nx.scrollIntoView({ block: 'center', behavior: 'smooth' }); nx.focus(); }   // on to step 2
        }
      } else if (b.dataset.act === 'yt-found') {
        await J('/youtube/client/found', {}); after();
      } else if (b.dataset.act === 'yt-url') {
        const r = await G(`/connect/${A()}/youtube/auth-url`); window.open(r.url, '_blank', 'noopener');
      } else if (b.dataset.act === 'yt-finish') {
        await J(`/connect/${A()}/youtube/auth-finish`, { url: box.querySelector('[data-in="yt-back"]').value.trim() }); after();
      } else if (b.dataset.act === 'ig') {
        await J(`/connect/${A()}/instagram`, { token: box.querySelector('[data-in="ig"]').value.trim() }); after();
      } else if (b.dataset.act === 'fb') {
        await J(`/connect/${A()}/facebook`, { token: box.querySelector('[data-in="fb"]').value.trim(), page_id: box.querySelector('[data-in="fb-page"]').value.trim() }); after();
      }
    } catch (x) { err(x.message); }
    b.disabled = false;
  };
  box.onchange = async e => {
    if (e.target.dataset.act !== 'yt-file' || !e.target.files[0]) return;
    const fd = new FormData(); fd.append('file', e.target.files[0]);
    try { await J('/youtube/client', fd); err(''); e.target.insertAdjacentHTML('afterend', '<p>✓ File saved. Now step 2.</p>'); } catch (x) { err(x.message); }
  };
}

function vIntro(box) {
  box.innerHTML = `${dots('intro')}<h2>Everything is ready.</h2>
    <p>One honest thing before we start. Neesmo is built for one job: to help your channels and accounts go viral.</p>
    <p>That doesn't happen by luck. It comes from small steps done right, in the right order. Some of them feel slow (like waiting 10 days before the first post). They are there for a reason.</p>
    <p>Neesmo can use paid tools if you have them, like a paid AI video model (Higgsfield, Kling, Veo, Runway...) or ElevenLabs (voice). But the setup works just as well with no extra subscriptions.</p>
    <p><b>So my advice: follow every step.</b> I'll keep it simple and tell you what to do each time.</p>
    <div class="btns"><button type="button" class="main" id="ob-go">Got it, let's go</button></div>`;
  $('#ob-go').onclick = () => step('pinterest');
}

// Pinterest login (optional): neesmo searches Pinterest for reference images when a video needs more,
// or when you ask for a video without giving an image. Skipped? Settings › System › Pinterest.
function pinForm(done, skip) {
  return `<div class="lform"><label>Email or username<input data-in="pin-e" type="text" autocomplete="username" spellcheck="false"></label>
    <label>Password<input data-in="pin-p" type="password" autocomplete="current-password"></label>
    <p class="err" data-pin-err hidden></p>
    <div class="btns">${skip ? `<button type="button" data-pin="skip">${skip}</button>` : ''}<button type="button" class="main" data-pin="save">${done}</button></div></div>`;
}
function pinWire(root, after) {
  root.querySelectorAll('[data-pin]').forEach(b => b.onclick = async () => {
    const er = root.querySelector('[data-pin-err]');
    if (b.dataset.pin === 'skip') return after(false);
    const email = root.querySelector('[data-in="pin-e"]').value.trim(), password = root.querySelector('[data-in="pin-p"]').value;
    b.disabled = true; const t = b.textContent; b.textContent = 'Logging in…'; er.hidden = true;
    try { await J('/pinterest', { email, password }); root.querySelector('[data-in="pin-p"]').value = ''; pinHelpDone(); after(true); }
    catch (x) { er.textContent = x.message; er.hidden = false; pinHelp(x.message); }
    b.disabled = false; b.textContent = t;
  });
}
function vPin(box) {
  box.innerHTML = `${dots('pinterest')}<h2>Pinterest for references?</h2>
    <p>When a video needs more reference images, or you ask for a video without giving an image, neesmo searches Pinterest with your login and gives the pictures to the agents as references (they are never posted).</p>
    <p>Your login stays on this server only. You can add or remove it any time in Settings › System.</p>
    ${pinForm('Log in', 'Skip for now')}`;
  pinWire(box, () => step('permissions'));
}

function vPerm(box) {
  box.innerHTML = `${dots('permissions')}<h2>Fewer interruptions?</h2>
    <p>Your agents do many small steps for each video (write a file, run a render...). By default, Claude asks before each step, and every question becomes a notification.</p>
    <p><b>Auto permissions</b> lets safe steps run by themselves, so you only hear about videos and important things. You can change this any time in Settings › System.</p>
    <div class="btns"><button type="button" id="ob-no">No, ask me every time</button><button type="button" class="main" id="ob-yes">Yes, use auto (recommended)</button></div>`;
  const go = async auto => { await J('/settings', { auto_permissions: auto, notify: 'important' }); step('ready'); };
  $('#ob-yes').onclick = () => go(true); $('#ob-no').onclick = () => go(false);
}

// ---- the wizard: one draft per new channel agent (its own job, name, look, voice, accounts, warm-up)
const WSTEPS = ['job', 'name', 'look', 'voice', 'connect', 'snapchat', 'warmup', 'brief'];
const JOB_LABEL = { youtube: ['YouTube channel', 'Videos on one YouTube channel.'], socials: ['Socials', 'Reels on one Instagram account and its Facebook Page.'], both: ['Both', 'One video on a YouTube channel, Instagram and Facebook.'] };
const wdots = s => dots(s, WSTEPS);
const wlook = (aid, p) => `/api/studio/drafts/${S.did}/looks/${encodeURIComponent(p.split('/').pop())}`;
const wstep = async s => { await J(`/drafts/${S.did}/step`, { step: s }); renderWiz(); };

async function openWizard() {
  S.wiz = true; $('#onb').hidden = false; $('#onb-b').dataset.step = 'wiz';
  let did = localStorage.getItem('neesmo-draft');
  if (did) { try { await G('/drafts/' + did); } catch { did = ''; } }
  if (!did) {
    const jobs = S.st.allowed_jobs || [];
    const d = await J('/drafts', jobs.length === 1 ? { job: jobs[0] } : {});
    did = d.id; localStorage.setItem('neesmo-draft', did);
  }
  S.did = did; renderWiz();
}
function closeWizard() { S.wiz = false; $('#onb').hidden = true; sessionStorage.setItem('neesmo-chan-later', '1'); }   // back on the next app open until an agent exists

async function renderWiz() {
  if (!S.wiz) return;
  const box = $('#onb-b'), d = await G('/drafts/' + S.did).catch(() => null);
  if (!d) { localStorage.removeItem('neesmo-draft'); return openWizard(); }
  const typing = box.contains(document.activeElement) && document.activeElement.matches('input,textarea');
  if (typing && box.dataset.wstep === d.step && d.step !== 'look') return;
  box.dataset.wstep = d.step; box.dataset.aid = d.aid || ''; $('#onb').hidden = false;
  await ({ job: wJob, name: wName, look: wLook, voice: wVoice, connect: wConnect, snapchat: wSnap, warmup: wWarm, brief: wBrief }[d.step] || wJob)(box, d);   // await: wLook fills the box after a fetch
  if (!S.wiz || box.dataset.wstep !== d.step) return;
  box.querySelector('#w-close')?.remove();
  box.insertAdjacentHTML('afterbegin', '<button type="button" id="w-close" aria-label="Close" title="Close">×</button>');
  const c = $('#w-close'); if (c) c.onclick = closeWizard;
  const i = WSTEPS.indexOf(d.step), btns = box.querySelector(':scope > .btns');
  if (i > 0 && btns && !box.querySelector('#w-back')) {   // go back to the previous step; nothing typed there is lost
    btns.insertAdjacentHTML('afterbegin', '<button type="button" id="w-back">← Back</button>');
    const prev = WSTEPS[i - 1] === 'snapchat' && !(d.platforms || []).includes('instagram') ? 'connect' : WSTEPS[i - 1];   // Snapchat tip only for socials agents
    $('#w-back').onclick = () => wstep(prev);
  }
}

function wJob(box, d) {
  const jobs = d.allowed_jobs || [];
  box.innerHTML = `${wdots('job')}<h2>New channel agent</h2><p>What should this agent run? Each agent has its own accounts, voice and look.</p>
    <div class="looks">${jobs.map(j => `<button type="button" class="look" data-job="${esc(j)}"><b>${esc((JOB_LABEL[j] || [j])[0])}</b><small>${esc((JOB_LABEL[j] || [, ''])[1])}</small></button>`).join('')}</div><p class="err" id="onb-err"></p><div class="btns"></div>`;
  box.querySelector('.looks').onclick = async e => { const b = e.target.closest('[data-job]'); if (!b) return;
    try { await J(`/drafts/${S.did}/job`, { job: b.dataset.job }); renderWiz(); } catch (x) { $('#onb-err').textContent = x.message; } };
}

function wName(box, d) {
  const ytJob = (d.platforms || []).includes('youtube');
  box.innerHTML = `${wdots('name')}<h2>What's this ${ytJob ? 'channel' : 'account'} called?</h2>
    <p>Pick the name people will see. Short and easy to say works best. Not sure yet? Write the topic and you can change it later.</p>
    <input id="ob-name" maxlength="40" placeholder="e.g. Tiny Facts" value="${esc(d.name || '')}">
    <p>Next, the ${ytJob ? 'profile picture and banner' : 'profile picture'}. Neesmo can draw ${ytJob ? 'them' : 'it'}, you can use your own photo, or skip it.</p>
    <div id="ob-own" hidden>
      <label for="ob-av">Your profile picture</label><input type="file" id="ob-av" accept="image/png,image/jpeg,image/webp">
      ${ytJob ? '<label for="ob-bn">Your banner (optional, wide picture)</label><input type="file" id="ob-bn" accept="image/png,image/jpeg,image/webp">' : ''}
      <div class="btns"><button type="button" class="main" id="ob-own-go">Use this photo</button></div>
    </div>
    <p class="err" id="onb-err"></p>
    <div class="btns"><button type="button" id="ob-skip">Skip</button><button type="button" id="ob-photo">Use my own photo</button><button type="button" class="main" id="ob-ok">Draw ${ytJob ? 'them' : 'it'} for me</button></div>`;
  const err = x => { $('#onb-err').textContent = x.message || x; };
  const ok = async () => { try { await J(`/drafts/${S.did}/name`, { name: $('#ob-name').value }); renderWiz(); } catch (x) { err(x); } };
  const own = async withFiles => {
    const fd = new FormData(); fd.append('name', $('#ob-name').value);
    if (withFiles) {
      const av = $('#ob-av').files[0], bn = $('#ob-bn')?.files[0];
      if (!av && !bn) return err('Pick a photo first.');
      if (av) fd.append('avatar', av); if (bn) fd.append('banner', bn);
    }
    try { await J(`/drafts/${S.did}/own-look`, fd); renderWiz(); } catch (x) { err(x); }
  };
  $('#ob-ok').onclick = ok; $('#ob-name').onkeydown = e => { if (e.key === 'Enter') ok(); };
  $('#ob-skip').onclick = () => own(false);
  $('#ob-photo').onclick = () => { $('#ob-own').hidden = false; $('#ob-photo').hidden = true; };
  $('#ob-own-go').onclick = () => own(true);
  $('#ob-name').focus();
}

async function wLook(box, d) {
  const L = await G(`/drafts/${S.did}/looks`).catch(() => ({ ready: false, looks: [] }));
  const ytJob = (d.platforms || []).includes('youtube');
  const img = (p, v, cls) => p ? `<img class="${cls}" src="${wlook(d.aid, p)}?v=${esc(v)}" alt="">` : '';
  if (!L.ready) {
    box.innerHTML = `${wdots('look')}<h2>Drawing "${esc(d.name)}"…</h2><p>Neesmo is drawing one ${ytJob ? 'avatar and banner' : 'avatar'} in each style. Each picture is made by code, in a different art style, so you can pick your favourite.</p><p>About a minute.</p><div class="btns"></div>`;
    return poll();
  }
  box.innerHTML = `${wdots('look')}<h2>Pick your look</h2>
    <p>One per style. Tap the one you like most: it also sets the style of this agent's videos.${ytJob ? ' If YouTube is connected, the banner goes straight onto the channel.' : ''}</p>
    ${L.error ? `<p class="err">${esc(L.error)}</p>` : !L.looks.length ? '<p class="err">No pictures came out this time. Press "Draw new ones".</p>' : ''}
    <div class="looks">${L.looks.map(l => `<button type="button" class="look" data-style="${esc(l.style)}">${img(l.avatar, l.v, 'av')}${img(l.banner, l.v, 'bn')}<b>${esc(l.label)}</b></button>`).join('')}</div>
    <p class="err" id="onb-err"></p>
    <div class="btns"><button type="button" id="ob-skip">Skip, no picture</button><button type="button" id="ob-again">Draw new ones</button><button type="button" id="ob-rename">Change the name</button></div>`;
  $('#ob-skip').onclick = async () => { const fd = new FormData(); fd.append('name', d.name); try { await J(`/drafts/${S.did}/own-look`, fd); renderWiz(); } catch (x) { $('#onb-err').textContent = x.message; } };
  box.querySelector('.looks').onclick = async e => {
    const b = e.target.closest('.look'); if (!b) return;
    try { await J(`/drafts/${S.did}/look`, { style: b.dataset.style }); renderWiz(); } catch (x) { $('#onb-err').textContent = x.message; }
  };
  $('#ob-again').onclick = async () => { await J(`/drafts/${S.did}/name`, { name: d.name }); renderWiz(); };
  $('#ob-rename').onclick = () => wstep('name');
}

function wVoice(box) {
  box.innerHTML = `${wdots('voice')}<h2>This agent's voice</h2>
    <p>Pick how this agent's videos speak.</p>
    <div class="guide" id="vo-el"><b>ElevenLabs</b><p id="vo-el-s">Checking for ElevenLabs on this computer…</p></div>
    <div class="guide"><b>Your own voice</b><p>Clone your voice with Voice Studio. Only clone your own voice, or one you have the rights to.</p>
      <div class="btns"><button type="button" id="vo-yes">Clone my voice</button></div>
      <div id="vo-form" hidden>
        <label>A clean recording of you, about 30 to 60 seconds (audio file)</label>
        <input type="file" accept="audio/*" id="vo-file">
        <small>Tips: a quiet room, speak normally, no music behind you.</small>
        <div class="btns"><button type="button" class="main" id="vo-send">Upload and continue</button></div>
      </div></div>
    <p class="err" id="onb-err"></p>
    <div class="btns"><button type="button" id="vo-no">Use a free ready voice</button></div>`;
  const err = t => { $('#onb-err').textContent = t || ''; };
  const send = async (fd, b) => { if (b) b.disabled = true; try { await J(`/drafts/${S.did}/voice`, fd); renderWiz(); } catch (x) { err(x.message); if (b) b.disabled = false; } };
  const form = o => { const fd = new FormData(); for (const k in o) fd.append(k, o[k]); return fd; };
  const el = $('#vo-el');
  const paintEl = r => {
    if (!el.isConnected) return;
    if (r.connected && r.voices.length) {
      el.innerHTML = `<b>ElevenLabs <small>✓ connected</small></b><p>${r.voices.length} voices ready in your library. No need to pick one now: with the first video, a few of them read its hook and you pick the one you like.</p>
        <div class="btns"><button type="button" class="main" id="vo-el-go">Use ElevenLabs</button></div>`;
      $('#vo-el-go').onclick = e => send(form({ mode: 'elevenlabs' }), e.target);
      return;
    }
    el.innerHTML = `<b>ElevenLabs</b><p>${r.error ? esc(r.error) + ' ' : ''}Have a paid ElevenLabs account? Paste your API key (elevenlabs.io › Profile › API keys). It stays on this computer.</p>
      <input id="vo-el-k" type="password" placeholder="ElevenLabs API key" autocomplete="off">
      <div class="btns"><button type="button" id="vo-el-f" title="Neesmo asks Claude where the key is, checks it and goes on">It's already on Claude: fetch it</button><button type="button" id="vo-el-c">Connect ElevenLabs</button></div>`;
    $('#vo-el-f').onclick = async e => { const b = e.target; err('');
      const r = await fetchKey('elevenlabs', b, b.closest('.btns') || b);
      if (!r.ok) return;
      const n = (r.voices || []).length;
      if (!n) { err('The key works, but this ElevenLabs account has no voices yet. Add one at elevenlabs.io › Voices.'); return; }
      el.innerHTML = `<b>ElevenLabs <small>✓ key found</small></b><p>Found in <code>${esc(r.where)}</code> and it works. ${n} voices ready: you'll hear a few with the first video and pick one.</p>`;
      setTimeout(() => send(form({ mode: 'elevenlabs' })), 1400); };
    $('#vo-el-c').onclick = async e => { e.target.disabled = true; err('');
      try { paintEl(await J('/elevenlabs', { key: $('#vo-el-k').value.trim() })); } catch (x) { err(x.message); e.target.disabled = false; } };
  };
  G('/elevenlabs').then(paintEl).catch(() => paintEl({ connected: false, voices: [] }));
  $('#vo-yes').onclick = () => { $('#vo-form').hidden = false; };
  $('#vo-no').onclick = e => send(form({ mode: 'stock' }), e.target);
  $('#vo-send').onclick = () => { const f = $('#vo-file').files[0]; if (!f) return err('Pick an audio file first.'); send(form({ mode: 'clone', file: f }), $('#vo-send')); };
}

function wConnect(box, d) {
  const g = S.st.guides || {}, c = d.connected || {}, plats = d.platforms || [];
  const metaDone = c.instagram && c.facebook;
  let html = `${wdots('connect')}<h2>Connect your accounts</h2><p>Only for <b>${esc(d.name)}</b>. Not now? Press Skip and do it later in the agent's Settings.</p>`;
  if (plats.includes('youtube')) html += guide({ ...g.youtube, client: d.client, found: d.client_found }, c.youtube);
  if (plats.includes('instagram')) {
    if (g.meta && !metaDone) html += `<div class="guide"><b>${esc(g.meta.title)}</b><ol>${g.meta.steps.map(x => `<li>${lnk(x)}</li>`).join('')}</ol>${helpBtn('instagram')}</div>`;
    html += guide(g.instagram || {}, c.instagram, 5) + guide(g.facebook || {}, c.facebook, 6);
    if (g.meta?.done) html += `<p><small>${esc(g.meta.done)}</small></p>`;
  }
  const next = plats.includes('instagram') ? 'snapchat' : 'warmup';   // Snapchat tip only for socials agents
  const allOk = (plats.includes('youtube') ? c.youtube : true) && (plats.includes('instagram') ? c.instagram : true);
  html += allOk ? '' : `<div class="guide"><b>Rather post the videos yourself?</b><p>No Google key file or API needed. Neesmo makes each video and tells you when it's ready: you download it, copy the title, description and tags, and upload it by hand. You can switch to automatic uploading any time in the agent's Settings › Channel.</p>
    <div class="btns"><button type="button" id="ob-manual">${d.manual_post ? '✓ I post myself' : "I'll post them myself"}</button></div></div>`;
  box.innerHTML = html + `<p class="err" id="onb-err"></p><div class="btns"><button type="button" class="main" id="ob-next">${allOk || d.manual_post ? 'Continue' : 'Skip'}</button></div>`;
  wireGuides(box, renderWiz);
  $('#ob-next').onclick = () => J(`/drafts/${S.did}/step`, { step: next, ...(allOk ? { manual_post: false } : {}) }).then(renderWiz);
  const m = $('#ob-manual'); if (m) m.onclick = () => J(`/drafts/${S.did}/step`, { step: next, manual_post: true }).then(renderWiz);
}

function wSnap(box) {
  box.innerHTML = `${wdots('snapchat')}<h2>One more idea</h2>
    <div class="guide"><b>Snapchat</b><p>Also open a Snapchat public profile and post your videos to Spotlight by hand. Snapchat can pay creators for views once eligible.</p></div>
    <div class="btns"><button type="button" class="main" id="ob-next">Got it</button></div>`;
  $('#ob-next').onclick = () => wstep('warmup');
}

function wWarm(box, d) {
  const ytJob = (d.platforms || []).includes('youtube'), look = d.look || {};
  const av = look.avatar ? `<p>Download your ${ytJob ? 'avatar and banner' : 'avatar'} and add ${ytJob ? 'them' : 'it'} to the account: <a href="${wlook(d.aid, look.avatar)}" download>avatar</a>${look.banner ? ` · <a href="${wlook(d.aid, look.banner)}" download>banner</a>` : ''}</p>` : '';
  box.innerHTML = `${wdots('warmup')}<h2>First, 10 days as a normal viewer</h2>
    <p>New ${ytJob ? 'channels' : 'accounts'} that post on day one often get treated like spam. So for ${d.warmup_days} days, use it like anyone would:</p>
    <ul class="tips"><li>Watch videos in your topic for 10-20 minutes a day, to the end.</li><li>Like and leave a real comment on a few.</li>
    <li>Follow or subscribe to 5-10 creators you'd want to be like.</li><li>Fill in your bio${ytJob ? ', avatar and banner' : ' and avatar'}.</li><li>Don't post yet.</li></ul>
    ${av}<p>This agent counts its own ${d.warmup_days} days and tells you when it's time. Then it starts making videos. You can send it inspiration meanwhile.</p>
    <div class="btns"><button type="button" class="main" id="ob-start">Start the 10 days</button></div>`;
  $('#ob-start').onclick = async () => { await J(`/drafts/${S.did}/warmup`); renderWiz(); };
}

function wBrief(box, d) {
  const ytJob = (d.platforms || []).includes('youtube');
  box.innerHTML = `${wdots('brief')}<h2>Time to make a channel agent</h2>
    <p>Neesmo now makes a <b>channel agent</b> for "${esc(d.name || 'your channel')}". It runs the ${ytJob ? 'channel' : 'account'} for you: a marketer writes hooks and scripts, a producer makes the video, a supervisor checks it and an analyst learns from the numbers. It shows up on your home screen as a card. Its 10 days started${d.warmup_left != null ? ` (${d.warmup_left} left)` : ''}.</p>
    <p>For the first ${S.st.trial_days} days of videos, every one waits for your OK before it's scheduled.</p>
    <label for="ob-brief">What is it about? Who is it for? (a few words is fine)</label>
    <textarea id="ob-brief" rows="3" placeholder="e.g. surprising science facts in 30 seconds, for curious teens"></textarea>
    <p class="err" id="onb-err"></p>
    <div class="btns"><button type="button" class="main" id="ob-make">Create my channel agent</button></div>`;
  $('#ob-make').onclick = async () => {
    const brief = $('#ob-brief').value.trim(); if (!brief) { $('#onb-err').textContent = 'Write a few words about the topic.'; return; }
    $('#ob-make').disabled = true;
    try { await J(`/drafts/${S.did}/create`, { brief }); localStorage.removeItem('neesmo-draft'); S.wiz = false; $('#onb').hidden = true; await refresh(); loadAgents(); say('Your channel agent is on the home screen. Tap its card to watch it work.', 'vega');
      if (ytJob && d.aid) ytSeo(d.aid); }
    catch (x) { $('#onb-err').textContent = x.message; $('#ob-make').disabled = false; }
  };
}
// ---- after the agent is made (YouTube jobs): the 3 settings that tell a new channel's algorithm who it is for
const csv = t => t.split(/[,\n]/).map(x => x.trim()).filter(Boolean);
// #onb is a plain overlay: an open modal window (agent dashboard, settings) would sit on top of it and hide it.
// Setup panels open ON TOP of an open menu (agent card, Settings) instead of closing it: #onb moves into a
// top-layer dialog while shown and goes home when hidden, so closing it shows the menu again, ready.
const onbFront = () => {
  const o = $('#onb'); if (!document.querySelector('dialog[open]:not(#onbdlg)')) return;
  let d = $('#onbdlg');
  if (!d) { document.body.insertAdjacentHTML('beforeend', '<dialog id="onbdlg" aria-label="Neesmo setup"></dialog>'); d = $('#onbdlg');
    d.addEventListener('cancel', e => { e.preventDefault(); $('#onb').hidden = true; });
    new MutationObserver(() => { if (o.hidden && o.parentNode === d) { document.body.append(o); d.close(); } }).observe(o, { attributes: true, attributeFilter: ['hidden'] }); }
  if (o.parentNode !== d) d.append(o); if (!d.open) d.showModal();
};
async function ytSeo(aid) {
  onbFront(); S.seo = aid; const box = $('#onb-b'); box.dataset.step = 'seo'; $('#onb').hidden = false;
  box.innerHTML = `<h2>Help YouTube find you</h2><p>Writing suggestions from your brief…</p>`;
  let d; try { d = await G(chp(aid) + '/ytseo'); } catch (x) { d = { keywords: [], description: '', tags: [] }; }
  if (S.seo !== aid) return;
  const studio = 'https://studio.youtube.com';
  box.innerHTML = `<h2>Help YouTube find you</h2>
    <p>A new channel has no views yet, so YouTube guesses who to show it to from its words. Three settings most creators leave empty. Neesmo wrote them from your brief: change anything you like.</p>
    <div class="guide"><b>Channel idea</b><p>What your channel is about. Change it and Neesmo rewrites the suggestions below. The agent reads this idea too.</p>
      <label for="seo-idea">Idea</label><textarea id="seo-idea" rows="3">${esc(d.idea || '')}</textarea>
      <div class="btns"><button type="button" id="seo-idea-go">Save idea and rewrite</button></div></div>
    <div class="guide"><b>1. Channel keywords</b><p>Broad words plus phrases people really search. In <a href="${studio}" target="_blank" rel="noopener">YouTube Studio</a>: Settings › Channel › Keywords.</p>
      <label for="seo-kw">Keywords (comma between each)</label><textarea id="seo-kw" rows="3">${esc(d.keywords.join(', '))}</textarea>
      <div class="btns"><button type="button" class="seo-cp" data-for="seo-kw">Copy</button></div></div>
    <div class="guide"><b>2. Default tags</b><p>2-5 tags for the channel as a whole, broad and long-tail mixed. Neesmo adds them to every video it uploads. For your own uploads: Settings › Upload defaults › Tags.</p>
      <label for="seo-tags">Tags (comma between each)</label><textarea id="seo-tags" rows="2">${esc(d.tags.join(', '))}</textarea>
      <div class="btns"><button type="button" class="seo-cp" data-for="seo-tags">Copy</button></div></div>
    <p><small>Tip: the TubeBuddy browser extension shows the keywords big channels in your niche use.</small></p>
    <p class="err" id="onb-err"></p>
    <div class="btns"><button type="button" id="seo-later">Later</button>
      <button type="button" class="main" id="seo-save">${d.connected ? 'Save and add keywords to my channel' : 'Save'}</button></div>`;
  const body = () => ({ keywords: csv($('#seo-kw').value), description: d.description || '', tags: csv($('#seo-tags').value).slice(0, 5) });
  const done = () => { S.seo = null; $('#onb').hidden = true; box.dataset.step = ''; };
  const back = async () => { done(); try { await loadAgentCfg(); const i = agCfg.agents.findIndex(x => x.id === aid); if (i >= 0) { openAgentEditor(i); showAgTab('channel'); } } catch (e) {} };
  $('#seo-later').onclick = back;
  box.querySelectorAll('.seo-cp').forEach(bt => bt.onclick = async () => {
    try { await navigator.clipboard.writeText($('#' + bt.dataset.for).value); const t = bt.textContent; bt.textContent = 'Copied'; setTimeout(() => bt.textContent = t, 1500); }
    catch { $('#onb-err').textContent = 'Copy is blocked here: select the text and copy it by hand.'; } });
  $('#seo-idea-go').onclick = async () => {
    const bt = $('#seo-idea-go'); bt.disabled = true; bt.textContent = 'Rewriting…'; $('#onb-err').textContent = '';
    try { await J(chp(aid) + '/ytseo/idea', { idea: $('#seo-idea').value }); ytSeo(aid); }
    catch (x) { $('#onb-err').textContent = x.message; bt.disabled = false; bt.textContent = 'Save idea and rewrite'; } };
  $('#seo-save').onclick = async () => {
    $('#seo-save').disabled = true; $('#onb-err').textContent = '';
    try {
      const r = await api(`/api/studio${chp(aid)}/ytseo${d.connected ? '?apply=true' : ''}`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body()) });
      back(); say(d.connected ? 'Keywords are on your channel. Every upload now gets your pitch and tags.' : 'Saved. Every upload now gets your pitch and tags. Add the keywords in YouTube Studio when you can.', 'vega');
    } catch (x) { $('#onb-err').textContent = x.message; $('#seo-save').disabled = false; }
  };
}
window.studioYtSeo = ytSeo;
window.studioKickoff = id => {   // dashboard "Pick your style" card: the style pick runs in the dashboard's own panel
  const sh = $('#d-sheet'), el = $('#d-sheet-b'); sh.classList.remove('img'); el.hidden = false; el.innerHTML = '<small>Loading…</small>'; sh.hidden = false; kickoff(id, el, null);
};

// ---- connect an agent's accounts after it was made (from Settings › Channel), e.g. to switch from posting by hand to automatic
// back to the Settings popup (agents tab stays picked), once nothing else is open
async function connectLater(aid) {
  onbFront(); S.seo = aid; const box = $('#onb-b'); box.dataset.step = 'connect-later'; box.dataset.aid = aid; $('#onb').hidden = false;
  let d; try { d = await G(chp(aid)); } catch (x) { return say(x.message, 'vega'); }
  if (S.seo !== aid) return;
  const g = S.st.guides || {}, c = d.accounts || {}, plats = d.platforms || [], man = d.settings?.manual_post;
  let html = `<button type="button" id="w-close" aria-label="Close" title="Close">×</button><h2>Connect accounts</h2><p>Connected accounts let Neesmo upload by itself. Only for this agent.</p>`;
  if (plats.includes('youtube')) html += guide({ ...g.youtube, client: d.client, found: d.client_found }, c.youtube);
  if (plats.includes('instagram')) {
    if (g.meta && !(c.instagram && c.facebook)) html += `<div class="guide"><b>${esc(g.meta.title)}</b><ol>${g.meta.steps.map(x => `<li>${lnk(x)}</li>`).join('')}</ol>${helpBtn('instagram')}</div>`;
    html += guide(g.instagram || {}, c.instagram, 5) + guide(g.facebook || {}, c.facebook, 6);
  }
  const ready = (!plats.includes('youtube') || c.youtube) && (!plats.includes('instagram') || c.instagram);
  if (man && ready) html += `<div class="guide"><b>Upload by itself from now on?</b><p>This agent is set to "post myself". Switch to automatic uploading now that the accounts are connected.</p><div class="btns"><button type="button" class="main" id="cl-auto">Upload by itself</button></div></div>`;
  box.innerHTML = html + `<p class="err" id="onb-err"></p><div class="btns"><button type="button" id="cl-done">Done</button></div>`;
  wireGuides(box, () => connectLater(aid));
  $('#cl-done').onclick = $('#w-close').onclick = () => { S.seo = null; $('#onb').hidden = true; box.dataset.step = ''; delete S.ch[aid]; };
  const au = $('#cl-auto'); if (au) au.onclick = async () => {
    try { await J(chp(aid) + '/settings', { manual_post: false }, 'PUT'); delete S.ch[aid]; say('Done: this agent uploads by itself from now on.', 'vega'); connectLater(aid); }
    catch (x) { $('#onb-err').textContent = x.message; } };
}
window.studioNewAgent = () => { sessionStorage.removeItem('neesmo-chan-later'); openWizard(); };

// ------------------------------------------------------------------ channel cards = dashboards
const isChan = id => (S.st?.channels || []).includes(id);
async function enhance() {
  if (!S.st?.studio) return;
  const GS = GLOBAL.includes(S.st.step || 'install');
  if (!GS) {   // "+ New channel agent" next to the cards (also the empty-home card)
    const fa = $('#first-agent'); if (fa) fa.onclick = e => { e.stopPropagation(); window.studioNewAgent(); };
    else if ((S.st.channels || []).length) $('#new-chan')?.remove();   // one agent or more: no green card, the agent fills the space (+ still makes more)
    else if (!$('#new-chan') && $('#agents-r')) {
      $('#agents-r').insertAdjacentHTML('beforeend', '<button type="button" class="card" id="new-chan" style="--a:#3dff8f"><span class="st">start</span><b>+ New channel agent</b><small>YouTube, Instagram or Facebook</small></button>');
      $('#new-chan').onclick = e => { e.stopPropagation(); window.studioNewAgent(); };
    }
  }
  for (const el of document.querySelectorAll('.agent')) {
    const id = el.dataset.id; if (!isChan(id)) continue;
    el.classList.add('chan');
    let d = S.ch[id];
    if (!d || Date.now() - d._t > 14000) { try { d = S.ch[id] = { ...(await G(chp(id))), _t: Date.now() }; } catch { continue; } }
    const c = d.counts || {}, r = d.running || {};
    const run = d.busy && r.role ? `${(d.roles.find(x => x.id === r.role) || {}).label || r.role} · video ${r.video || ''}` : d.warmup_left ? `Warm-up: ${d.warmup_left} days` : d.kickoff ? 'Tell Neesmo what it is about' : d.settings?.paused ? 'Paused' : 'Waiting for the next slot';
    const pic = d.banner ? media(id, d.banner) + '&v=' + encodeURIComponent(d.banner_v ?? '') : d.last_poster ? media(id, d.last_poster) : '';
    if (d.avatar && el.querySelector('.mono-a')) el.querySelector('.mono-a').innerHTML = `<img src="${media(id, d.avatar)}&v=${encodeURIComponent(d.avatar_v ?? '')}" alt="">`;
    el.querySelector('small').insertAdjacentHTML('afterend', `<span class="more"><span class="more-in">${pic ? `<img class="pv${d.banner ? ' bn' : ''}" src="${pic}" alt="">` : ''}
      <span class="dash"><span><b>${(c.ready_for_review || 0) + (c.needs_owner || 0) + (c.stills_review || 0) + (c.stage_review || 0)}</b>review</span><span><b>${(c.scheduled || 0) + (c.to_post || 0)}</b>sched.</span><span><b>${c.posted || 0}</b>live</span><span><b>${kfmt(d.stats?.views)}</b>views</span></span>
      <span class="run${d.busy ? ' on' : ''}">${esc(run)}</span></span></span>`);
    if (d.busy) el.querySelector('b').textContent = 'Working';
  }
  if (S.chd && $('#chd').open && !S.vd) openChd(S.chd, true);
  setupCard();
}
const _loadAgents = loadAgents;
loadAgents = async (...a) => { await _loadAgents(...a); await enhance(); };
// a channel card opens its dashboard instead of the chat (the dashboard has a Chat button)
document.addEventListener('click', e => {
  const b = e.target.closest('.agent.chan'); if (!b || dragOn) return;
  e.stopImmediatePropagation(); e.preventDefault();
  openDash(b.dataset.id);   // the dashboard is the one place for an agent; the style pick opens from its "Pick your style" card
}, true);

// "Get set up" card on the home screen: 5 steps, the first is already done. Hides at 5/5 or when dismissed.
async function setupCard() {
  let el = $('#setup-card');
  const noAgent = !(S.st?.channels || []).length;   // with no agent yet, hiding the card lasts only until the app is opened again
  if ((noAgent ? sessionStorage : localStorage).getItem('neesmo-setup-off') === '1' || !S.st?.studio || GLOBAL.includes(S.st.step || 'install')) { if (el) el.hidden = true; return; }
  let l = {}; try { l = await (await api('/api/license')).json(); } catch {}
  const chs = (S.st.channels || []).map(id => S.ch[id]).filter(Boolean);
  const made = chs.some(d => ['posted', 'scheduled', 'approved', 'ready_for_review', 'needs_owner', 'stills_review', 'stage_review'].some(k => (d.counts || {})[k] > 0));
  const linked = chs.some(d => Object.entries(d.accounts || {}).some(([k, v]) => v && k !== 'facebook'));
  const first = (S.st.channels || [])[0];
  const steps = [
    { t: 'Install Neesmo', ok: true },
    { t: 'Add your license key', ok: ['licensed', 'owner'].includes(l.state), go: () => { if ($('#pop-s').hidden) $('#gear').click(); showTab('license'); } },
    { t: 'Connect your channel', ok: linked, go: () => window.studioNewAgent() },
    { t: 'Make your own style or character', ok: localStorage.getItem('neesmo-own-style') === '1', go: () => first ? openDash(first) : window.studioNewAgent() },
    { t: 'Make your first video', ok: made, go: () => first ? openDash(first) : window.studioNewAgent() }];
  const n = steps.filter(x => x.ok).length;
  if (n === 5) { if (el) el.hidden = true; return; }
  if (!el) { document.body.insertAdjacentHTML('beforeend', '<aside id="setup-card" aria-label="Get set up"></aside>'); el = $('#setup-card'); }
  const note = window.licenseNote ? window.licenseNote(l) : '';
  el.hidden = false;
  el.innerHTML = `<div class="sc-h"><b>Get set up</b><span>${n} of 5 done</span><button type="button" class="sc-x" aria-label="Hide this card">✕</button></div>
    <div class="sc-bar" role="progressbar" aria-valuemin="0" aria-valuemax="5" aria-valuenow="${n}"><i style="width:${n * 20}%"></i></div>
    <ul>${steps.map((x, i) => `<li class="${x.ok ? 'ok' : ''}">${x.ok ? `<span>✓ ${esc(x.t)}</span>` : `<button type="button" data-s="${i}">${esc(x.t)}</button>`}</li>`).join('')}</ul>
    ${note ? `<p class="sc-n">${esc(note)}</p>` : ''}`;
  el.querySelector('.sc-x').onclick = () => { (noAgent ? sessionStorage : localStorage).setItem('neesmo-setup-off', '1'); el.hidden = true; };
  el.querySelectorAll('li button').forEach(b => b.onclick = () => steps[+b.dataset.s].go());
}

const ROLE_ICON = { marketer: 'pen', producer: 'film', supervisor: 'check', main: 'check', analyst: 'chart' };
function ring(n, of) {
  const p = of ? n / of : 0, C = 2 * Math.PI * 24;
  return `<span class="ring" role="img" aria-label="${Math.round(p * 100)}% of videos live"><svg viewBox="0 0 60 60"><circle cx="30" cy="30" r="24"/><circle cx="30" cy="30" r="24" class="on" stroke-dasharray="${(p * C).toFixed(1)} ${C.toFixed(1)}"/></svg><b>${Math.round(p * 100)}%</b><small>live</small></span>`;
}
async function openChd(id, soft) {
  S.chd = id; const dlg = $('#chd'), box = $('#chd-b');
  let d; try { d = S.ch[id] = { ...(await G(chp(id))), _t: Date.now() }; } catch (x) { return soft ? undefined : say(x.message, 'vega'); }
  if (soft && (!dlg.open || S.vd || S.chd !== id)) return;
  const a = (lastAgents || []).find(x => x.id === id) || { name: id };
  dlg.style.setProperty('--a', AGENT_COLORS[id] || 'var(--c)');
  const c = d.counts || {}, s = d.settings || {}, r = d.running || {}, st = d.stats || {};
  const sub = d.warmup_left ? `Warm-up: ${d.warmup_left} days left` : d.in_trial ? `First week: every video waits for your OK` : s.auto_schedule ? 'Schedules by itself' : 'Every video waits for your OK';
  const vids = (d.videos || []).slice().reverse();
  if (soft && document.activeElement?.closest?.('#chd form, #chd-kick')) return;   // don't redraw under typing
  box.innerHTML = `<header><div><h2 id="chd-t">${esc(a.name)}</h2><small>${esc(sub)}${s.paused ? ' · paused' : ''}${d.warmup_left ? ' · <a href="#" id="chd-skipw">end warm-up</a>' : ''}</small></div>
    <div class="hb"><button type="button" id="chd-make" class="main">Make a video now</button><button type="button" id="chd-dash">Dashboard</button><button type="button" id="chd-set">Settings</button><button type="button" id="chd-full">${dlg.classList.contains('full') ? 'Exit full screen' : 'Full screen'}</button><button type="button" id="chd-x" aria-label="Close">✕</button></div></header>
    <section id="chd-kick"${d.kickoff ? '' : ' hidden'}></section>
    <div class="kp">
      <div class="k hero o"><span class="kh"><i class="ri" data-i="eye"></i><small>Views</small></span><b>${kfmt(st.views)}</b><small>across ${(d.platforms || ['youtube']).length} platform${(d.platforms || []).length > 1 ? 's' : ''}</small></div>
      <div class="k hero g"><div><span class="kh"><i class="ri" data-i="users"></i><small>${yt() ? 'Subscribers' : 'Followers'}</small></span><b>+${kfmt(st.subs)}</b><small>gained</small></div>${ring(c.posted || 0, (c.posted || 0) + (c.scheduled || 0) + (c.ready_for_review || 0) + (c.needs_owner || 0) + (c.stills_review || 0) + (c.stage_review || 0))}</div>
      <div class="k"><i class="ri" data-i="play"></i><b>${c.posted || 0}</b><small>live</small></div>
      <div class="k"><i class="ri" data-i="clock"></i><b>${c.scheduled || 0}</b><small>scheduled</small></div>
      <div class="k${(c.ready_for_review || 0) + (c.needs_owner || 0) + (c.stills_review || 0) + (c.stage_review || 0) ? ' hot' : ''}"><i class="ri" data-i="inbox"></i><b>${(c.ready_for_review || 0) + (c.needs_owner || 0) + (c.stills_review || 0) + (c.stage_review || 0)}</b><small>waiting for you</small></div>
      <div class="k"><i class="ri" data-i="coin"></i><b>$${(d.cost_usd || 0).toFixed(2)}</b><small>Claude use (est.)</small></div>
    </div>
    <nav class="roles" aria-label="Crew">${d.roles.map(x => `<span class="${d.busy && r.role === x.id ? 'on' : ''}"><i data-i="${ROLE_ICON[x.id] || 'spark'}"></i>${esc(x.label)}${d.busy && r.role === x.id ? ' · working' : ''}</span>`).join('')}</nav>
    <div class="cols">
      <section class="vlist"><h3>Videos</h3><div class="vids">${vids.map(v => vRow(id, v, d.platforms || ['youtube'])).join('') || '<small>No videos yet.</small>'}</div></section>
      <section><h3>Timeline</h3><ol class="ev">${(d.events || []).slice().reverse().map(e => `<li><small>${esc(ago(e.ts))}</small>${esc(e.text)}</li>`).join('') || '<li>Nothing yet.</li>'}</ol></section>
      <section><h3>Team board</h3><pre>${esc(lines(d.board) || 'The agents write to each other here.')}</pre>
        <h3 style="margin-top:12px">What it learned</h3><pre>${esc(lines(d.lessons) || 'Lessons appear after the first videos have numbers.')}</pre>
        <h3 style="margin-top:12px">Inspiration</h3><small>Pictures or clips to copy the feel of.</small>
        <input type="file" id="chd-insp" accept="image/*,video/mp4" multiple>
        <div id="chd-chars" hidden><h3 style="margin-top:12px">Character sheets</h3><small>One per main character, named after them (captain.png). Used in every shot.</small>
        <input type="file" id="chd-char" accept="image/png,image/jpeg,image/webp" multiple><button type="button" id="chd-cprompt">Copy ChatGPT prompt</button></div></section>
    </div>`;
  window.paintIcons?.(box);
  const q = sel => box.querySelector(sel);
  if (d.kickoff) kickoff(id, q('#chd-kick'), d);
  q('#chd-x').onclick = () => dlg.close();
  q('#chd-full').onclick = () => { dlg.classList.toggle('full'); openChd(id, true); };
  q('#chd-dash').onclick = () => openDash(id);
  q('#chd-set').onclick = async () => { dlg.close(); await loadAgentCfg(); const i = agCfg.agents.findIndex(x => x.id === id); if (i >= 0) { openAgentEditor(i); showAgTab('channel'); } };
  q('#chd-skipw') && (q('#chd-skipw').onclick = async e => { e.preventDefault(); if (!confirm(`There are still ${d.warmup_left} days to go. Skipping them can hurt your reach. Start anyway?`)) return; try { await J(chp(id) + '/warmup/done'); } catch (x) { return say(x.message, 'vega'); } openChd(id, true); });
  q('#chd-make').onclick = async () => { try { const r = await J(chp(id) + `/make`); say(r.ok ? `${a.name} started a new video.` : r.msg, 'vega'); openChd(id, true); } catch (x) { say(x.message, 'vega'); } };
  q('#chd-insp').onchange = async e => { let n = 0; for (const f of e.target.files) { const fd = new FormData(); fd.append('file', f);
    try { await J(chp(id) + `/inspiration`, fd); n++; } catch (x) { say(x.message, 'vega'); } } if (n) say('Thanks, the team will use it.', 'vega'); openChd(id, true); };
  G(chp(id) + '/render').then(r => { if (!r.cinematic) return; q('#chd-chars').hidden = false;
    q('#chd-cprompt').onclick = () => copyText(CHAR_PROMPT, 'Copied. Fill the [brackets] in ChatGPT.');
    q('#chd-char').onchange = e => upChars(id, e.target.files); }).catch(() => {});
  box.querySelector('.vids').onclick = e => { const b = e.target.closest('.vid'); if (b) openVideo(id, b.dataset.v); };
  if (!dlg.open) dlg.showModal();
}

// the owner's own cinematic styles: saved only on this computer, picked straight from the kickoff panel
function ownBlock(k) {
  const W = 'width:100%;box-sizing:border-box;margin:0';
  return `<div class="kown" style="margin-top:16px;border-top:1px solid var(--line,#444);padding-top:10px">
    <h3 style="margin:0 0 6px">Your own styles</h3>
    ${(k.own || []).map(o => `
      <div style="display:flex;gap:10px;align-items:center;border:1px solid var(--line,#444);border-radius:10px;padding:8px;margin-bottom:8px">
        ${o.preview ? `<img src="${esc(o.preview)}" alt="" style="width:56px;height:72px;object-fit:cover;border-radius:6px;flex:none">` : ''}
        <b style="flex:1;min-width:0">${esc(o.name)}</b>
        <button type="button" class="main" data-own="${esc(o.id)}" style="margin:0">Use</button>
        <button type="button" data-del="${esc(o.id)}" aria-label="Delete ${esc(o.name)}" title="Delete" style="padding:8px 10px">×</button></div>`).join('')
      || '<small>Cinematic styles you make yourself show up here. Only you can see them.</small>'}
    <div class="btns"><button type="button" id="kk-mk">+ Make your own style</button></div>
    <div id="kk-own" hidden>
      <input id="kk-on" placeholder="Style name, e.g. Low-Poly 3D" maxlength="60" style="${W};margin-top:8px;display:block">
      <textarea id="kk-op" rows="6" placeholder="Paste your style prompt: how every picture should look (art style, light, colours, camera)." style="${W};margin-top:8px"></textarea>
      <small style="display:block;margin-top:6px">Example picture (optional)</small>
      <input id="kk-oi" type="file" accept="image/*" style="${W};display:block">
      <small style="display:block;margin-top:6px;opacity:.7">It works like the cinematic studios: Neesmo films each shot in this look.</small>
      <div class="btns"><button type="button" class="main" id="kk-os">Save style</button></div></div></div>`;
}
function ownWire(id, el, d0) {
  const f = el.querySelector('#kk-own'), q = s => el.querySelector(s);
  q('#kk-mk').onclick = () => { f.hidden = !f.hidden; if (!f.hidden) q('#kk-on').focus(); };
  q('#kk-os').onclick = async () => { const b = q('#kk-os'), fd = new FormData();
    fd.append('name', q('#kk-on').value.trim()); fd.append('prompt', q('#kk-op').value.trim());
    if (!fd.get('name') || !fd.get('prompt')) return say('Give it a name and paste the style prompt.', 'vega');
    if (q('#kk-oi').files[0]) fd.append('image', q('#kk-oi').files[0]);
    b.disabled = true;
    try { await J('/styles/own', fd); say('Style saved.', 'vega'); } catch (x) { say(x.message, 'vega'); b.disabled = false; return; }
    kickoff(id, el, d0); };
  el.querySelectorAll('[data-del]').forEach(b => b.onclick = async () => { if (!confirm('Delete this style?')) return;
    try { await api('/api/studio/styles/own/' + encodeURIComponent(b.dataset.del), { method: 'DELETE' }); } catch (x) { say(x.message, 'vega'); } kickoff(id, el, d0); });
  el.querySelectorAll('[data-own]').forEach(b => b.onclick = async () => { b.disabled = true;
    try { await J(chp(id) + '/kickoff/own', { style_id: b.dataset.own }); } catch (x) { say(x.message, 'vega'); return kickoff(id, el, d0); }
    renderPick(id, el, () => charSheets(id, el, () => kickoff(id, el, d0)), () => kickLeave(id, el)); });
}

// kickoff: after the warm-up the owner confirms what the channel is about, then picks one of 3 styles
function kickLeave(id, el) {   // closed early: nothing saved, the picker stays reachable
  if (el.id === 'd-sheet-b') { $('#d-sheet').hidden = true; return dispatchEvent(new CustomEvent('neesmo:warmdone', { detail: id })); }
  el.hidden = true; delete S.ch[id]; openChd(id, true);
}
async function kickoff(id, el, d0) {
  clearTimeout(S.kickT);
  let k; try { k = await G(chp(id) + '/kickoff'); } catch { return; }
  if (!el.isConnected) return;
  // style picked but the filming choice never saved: the picker comes back until it is
  if (k.done && k.render_pending) return renderPick(id, el, () => charSheets(id, el, () => kickoff(id, el, d0)), () => kickLeave(id, el));
  if (k.done) { if (S.ch[id]) S.ch[id].kickoff = false;
    if (el.id === 'd-sheet-b') { $('#d-sheet').hidden = true; return dispatchEvent(new CustomEvent('neesmo:warmdone', { detail: id })); }   // dashboard: close the panel, refresh
    el.hidden = true; return openChd(id, true); }
  const yt = k.youtube, again = async (path, body) => { try { await J(chp(id) + path, body); } catch (x) { say(x.message, 'vega'); } kickoff(id, el, d0); };
  if (k.status === 'working') {
    el.innerHTML = `<h3>Finding styles…</h3><small>About a minute.</small>`;
    S.kickT = setTimeout(() => kickoff(id, el, d0), 3000); return;
  }
  if (k.status === 'ready' && k.options.length) {
    el.innerHTML = `<h3>Pick a style</h3><div class="kcards" style="display:grid;gap:10px;grid-template-columns:repeat(auto-fit,minmax(220px,1fr))">${k.options.map((o, i) => `
      <div class="kcard" style="border:1px solid var(--line,#444);border-radius:10px;padding:10px">
        ${o.preview ? (o.video ? `<video src="${esc(o.preview)}" muted loop playsinline autoplay style="width:100%;border-radius:8px"></video>` : `<img src="${esc(o.preview)}" alt="" style="width:100%;border-radius:8px">`) : ''}
        <b>${esc(o.name)}</b><br><small>${esc(o.look || '')}</small>
        <br><button type="button" class="main" data-i="${i}">Use</button></div>`).join('')}</div>
    <small style="display:block;margin-top:8px;opacity:.7">Pictures: <a href="/static/styles/CREDITS.md" target="_blank" rel="noopener">Lemo-Opuscar by Lemomo (CC BY 4.0)</a></small>
      <div class="btns"><button type="button" id="kk-more">3 others</button></div>${ownBlock(k)}`;
    ownWire(id, el, d0);
    el.querySelectorAll('.kcard .main').forEach(b => b.onclick = async () => { b.disabled = true;
      const o = k.options[+b.dataset.i];
      if (o.id.startsWith('hf-')) {   // cinematic studio: ask how to film it before the first video
        try { await J(chp(id) + '/kickoff/pick', { index: +b.dataset.i }); } catch (x) { say(x.message, 'vega'); return kickoff(id, el, d0); }
        return renderPick(id, el, () => charSheets(id, el, () => kickoff(id, el, d0)), () => kickLeave(id, el));
      }
      if (o.id !== 'pixel-zoom') return again('/kickoff/pick', { index: +b.dataset.i });
      try { await J(chp(id) + '/kickoff/pick', { index: +b.dataset.i }); } catch (x) { say(x.message, 'vega'); return kickoff(id, el, d0); }
      // Pixel Zoom: pictures come from the owner's own free Cloudflare account
      const cf = await G('/cloudflare').catch(() => ({ connected: true }));
      if (cf.connected) return kickoff(id, el, d0);
      el.innerHTML = `<h3>Pixel Zoom needs a free Cloudflare login</h3>${cfForm()}`;
      cfWire(el, () => { say('Cloudflare connected.', 'vega'); kickoff(id, el, d0); }); });
    el.querySelector('#kk-more').onclick = () => again('/kickoff/more', {});
    return;
  }
  el.innerHTML = `<h3>What is this ${yt ? 'channel' : 'account'} about?</h3>
    <textarea id="kk-topic" rows="3" style="width:100%">${esc(k.topic === 'not set yet' ? '' : k.topic)}</textarea>
    ${k.error ? `<p class="err">${esc(k.error)}</p>` : ''}
    <div class="btns"><button type="button" class="main" id="kk-go">Next</button></div>${ownBlock(k)}`;
  ownWire(id, el, d0);
  el.querySelector('#kk-go').onclick = () => { const topic = el.querySelector('#kk-topic').value.trim(); if (!topic) return say('Write a few words first.', 'vega'); localStorage.setItem('neesmo-own-style', '1'); again('/kickoff/topic', { topic }); };
}

// ---- how often Neesmo makes videos by itself: one slider, 5/day ... 1/day, then 6/week ... 1/week (+ weekday pills)
const CAD_DEF = { 1: [2], 2: [1, 4], 3: [0, 2, 4], 4: [0, 2, 4, 6], 5: [0, 1, 2, 3, 4], 6: [0, 1, 2, 3, 4, 5] };
const CAD_DAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
window.studioCadence = (el, cad) => {
  cad = cad && cad.per ? cad : { per: 'day', n: 1, days: [] };
  let step = cad.per === 'day' ? 5 - cad.n : 11 - cad.n, days = cad.per === 'week' ? [...cad.days] : [];
  const val = () => step <= 4 ? { per: 'day', n: 5 - step, days: [0, 1, 2, 3, 4, 5, 6] } : { per: 'week', n: 11 - step, days: [...days] };
  const fit = () => {   // the picked days always match the weekly count: drop the oldest, or add spread days
    const n = 11 - step; if (step <= 4) return;
    while (days.length > n) days.shift();
    for (const d of CAD_DEF[n]) if (days.length < n && !days.includes(d)) days.push(d);
    for (let d = 0; days.length < n; d++) if (!days.includes(d)) days.push(d);
  };
  el.innerHTML = `<div class="cad"><div class="cad-l"></div>
    <input type="range" class="cad-r" min="0" max="10" step="any" value="${step}" aria-label="Videos a day or a week">
    <div class="cad-e"><span>5 a day</span><span>1 a day</span><span>1 a week</span></div><div class="cad-d" role="group" aria-label="Days to post"></div></div>`;
  const r = el.querySelector('.cad-r'), lab = el.querySelector('.cad-l'), box = el.querySelector('.cad-d');
  const draw = () => {
    fit(); const v = val(); if (el._cb && el._get) el._cb(v);
    lab.textContent = `${v.n} video${v.n > 1 ? 's' : ''} a ${v.per}`; box.hidden = v.per !== 'week';
    box.innerHTML = CAD_DAYS.map((n, i) => `<button type="button" class="${days.includes(i) ? 'on' : ''}" data-d="${i}" aria-pressed="${days.includes(i)}">${n}</button>`).join('');
    box.querySelectorAll('[data-d]').forEach(b => b.onclick = () => { const d = +b.dataset.d; if (days.includes(d)) return; days.push(d); days.shift(); draw(); });
  };
  r.oninput = () => { const s = Math.round(+r.value); if (s !== step) { step = s; draw(); } };
  r.onchange = () => { r.value = step; };
  draw(); el._get = val;
};
window.studioCadenceSave = (id, el) => J(chp(id) + '/settings', { cadence: el._get() }, 'PUT');

// ---- first video: the owner writes the story idea + adds references, then presses "Make video"
// references: list + add + remove (inspiration/ in the agent folder); locked on the server after the draft is approved
async function refsBox(el, id, vid, onChange) {
  let r; try { r = await G(chp(id) + '/refs' + (vid ? '?video=' + encodeURIComponent(vid) : '')); } catch { el.innerHTML = ''; return; }
  const q = vid ? '?video=' + encodeURIComponent(vid) : '';
  const th = f => f.kind === 'image' ? `<img alt="" loading="lazy" src="${esc(f.url)}" data-big="${esc(f.url)}">` : `<span>${f.kind === 'video' ? 'Video' : 'File'}</span>`;
  el.innerHTML = `<div class="refs">${r.files.map(f => `<div class="ref" title="${esc(f.name)}">${th(f)}${r.locked ? '' : `<button type="button" class="x" data-rm="${esc(f.name)}" aria-label="Remove">×</button>`}</div>`).join('')}</div>
    ${r.locked ? '<p class="sec">Locked. The draft is approved.</p>' : `<label class="refadd"><input type="file" multiple hidden>+ Add files</label><p class="rerr err"></p>`}`;
  if (r.locked) return;
  const err = el.querySelector('.rerr'), done = () => { refsBox(el, id, vid, onChange); onChange?.(); };
  el.querySelector('input').onchange = async e => {
    const fs = [...e.target.files], grid = el.querySelector('.refs'); err.textContent = '';
    const tiles = fs.map(f => {   // faded preview + live spinner while each file uploads
      const t = document.createElement('div'); t.className = 'ref up'; t.title = f.name;
      const u = f.type.startsWith('image/') ? URL.createObjectURL(f) : '';
      t.innerHTML = (u ? `<img alt="" src="${u}">` : `<span>${f.type.startsWith('video/') ? 'Video' : 'File'}</span>`) + '<i class="spin"></i>';
      grid.appendChild(t); return [t, u]; });
    for (const [i, f] of fs.entries()) { const fd = new FormData(); fd.append('file', f);
      try { await J(chp(id) + '/refs' + q, fd); tiles[i][0].classList.remove('up'); }
      catch (x) { err.textContent = x.message; tiles.slice(i).forEach(([t]) => t.remove()); break; } }
    tiles.forEach(([, u]) => u && URL.revokeObjectURL(u));
    if (!err.textContent) done(); };
  el.querySelectorAll('[data-rm]').forEach(b => b.onclick = async () => { try { await J(chp(id) + '/refs/' + encodeURIComponent(b.dataset.rm) + q, null, 'DELETE'); } catch (x) { err.textContent = x.message; return; } done(); });
}
window.studioRefs = refsBox;
window.studioFirstVideo = async id => {
  const sh = $('#d-sheet'), el = $('#d-sheet-b'); sh.classList.remove('img'); el.hidden = false; el.innerHTML = '<small>Loading…</small>'; sh.hidden = false;
  let d; try { d = await G(chp(id) + '/first-video'); } catch (x) { el.innerHTML = `<p class="err">${esc(x.message)}</p>`; return; }
  el.innerHTML = `<h3>${d.next ? 'Create next video' : 'Create first video'}</h3>
    <label class="flab" for="fv-story">Story idea</label>
    <textarea id="fv-story" rows="4" style="width:100%" placeholder="What is the story about?">${esc(d.story)}</textarea>
    <label class="flab">References</label><div id="fv-refs"></div>
    <p class="err" id="fv-err"></p>
    <div class="btns"><button type="button" class="main" id="fv-go">Make video</button></div>`;
  refsBox(el.querySelector('#fv-refs'), id, null);
  el.querySelector('#fv-go').onclick = async e => {
    const story = el.querySelector('#fv-story').value.trim(), err = el.querySelector('#fv-err');
    if (!story) { err.textContent = 'Write a few words first.'; return; }
    e.target.disabled = true; err.textContent = '';
    try { await J(chp(id) + '/first-video', { story }); } catch (x) { err.textContent = x.message; e.target.disabled = false; return; }
    sh.hidden = true; say('Neesmo is starting your video.', 'vega'); window.dashRefresh?.();
  };
};

// one row of the video list: poster, #number + title, status, a couple of numbers per platform
function vRow(aid, v, plats) {
  const when = v.publish_at ? new Date(v.publish_at).toLocaleString([], { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }) : ago(v.created) + ' ago';
  const nums = plats.map(p => { const n = (v.nums || {})[p];
    return `<span class="pn p-${p}" title="${PLAT[p]}"><i>${p === 'youtube' ? 'YT' : 'IG'}</i>${n ? `<b>${kfmt(n.views)}</b> views · <b>${kfmt(n.likes)}</b> likes` : '<em>not posted</em>'}</span>`; }).join('');
  return `<button type="button" class="vid" data-v="${esc(v.id)}">${v.poster ? `<img src="${media(aid, v.poster)}" alt="" loading="lazy">` : '<img alt="">'}
    <div><b><span class="vno">${esc(v.chat || '#' + v.id)}</span> ${esc(v.title || 'Video ' + v.id)}</b>
    <span><span class="st-${esc(v.status)}">${esc(STATUS[v.status] || v.status)}</span> · ${esc(when)}</span><span class="nums">${nums}</span></div></button>`;
}

// ------------------------------------------------------------------ one video: numbers per platform + its own chat
const num = x => x == null ? '–' : typeof x === 'number' ? (Math.abs(x) >= 1e4 ? kfmt(x) : x.toLocaleString(undefined, { maximumFractionDigits: 1 })) : esc(x);
function chart(daily) {
  if (!daily?.length) return '<p class="none">Daily numbers appear a day after the video is posted.</p>';
  const W = 640, H = 220, L = 40, R = 40, T = 14, B = 26, n = daily.length, bw = (W - L - R) / n;
  const mv = Math.max(1, ...daily.map(x => x.views || 0)), ml = Math.max(1, ...daily.map(x => x.likes || 0));
  const y = (v, m) => T + (H - T - B) * (1 - v / m);
  const bars = daily.map((x, i) => `<rect x="${(L + i * bw + bw * .15).toFixed(1)}" y="${y(x.views || 0, mv).toFixed(1)}" width="${(bw * .7).toFixed(1)}" height="${(H - B - y(x.views || 0, mv)).toFixed(1)}"><title>${esc(x.d)}: ${Number(x.views) || 0} views</title></rect>`).join('');
  const pts = daily.map((x, i) => `${(L + i * bw + bw / 2).toFixed(1)},${y(x.likes || 0, ml).toFixed(1)}`);
  const grid = [0, .5, 1].map(f => `<line x1="${L}" x2="${W - R}" y1="${y(mv * f, mv)}" y2="${y(mv * f, mv)}"/><text x="${L - 6}" y="${y(mv * f, mv) + 4}" text-anchor="end">${kfmt(Math.round(mv * f))}</text><text x="${W - R + 6}" y="${y(ml * f, ml) + 4}">${kfmt(Math.round(ml * f))}</text>`).join('');
  const lab = daily.map((x, i) => i % Math.ceil(n / 7) ? '' : `<text x="${L + i * bw + bw / 2}" y="${H - 8}" text-anchor="middle">${esc(new Date(x.d).toLocaleDateString([], { day: 'numeric', month: 'short' }))}</text>`).join('');
  return `<div class="leg"><span class="lb">Views</span><span class="ll">Likes</span></div>
    <svg viewBox="0 0 ${W} ${H}" class="vc" role="img" aria-label="Daily views and likes"><g class="gr">${grid}</g><g class="bars">${bars}</g>
    <polyline class="ln" points="${pts.join(' ')}"/>${pts.map(p => `<circle class="dot" cx="${p.split(',')[0]}" cy="${p.split(',')[1]}" r="3"/>`).join('')}<g class="ax">${lab}</g></svg>`;
}
function topList(title, rows) {
  const m = Math.max(1, ...rows.map(r => r.views || 0));
  return `<div class="vcard"><h4>${esc(title)}</h4>${rows.map(r => `<div class="tr"><span>${esc(r.name)}</span><i style="width:${(100 * (r.views || 0) / m).toFixed(0)}%"></i><b>${num(r.views)}</b></div>`).join('')}</div>`;
}
function platPane(p, d) {
  if (!d.posted) return `<p class="none">This video is not on ${PLAT[p]} yet. Its numbers show here once it is posted.</p>`;
  const tiles = d.kpis.map(k => `<div class="tile"><small>${esc(k.label)}</small><b>${num(k.value)}</b>${k.delta == null ? '' : `<em class="${k.delta >= 0 ? 'up' : 'dn'}">${k.delta >= 0 ? '▲' : '▼'} ${Math.abs(k.delta)}%</em>`}</div>`).join('');
  return `<div class="vgrid"><div class="tiles">${tiles}</div><div class="vcard"><h4>Views &amp; Likes</h4>${chart(d.daily)}</div></div>
    <p class="cmp">Arrows compare with this channel's average video on ${PLAT[p]}.${d.pct_viewed != null ? ` Viewers watch ${num(d.pct_viewed)}% of it.` : ''}${d.subs != null ? ` ${num(d.subs)} ${p === 'youtube' ? 'subscribers' : 'followers'} gained.` : ''}</p>
    ${Object.keys(d.top || {}).length ? `<div class="tops">${Object.entries(d.top).map(([t, r]) => topList(t, r)).join('')}</div>` : ''}`;
}
function chatHtml(c) {
  const who = { owner: 'you', neesmo: 'vega' };
  return c.messages.map(m => `<p class="${who[m.role] || 'vega'}${m.error ? ' err' : ''}">${esc(m.text)}</p>`).join('')
    + (c.busy ? `<p class="vega wait">${c.busy === 'compacting' ? 'Tidying up this chat to keep it cheap…' : 'Working on it…'}</p>` : '');
}
// Voice samples sent with the first video: the owner hears a few ElevenLabs voices read its hook and picks one.
function voicePickHtml(aid, p) {
  const cur = p.samples.find(s => s.id === p.current), made = p.samples.find(s => s.id === p.made_with);
  const rows = p.samples.map(s => `<div class="vp-row${s.id === p.current && p.done ? ' on' : ''}"><span><b>${esc(s.name)}</b>${s.id === p.made_with ? ' <small>(this video)</small>' : ''}<small>${esc(s.desc || s.kind || '')}</small></span>
    <audio controls preload="none" src="${media(aid, s.file)}"></audio>
    ${s.id === p.current && p.done ? '<b class="vp-ok">✓ Chosen</b>' : `<button type="button" data-vp="${esc(s.id)}">Use this voice</button>`}</div>`).join('');
  const head = p.done
    ? `<b>This channel's voice: ${esc(cur ? cur.name : '')}</b><p>Every next video uses it. You can still switch below.</p>`
    : `<b>Pick this channel's voice</b><p>${made ? `This video uses <b>${esc(made.name)}</b>. ` : ''}Here ${p.samples.length > 1 ? `are ${p.samples.length} voices` : 'is a voice'} from your ElevenLabs library reading ${p.samples.some(s => s.reads === 'hook') ? 'this video\'s hook' : 'a short sample'}. The one you pick speaks every next video.</p>`;
  const redo = p.done && p.current !== p.made_with ? '<div class="btns"><button type="button" data-vredo="1">Redo this video with it</button></div>' : '';
  return head + rows + redo;
}
async function openVideo(aid, vid, tab) {
  const box = $('#chd-b'), vp = chp(aid) + '/videos/' + encodeURIComponent(vid);
  let d; try { d = await G(vp); } catch (x) { return say(x.message, 'vega'); }
  const v = d.video, plats = Object.keys(d.platforms);
  tab = tab && plats.includes(tab) ? tab : plats[0];
  box.innerHTML = `<header><div><h2 id="chd-t"><span class="vno">${esc(d.chat.name)}</span> ${esc(v.title || 'Video ' + v.id)}</h2>
      <small>${esc(STATUS[v.status] || v.status)}${v.publish_at ? ' · ' + esc(new Date(v.publish_at).toLocaleString()) : ''}</small></div>
    <div class="hb"><button type="button" id="vd-back">← Videos</button><button type="button" id="chd-x" aria-label="Close">✕</button></div></header>
    <div class="vd">
      <div class="vmain">
        ${plats.length > 1 ? `<div class="ptabs" role="tablist">${plats.map(p => `<button type="button" role="tab" data-p="${esc(p)}" aria-selected="${p === tab}">${PLAT[p]}</button>`).join('')}</div>` : ''}
        <div id="vd-pane">${platPane(tab, d.platforms[tab])}</div>
        ${v.video ? `<video class="play" src="${media(aid, v.video)}" controls playsinline preload="metadata"></video>` : ''}
        ${v.hook ? `<p class="cmp"><b>Hook:</b> ${esc(v.hook)}</p>` : ''}
        ${v.voice_pick ? `<div class="guide" id="vd-voice">${voicePickHtml(aid, v.voice_pick)}</div>` : ''}
        ${v.post_text ? `<div class="guide" id="vd-post"><b>Post it yourself</b>
          <p>1. <a href="${media(aid, v.video)}" download>Download the video</a>. 2. Upload it${v.publish_at ? ` around ${esc(new Date(v.publish_at).toLocaleString([], { weekday: 'short', hour: '2-digit', minute: '2-digit' }))}` : ''} and paste this text. 3. Press "I posted it".</p>
          <label>Title</label><textarea readonly rows="2" data-cp>${esc(v.post_text.title)}</textarea>
          <label>Description</label><textarea readonly rows="5" data-cp>${esc(v.post_text.description)}</textarea>
          ${v.post_text.tags.length ? `<label>Tags</label><textarea readonly rows="2" data-cp>${esc(v.post_text.tags.join(', '))}</textarea>` : ''}
          <label for="vd-url">Link to the posted video (optional: then Neesmo can read its numbers)</label><input id="vd-url" placeholder="https://youtube.com/shorts/…" autocomplete="off">
          <p class="err" id="vd-perr"></p><div class="btns"><button type="button" class="main" id="vd-posted">I posted it</button></div></div>` : ''}
      </div>
      <aside class="vchat"><h3>Chat ${esc(d.chat.name)}</h3><div class="vlog" id="vd-log">${chatHtml(d.chat)}</div>
        <form id="vd-f"><input id="vd-q" placeholder="Ask for a change to ${esc(d.chat.name)}" autocomplete="off"><button type="submit">Send</button></form>
        <small class="ctx">${d.chat.ctx_pct ? `Chat memory ${d.chat.ctx_pct}% full` : ''}</small></aside>
    </div>`;
  const q = sel => box.querySelector(sel);
  const log = q('#vd-log'); log.scrollTop = log.scrollHeight;
  q('#chd-x').onclick = () => $('#chd').close();
  q('#vd-back').onclick = () => { clearTimeout(S.vt); S.vd = null; openChd(aid); };
  box.querySelectorAll('.ptabs button').forEach(b => b.onclick = () => { box.querySelectorAll('.ptabs button').forEach(x => x.setAttribute('aria-selected', String(x === b))); q('#vd-pane').innerHTML = platPane(b.dataset.p, d.platforms[b.dataset.p]); });
  const paint = c => { log.innerHTML = chatHtml(c); log.scrollTop = log.scrollHeight; q('.ctx').textContent = c.ctx_pct ? `Chat memory ${c.ctx_pct}% full` : '';
    clearTimeout(S.vt); if (c.busy) S.vt = setTimeout(poll, 3000); };
  const poll = async () => { if (S.vd !== vid || !$('#chd').open) return; try { paint(await G(vp + '/chat')); } catch {} };
  q('#vd-f').onsubmit = async e => { e.preventDefault(); const t = q('#vd-q').value.trim(); if (!t) return; q('#vd-q').value = '';
    try { paint(await J(vp + '/chat', { text: t })); } catch (x) { say(x.message, 'vega'); } };
  box.querySelectorAll('[data-cp]').forEach(t => t.onclick = () => { t.select(); navigator.clipboard?.writeText(t.value).catch(() => {}); });
  const vv = q('#vd-voice'); if (vv) vv.onclick = async e => {
    const b = e.target.closest('[data-vp],[data-vredo]'); if (!b) return; b.disabled = true;
    try {
      if (b.dataset.vp) { v.voice_pick = await J(chp(aid) + '/voice/pick', { voice_id: b.dataset.vp }); vv.innerHTML = voicePickHtml(aid, v.voice_pick); }
      else { const s = v.voice_pick.samples.find(x => x.id === v.voice_pick.current);
        paint(await J(vp + '/chat', { text: `Redo this video's voice-over with the ElevenLabs voice "${s ? s.name : ''}" (voice_id ${v.voice_pick.current}). Keep everything else the same.` })); b.textContent = '✓ Asked in the chat'; }
    } catch (x) { say(x.message, 'vega'); b.disabled = false; } };
  const pb = q('#vd-posted'); if (pb) pb.onclick = async () => { pb.disabled = true;
    try { await J(vp + '/posted', { url: q('#vd-url').value.trim() }); delete S.ch[aid]; openVideo(aid, vid, tab); }
    catch (x) { q('#vd-perr').textContent = x.message; pb.disabled = false; } };
  S.vd = vid; if (d.chat.busy) S.vt = setTimeout(poll, 3000);
  if (!$('#chd').open) $('#chd').showModal();
}
$('#chd').addEventListener('click', e => { if (e.target.id === 'chd') e.target.close(); });
$('#chd').addEventListener('close', () => { S.chd = null; S.vd = null; clearTimeout(S.vt); });

// ------------------------------------------------------------------ @tags on the home composer
const tagbar = $('#tagbar');
const tagList = () => (lastAgents || []).map(a => ({ id: a.id, label: AGENT_SHORT[a.id] || a.name, color: AGENT_COLORS[a.id] }));
$('#q').addEventListener('input', () => {
  const v = $('#q').value, m = v.slice(0, $('#q').selectionStart).match(/@([\w-]*)$/);
  if (!m) { tagbar.hidden = true; return; }
  const k = m[1].toLowerCase(), hits = tagList().filter(a => a.id.includes(k) || a.label.toLowerCase().includes(k)).slice(0, 8);
  if (!hits.length) { tagbar.hidden = true; return; }
  tagbar.innerHTML = hits.map((a, i) => `<button type="button" role="option" class="${i ? '' : 'sel'}" style="--a:${esc(a.color || '')}" data-id="${esc(a.id)}">@${esc(a.label)}</button>`).join('');
  const r = $('#f').getBoundingClientRect(); tagbar.style.left = r.left + 'px'; tagbar.style.bottom = (innerHeight - r.top + 6) + 'px'; tagbar.hidden = false;
});
function pickTag(id) {
  const q = $('#q'), pos = q.selectionStart, before = q.value.slice(0, pos).replace(/@[\w-]*$/, '@' + id + ' ');
  q.value = before + q.value.slice(pos); q.focus(); q.setSelectionRange(before.length, before.length); tagbar.hidden = true;
}
tagbar.onmousedown = e => e.preventDefault();
tagbar.onclick = e => { const b = e.target.closest('[data-id]'); if (b) pickTag(b.dataset.id); };
$('#q').addEventListener('keydown', e => {
  if (tagbar.hidden) return;
  const all = [...tagbar.children], i = all.findIndex(b => b.classList.contains('sel'));
  if (e.key === 'Tab' || (e.key === 'Enter' && i >= 0)) { e.preventDefault(); e.stopPropagation(); pickTag(all[Math.max(0, i)].dataset.id); }
  else if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') { e.preventDefault(); all[i]?.classList.remove('sel'); all[(i + (e.key === 'ArrowRight' ? 1 : -1) + all.length) % all.length].classList.add('sel'); }
  else if (e.key === 'Escape') tagbar.hidden = true;
}, true);
$('#q').addEventListener('blur', () => setTimeout(() => { tagbar.hidden = true; }, 150));
const _submit = $('#f').onsubmit;
$('#f').onsubmit = async e => {
  const text = $('#q').value;
  if (!/(^|\s)@[\w-]+/.test(text)) return _submit(e);
  e.preventDefault(); tagbar.hidden = true;
  try {
    const r = await J('/tag', { text });
    if (!r.routed.length) return _submit(e);   // no such agent: ask Neesmo normally
    $('#q').value = ''; say(text, 'you');
    const names = r.routed.map(id => (lastAgents.find(a => a.id === id) || { name: id }).name).join(', ');
    say(`Sent to ${names}.${r.routed.some(isChan) ? ' Channel agents follow it from the next video.' : ''}`, 'vega');
  } catch (x) { say(x.message, 'vega'); }
};

// ------------------------------------------------------------------ approvals: the "may I schedule by myself?" question
const _openNote = openNote;
openNote = async id => {
  await _openNote(id);
  const n = notes.find(x => x.id === id);
  if (!n?.studio?.ask) { $('#ap-btns').dataset.ask = ''; return; }
  $('#ap-btns').dataset.ask = '1';
  $('#ap-what').textContent = n.body; $('#ap-details').hidden = true;
  $('#ap-yes').textContent = 'Yes, schedule by yourself'; $('#ap-no').textContent = 'No, keep asking me';
};
$('#ap-no').addEventListener('click', e => {
  if ($('#ap-btns').dataset.ask !== '1') return;
  e.stopImmediatePropagation(); decide('changes', 'No, keep asking me before scheduling.');
}, true);

// ------------------------------------------------------------------ agent settings: Channel tab
$('#ag-tabs').insertAdjacentHTML('beforeend', '<button type="button" role="tab" data-agtab="channel" aria-selected="false" hidden>Channel</button>');
$('#ag-form .agtab[data-agtab="plugins"]').insertAdjacentHTML('afterend', `<div class="agtab" data-agtab="channel" role="tabpanel" hidden>
  <div class="brand"><label class="bn-pick" title="Change banner"><img id="c-bn" alt="" hidden><span>Change banner</span><input type="file" id="c-bnf" accept="image/png,image/jpeg,image/webp" hidden></label>
    <label class="av-pick" title="Change avatar"><img id="c-av" alt="" hidden><i id="c-avl"></i><span>Edit</span><input type="file" id="c-avf" accept="image/png,image/jpeg,image/webp" hidden></label></div>
  <label for="c-name">Channel name</label><input id="c-name" maxlength="40" placeholder="e.g. Bitesized History">
  <p id="b-err" role="alert"></p><div class="btns"><button type="button" id="b-save">Save name and pictures</button></div>
  <h3 class="c-h">Posting</h3>
  <div class="row"><div><label id="l-cas">Schedule by itself</label><small class="sub" id="cas-note">Posts without asking.</small></div><button type="button" class="tog" role="switch" id="c-auto" aria-labelledby="l-cas"></button></div>
  <div id="c-cadw"><label>How often</label><div id="c-cad"></div></div>
  <label>Post times</label><div id="c-times" class="tms"></div>
  <div class="row"><div><label id="l-tz">Time zone</label></div><select id="c-tz" class="tzb" aria-labelledby="l-tz"></select></div>
  <div class="row"><div><label id="l-mw">Add 'Made with Neesmo' to video descriptions</label></div><button type="button" class="tog" role="switch" id="c-mw" aria-labelledby="l-mw"></button></div>
  <div class="row"><div><label id="l-man">Automatically post</label><small class="sub" id="man-note"></small></div><button type="button" class="tog" role="switch" id="c-man" aria-labelledby="l-man"></button></div>
  <div class="row" id="c-warm-row" hidden><div><label>Warm-up</label><small class="sub" id="c-warm-st"></small></div><button type="button" id="c-warm">Done</button><style>#c-warm,#c-warm:hover,#c-warm.done{background:#14E2A1 !important;border-color:#14E2A1 !important;color:#05261b !important;font-weight:600}#c-warm.done{opacity:1;cursor:default}</style></div>
  <div id="c-cine" hidden><h3 class="c-h">Cinematic studio</h3>
    <div class="row"><div><label id="l-rnd">How it is filmed<i class="fok" id="c-rnd-ok" hidden aria-label="set"></i></label><small class="sub" id="c-rnd-s"></small></div><button type="button" id="c-rnd">Change</button></div>
    <div class="row"><div><label id="l-drf">Approve drafts first</label></div><button type="button" class="tog" role="switch" id="c-drf" aria-labelledby="l-drf"></button></div></div>
  <div id="c-plats" class="c-plats"></div>
  <div class="row" id="c-seo-row"><div><label>Help YouTube find you</label><small class="sub">Keywords, pitch and tags.</small></div><button type="button" id="c-seo">Open</button></div>
  <div class="row"><div><label id="l-cp">Pause this agent</label></div><button type="button" class="tog" role="switch" id="c-pause" aria-labelledby="l-cp"></button></div>
  <p id="c-err" role="alert"></p><div class="btns"><button type="button" id="c-save">Save channel settings</button></div></div>`);
const tog = (el, on) => el.setAttribute('aria-checked', String(!!on));
$('#c-drf').onclick = () => { const on = $('#c-drf').getAttribute('aria-checked') === 'true';
  if (on && !confirm('Turn off draft approval? Neesmo will go straight to the full-quality video. Quality might drop: you no longer catch a wrong shot at the cheap draft stage.')) return;
  tog($('#c-drf'), !on); };
const manNote = () => { $('#man-note').textContent = $('#c-man').getAttribute('aria-checked') === 'true' ? 'Neesmo is automatically posting' : 'You download and post by hand.'; };
$('#c-man').onclick = () => { tog($('#c-man'), $('#c-man').getAttribute('aria-checked') !== 'true'); manNote(); };
// iPhone-alarm style time picker: an hour wheel and a minute wheel that snap to the middle row
const TM_ROW = 34, TM_DEF = ['09:00', '13:30', '17:00', '19:30', '21:30'];
const tmWheel = v => {
  const val = (/^\d\d:\d\d$/.test(v) ? v : '13:30').split(':').map(Number), w = document.createElement('div'); w.className = 'tmw';
  const col = (n, k, lab) => `<div class="tmc" tabindex="0" role="spinbutton" aria-label="${lab}" aria-valuemin="0" aria-valuemax="${n - 1}" aria-valuenow="${val[k]}">${Array.from({ length: n }, (_, i) => `<div>${String(i).padStart(2, '0')}</div>`).join('')}</div>`;
  w.innerHTML = col(24, 0, 'Hour') + '<b>:</b>' + col(60, 1, 'Minute');
  w.querySelectorAll('.tmc').forEach((c, k) => {
    const set = () => { c.scrollTop = val[k] * TM_ROW; };
    new ResizeObserver(() => { if (c.clientHeight) set(); }).observe(c);   // also fires when the tab becomes visible
    c.addEventListener('scroll', () => { const i = Math.max(0, Math.min(c.children.length - 1, Math.round(c.scrollTop / TM_ROW))); if (i !== val[k]) { val[k] = i; c.setAttribute('aria-valuenow', i); } }, { passive: true });
    c.addEventListener('keydown', e => { const d = { ArrowDown: 1, ArrowUp: -1 }[e.key]; if (!d) return; e.preventDefault(); val[k] = (val[k] + d + c.children.length) % c.children.length; c.setAttribute('aria-valuenow', val[k]); set(); });
  });
  w._get = () => val.map(x => String(x).padStart(2, '0')).join(':');
  return w;
};
let tmKeep = [];
// wheels stay folded to one row; a tap unfolds one, a tap anywhere else folds it again
const tmFold = () => document.querySelectorAll('#c-times .tmb.open').forEach(b => b.classList.remove('open'));
document.addEventListener('pointerdown', e => { if (!e.target.closest('#c-times .tmb.open')) tmFold(); }, true);
const tmGet = () => [...document.querySelectorAll('#c-times .tmw')].map(w => w._get());
const tmDraw = (n, src) => {   // one wheel box per post a day (one box for weekly posting)
  const box = $('#c-times'), have = src || tmGet(); tmKeep = src ? [...src] : [...have, ...tmKeep.slice(have.length)];   // keep times hidden by a lower count
  const out = [...new Set(tmKeep)].slice(0, n);
  for (const t of TM_DEF) if (out.length < n && !out.includes(t)) out.push(t);
  box.innerHTML = ''; out.forEach((t, i) => { const b = document.createElement('div'); b.className = 'tmb';
    b.onclick = () => { if (b.classList.contains('open')) return; tmFold(); b.classList.add('open'); }; b.append(tmWheel(t)); box.append(b); });
};
const tzFill = cur => {
  let z = []; try { z = Intl.supportedValuesOf('timeZone'); } catch {}
  if (!z.includes(cur)) z = [cur, ...z];
  $('#c-tz').innerHTML = z.map(t => `<option value="${esc(t)}"${t === cur ? ' selected' : ''}>${esc(t.replace(/_/g, ' '))}</option>`).join('');
};
for (const t of ['#c-auto', '#c-pause', '#c-mw']) $(t).onclick = () => { if (!$(t).disabled) tog($(t), $(t).getAttribute('aria-checked') !== 'true'); };
const _openAgentEditor = openAgentEditor;
openAgentEditor = i => {
  _openAgentEditor(i);
  const a = agCfg.agents[i], on = a && isChan(a.id);
  $('#ag-tabs [data-agtab="channel"]').hidden = !on;
  if (!on) return;
  $('#ag-form').dataset.chan = a.id;
  G(chp(a.id)).then(d => {
    const s = d.settings || {};
    showBrand(a, d);
    tog($('#c-auto'), s.auto_schedule); tog($('#c-pause'), s.paused); tog($('#c-mw'), s.made_with);
    $('#c-seo-row').hidden = !(s.platforms || ['youtube']).includes('youtube');
    $('#c-seo').onclick = () => { $('#ag').close(); ytSeo(a.id); };
    G(chp(a.id) + '/ytseo?peek=true').then(y => { const b = $('#c-seo'); document.querySelector('#c-seo-edit')?.remove();
      if (y.done) { b.textContent = 'Done'; b.style.cssText = 'background:#14E2A1;color:#05261b;border-color:#14E2A1;font-weight:700;pointer-events:none';
        let w = b.parentNode.id === 'c-seo-grp' ? b.parentNode : null; if (!w) { w = document.createElement('span'); w.id = 'c-seo-grp'; w.style.cssText = 'display:flex;gap:8px;align-items:center;flex:none'; b.replaceWith(w); w.append(b); }
        b.insertAdjacentHTML('beforebegin', '<button type="button" id="c-seo-edit">Edit</button>'); $('#c-seo-edit').onclick = () => { $('#ag').close(); ytSeo(a.id); }; }
      else { b.textContent = 'Open'; b.style.cssText = ''; } }).catch(() => {});
    tog($('#c-man'), !s.manual_post); manNote();
    tog($('#c-drf'), s.draft_approval !== false);
    G(chp(a.id) + '/render').then(r => { $('#c-cine').hidden = !r.cinematic; $('#c-rnd-s').textContent = String(r.text || '').split(';')[0].replace(/\.$/, ''); $('#c-rnd-ok').hidden = !r.render;
      $('#c-rnd').onclick = () => renderDialog(a.id); }).catch(() => { $('#c-cine').hidden = true; });
    platRows(a.id, d);
    $('#c-warm-row').hidden = d.warmup_left == null;
    $('#c-warm-st').textContent = d.warmup_left > 0 ? `${d.warmup_left} day${d.warmup_left === 1 ? '' : 's'} left.` : '';
    $('#c-warm').disabled = false; $('#c-warm').classList.remove('done');
    $('#c-warm').onclick = async () => {
      if (d.warmup_left > 0 && !confirm(`There are still ${d.warmup_left} days to go. Skipping them can hurt your reach. Start anyway?`)) return;
      const b = $('#c-warm'), st = $('#c-warm-st'), was = st.textContent;
      b.textContent = 'Done'; b.classList.add('done'); b.disabled = true; st.textContent = '';   // change right away
      try { await J(chp(a.id) + '/warmup/done'); delete S.ch[a.id]; dispatchEvent(new CustomEvent('neesmo:warmdone', { detail: a.id })); }
      catch (x) { b.textContent = 'Done'; b.classList.remove('done'); b.disabled = false; st.textContent = was; $('#c-err').textContent = x.message; }
    };
    $('#c-auto').disabled = d.in_trial || !!d.warmup_left;
    $('#cas-note').textContent = d.in_trial || d.warmup_left ? `Unlocks after ${S.st.trial_days} days.` : 'Posts without asking.';
    { const c = s.cadence || { per: 'day', n: s.videos_per_day || 1 }; const per = v => v.per === 'day' ? v.n : 1; tmDraw(per(c), s.post_times || ['13:30', '19:30']); $('#c-cad')._cb = v => tmDraw(per(v)); window.studioCadence($('#c-cad'), c); }
    tzFill(s.timezone || Intl.DateTimeFormat().resolvedOptions().timeZone); $('#c-err').textContent = '';
  }).catch(() => {});
};
// Accounts in channel settings: YouTube and Instagram, each with its status. A platform this edition doesn't include
// shows locked, with a link to Director Studio (both platforms).
const UPGRADE_URL = 'https://neesmo.eu/#pricing';
function platRows(aid, d) {
  const box = $('#c-plats'); if (!box) return;
  const mine = d.platforms || ['youtube'], ed = S.st?.platforms || ['youtube'], c = d.accounts || {};
  const row = (p, label, sub, btn) => `<div class="row c-plat ${p.cls}"><div><label>${p.icon}${label}</label><small class="sub">${sub}</small></div>${btn}</div>`;
  const P = [{ id: 'youtube', name: 'YouTube', ok: !!c.youtube, icon: '<i class="pl yt"></i>' },
             { id: 'instagram', name: 'Instagram + Facebook', ok: !!(c.instagram && c.facebook), part: !!(c.instagram || c.facebook), icon: '<i class="pl ig"></i>' }];
  box.innerHTML = '<h3 class="c-h">Accounts</h3>' + P.map(p => {
    if (!ed.includes(p.id)) return row({ ...p, cls: 'locked' }, p.name + ' <span class="lk">🔒 Director Studio</span>',
      'Not in your edition.',
      `<a class="btn" href="${UPGRADE_URL}" target="_blank" rel="noopener">Unlock</a>`);
    if (!mine.includes(p.id)) return row({ ...p, cls: 'off' }, p.name, 'Not added yet.',
      `<button type="button" data-addp="${p.id}">Add ${p.id === 'instagram' ? 'Instagram' : 'YouTube'}</button>`);
    const st = p.ok ? '<b class="okc">✓ Connected</b>' : p.part ? 'Half connected.' : 'Not connected.';
    return row({ ...p, cls: p.ok ? 'on' : '' }, p.name, st, `<button type="button" data-conp="${p.id}">${p.ok ? 'Manage' : 'Connect'}</button>`);
  }).join('') + '<p class="c-perr" role="alert"></p>';
  box.onclick = async e => {
    const add = e.target.closest('[data-addp]'), con = e.target.closest('[data-conp]');
    if (con) connectLater(aid);
    if (!add) return;
    add.disabled = true; add.textContent = 'Adding…';
    try { await J(chp(aid) + '/platforms/' + add.dataset.addp, {}); delete S.ch[aid]; platRows(aid, await G(chp(aid))); }
    catch (x) { box.querySelector('.c-perr').textContent = x.message; add.disabled = false; add.textContent = 'Try again'; }
  };
}
const _showAgTab = showAgTab;
showAgTab = t => { _showAgTab(t); if (t === 'channel') $('#ag-btns').hidden = true; };
$('#c-save').onclick = async () => {
  const id = $('#ag-form').dataset.chan;
  try {
    await J(chp(id) + `/settings`, {
      auto_schedule: $('#c-auto').getAttribute('aria-checked') === 'true', paused: $('#c-pause').getAttribute('aria-checked') === 'true', made_with: $('#c-mw').getAttribute('aria-checked') === 'true', draft_approval: $('#c-drf').getAttribute('aria-checked') === 'true', manual_post: $('#c-man').getAttribute('aria-checked') !== 'true',
      cadence: $('#c-cad')._get(), post_times: tmGet(),
      timezone: $('#c-tz').value || Intl.DateTimeFormat().resolvedOptions().timeZone }, 'PUT');
    $('#c-err').textContent = 'Saved.'; delete S.ch[id];
  } catch (x) { $('#c-err').textContent = x.message; }
};

// channel brand: name, avatar and banner, previewed before saving
function showBrand(a, d) {
  for (const k of ['av', 'bn']) $(`#c-${k}f`).value = '';
  const set = (img, p, v) => { img.hidden = !p; if (p) img.src = media(a.id, p) + '&v=' + encodeURIComponent(v ?? Date.now()); };
  set($('#c-av'), d.avatar, d.avatar_v); set($('#c-bn'), d.banner, d.banner_v);
  $('#c-avl').textContent = (a.short || a.name || '?').trim()[0] || '?'; $('#c-avl').hidden = !!d.avatar;
  $('#c-name').value = a.name || ''; $('#b-err').textContent = '';
}
for (const k of ['av', 'bn']) $(`#c-${k}f`).onchange = e => {
  const f = e.target.files[0]; if (!f) return;
  const img = $(`#c-${k}`); img.src = URL.createObjectURL(f); img.hidden = false; if (k === 'av') $('#c-avl').hidden = true;
};
$('#c-name').addEventListener('keydown', e => { if (e.key === 'Enter') { e.preventDefault(); $('#b-save').click(); } });
$('#b-save').onclick = async () => {
  const id = $('#ag-form').dataset.chan, fd = new FormData();
  fd.append('name', $('#c-name').value.trim());
  if ($('#c-avf').files[0]) fd.append('avatar', $('#c-avf').files[0]);
  if ($('#c-bnf').files[0]) fd.append('banner', $('#c-bnf').files[0]);
  $('#b-save').disabled = true; $('#b-err').textContent = 'Saving…';
  try {
    const r = await J(chp(id) + `/brand`, fd);
    const a = agCfg.agents.find(x => x.id === id);
    if (r.name) { $('#ag-title').textContent = r.name; $('#ag-name').value = r.name; if (a) a.name = r.name; }
    showBrand(a || { id, name: r.name }, r); $('#b-err').textContent = 'Saved.'; delete S.ch[id]; await loadAgents();
  } catch (x) { $('#b-err').textContent = x.message; }
  $('#b-save').disabled = false;
};

// ------------------------------------------------------------------ System settings: permissions, notifications, updates
// Settings › System › Logins: Pinterest (references) and Cloudflare (Pixel Zoom pictures). Secrets are never shown back.
async function paintLogins() {
  const pin = await G('/pinterest').catch(() => ({})), cf = await G('/cloudflare').catch(() => ({}));
  $('#s-pin-s').textContent = pin.connected ? `Connected${pin.email ? ' as ' + pin.email : ''}. Used for reference images.` : 'Not connected. Add it so neesmo can find reference images.';
  $('#s-pin-b').textContent = pin.connected ? 'Remove' : 'Connect';
  $('#s-pin-b').onclick = async () => {
    if (pin.connected) { await J('/pinterest', null, 'DELETE').catch(() => {}); return paintLogins(); }
    const f = $('#s-pin-f'); f.hidden = !f.hidden; f.innerHTML = pinForm('Log in', 'Cancel');
    pinWire(f, () => { f.hidden = true; paintLogins(); });
  };
  $('#s-cf-s').textContent = cf.connected ? 'Connected. Pixel Zoom pictures are made on your Cloudflare account.' : 'Not connected. Needed for the Pixel Zoom style.';
  $('#s-cf-b').textContent = cf.connected ? 'Remove' : 'Connect';
  $('#s-cf-b').onclick = async () => {
    if (cf.connected) { await J('/cloudflare', null, 'DELETE').catch(() => {}); return paintLogins(); }
    const f = $('#s-cf-f'); f.hidden = !f.hidden; f.innerHTML = cfForm(); cfWire(f, () => { f.hidden = true; paintLogins(); });
  };
}

function cfForm() {
  return `<div class="lform"><p>Pixel Zoom draws its pictures with FLUX on <b>Cloudflare Workers AI</b>. The free plan (no card needed) covers about 25 videos a day.</p>
    <ol><li>Make a free account on <a href="https://dash.cloudflare.com/sign-up" target="_blank" rel="noopener">cloudflare.com</a>.</li>
    <li>Copy your <b>Account ID</b>: Cloudflare dashboard, Account home, the ⋯ menu next to your account, Copy account ID.</li>
    <li>My Profile › API Tokens › Create Token › template <b>Workers AI</b> › Create. Copy the token.</li>
    <li>Paste both below. They stay on this computer (<code>~/.env</code>) and the token is never shown again.</li></ol>
    <label>Account ID<input data-in="cf-a" autocomplete="off" spellcheck="false" placeholder="32 letters and numbers"></label>
    <label>API token<input data-in="cf-t" type="password" autocomplete="off" spellcheck="false"></label>
    <p class="err" data-cf-err hidden></p>
    <div class="btns"><button type="button" class="main" data-cf="save">Save</button></div></div>`;
}
function cfWire(root, after) {
  root.querySelector('[data-cf="save"]').onclick = async e => {
    const er = root.querySelector('[data-cf-err]'), b = e.currentTarget; er.hidden = true; b.disabled = true;
    try {
      await J('/cloudflare', { account: root.querySelector('[data-in="cf-a"]').value.trim(), token: root.querySelector('[data-in="cf-t"]').value.trim() });
      root.querySelector('[data-in="cf-t"]').value = ''; after(true);
    } catch (x) { er.textContent = x.message; er.hidden = false; }
    b.disabled = false;
  };
}

function settingsBlock() {
  const st = S.st, sys = $('.tab[data-tab="system"]');
  let el = $('#studio-sys');
  if (!el) {
    (sys.querySelector('#lang-sys') || sys).insertAdjacentHTML(sys.querySelector('#lang-sys') ? 'afterend' : 'afterbegin', `<div id="studio-sys">
      <h3>Neesmo Studio</h3>
      <div class="grp">
        <div class="row"><i class="ri" data-i="shield"></i><div class="rl"><label id="l-sap">Auto permissions</label><small class="sub">Fewer questions.</small></div><button type="button" class="tog" role="switch" id="s-ap" aria-labelledby="l-sap"></button></div>
        <div class="row col"><div class="rh"><i class="ri" data-i="bell"></i><span class="rl" id="l-snt">Phone notifications</span></div>
          <div class="seg sm" id="s-nt" role="radiogroup" aria-labelledby="l-snt"><button type="button" role="radio" data-v="important">Important</button><button type="button" role="radio" data-v="all">Everything</button><button type="button" role="radio" data-v="off">Off</button></div></div>
      </div>
      <h3>Logins</h3>
      <div class="grp" id="s-logins">
        <div class="row col"><div class="rh"><i class="ri" data-i="palette"></i><div class="rl"><span>Pinterest</span><small class="sub" id="s-pin-s">References for videos.</small></div><button type="button" class="ib" id="s-pin-b"></button></div><div id="s-pin-f" hidden></div></div>
        <div class="row col"><div class="rh"><i class="ri" data-i="key"></i><div class="rl"><span>Cloudflare</span><small class="sub" id="s-cf-s">Pixel Zoom pictures. Free.</small></div><button type="button" class="ib" id="s-cf-b"></button></div><div id="s-cf-f" hidden></div></div>
      </div>
      <h3>Updates</h3>
      <div class="grp">
        <div class="row"><i class="ri" data-i="tag"></i><small class="rl">Version</small><small id="s-ver"></small></div>
        <div class="row"><i class="ri" data-i="refresh"></i><div class="rl"><label id="l-sau">Update by itself</label><small class="sub">Free. Your settings stay.</small></div><button type="button" class="tog" role="switch" id="s-au" aria-labelledby="l-sau"></button></div>
        <div class="row"><small id="s-upd" class="rl"></small><span class="btns"><button type="button" id="s-chk" class="ib"><i data-i="refresh"></i>Check</button><button type="button" id="s-go" class="ib main" hidden><i data-i="download"></i>Update now</button></span></div>
      </div>
    </div>`);
    paintIcons(sys);
    el = $('#studio-sys');
    $('#s-ap').onclick = async () => { const on = $('#s-ap').getAttribute('aria-checked') !== 'true'; tog($('#s-ap'), on); try { await J('/settings', { auto_permissions: on }); } catch (x) { tog($('#s-ap'), !on); $('#s-upd').textContent = x.message; } };
    $('#s-au').onclick = async () => { const on = $('#s-au').getAttribute('aria-checked') !== 'true'; tog($('#s-au'), on); try { await J('/settings', { auto_update: on }); } catch (x) { tog($('#s-au'), !on); $('#s-upd').textContent = x.message; } };
    $('#s-nt').onclick = e => { const b = e.target.closest('[data-v]'); if (!b) return; paintNt(b.dataset.v); J('/settings', { notify: b.dataset.v }).catch(x => { $('#s-upd').textContent = x.message; }); };
    $('#s-chk').onclick = async () => { $('#s-upd').textContent = 'Checking…'; try { S.st.update = await G('/update'); paintUpd(); } catch (x) { $('#s-upd').textContent = x.message; } };
    $('#s-go').onclick = async () => {
      $('#s-go').disabled = true; $('#s-upd').textContent = 'Updating… Neesmo restarts by itself.';
      try { const r = await J('/update'); $('#s-upd').textContent = r.msg; if (r.ok && r.backup) setTimeout(() => location.reload(), 9000); }
      catch (x) { $('#s-upd').textContent = x.message; }
      $('#s-go').disabled = false;
    };
  }
  if (!S.loginsPainted) { S.loginsPainted = true; paintLogins(); }
  tog($('#s-ap'), st.auto_permissions); tog($('#s-au'), st.auto_update); paintNt(st.notify || 'important');
  $('#s-ver').textContent = `${st.version} · ${st.studio_label || platform() + ' edition'}`;
  paintUpd();
}
function paintNt(v) { for (const b of document.querySelectorAll('#s-nt [data-v]')) b.setAttribute('aria-checked', String(b.dataset.v === v)); }
function paintUpd() {
  const u = S.st.update || {};
  $('#s-upd').textContent = u.available ? `New: ${u.latest}${u.notes ? ' · ' + u.notes : ''}` : u.error ? 'Could not check right now.' : u.latest ? 'Up to date.' : '';
  $('#s-go').hidden = !u.available;
}

refresh().then(() => loadAgents());
setInterval(() => { if (!document.hidden) refresh(); }, 30000);


// ------------------------------------------------------------------ cinematic studios: character sheets
const CHAR_PROMPT = `Make a character reference sheet for an AI video. I will use it as the reference picture for this character in every shot, so it must be clear and consistent.

Character: [NAME], [role in the story]. [Age, build and height]. [Face: shape, eyes, skin, scars or marks]. [Hair]. [Clothes and armour, with colours]. [Props or weapons they always carry]. [Personality in one line, e.g. brave but tired].
Video style: [the look of my video, e.g. early-2000s video game cutscene, 3D, warm sunset light].

Layout, on one plain light-grey background:
- Top row: full body front view, 3/4 view, side view and back view, standing in a neutral pose, all the same size.
- Bottom row: four head close-ups: neutral, happy, angry, surprised.
Same proportions, face, colours and outfit in every view. Even soft studio light, no background scenery, no text, no labels, no logos, no watermark. Landscape 16:9, high detail.`;
function copyText(t, msg) {
  const ok = () => say(msg, 'vega');
  if (navigator.clipboard && window.isSecureContext) return navigator.clipboard.writeText(t).then(ok, () => fallback());
  fallback();
  function fallback() { const a = document.createElement('textarea'); a.value = t; a.style.position = 'fixed'; a.style.opacity = '0'; document.body.appendChild(a); a.select();
    try { document.execCommand('copy'); ok(); } catch { say('Could not copy. Select the prompt and copy it by hand.', 'vega'); } a.remove(); }
}
async function upChars(aid, files) {
  let n = 0;
  for (const f of files) { const fd = new FormData(); fd.append('file', f);
    try { await J(chp(aid) + '/characters', fd); n++; } catch (x) { say(x.message, 'vega'); } }
  if (n) say(`${n} character sheet${n > 1 ? 's' : ''} saved. Neesmo uses them in every shot.`, 'vega');
  return n;
}
// after picking a cinematic studio: suggest character sheets for consistent characters (optional)
function charSheets(aid, el, done) {
  el.innerHTML = `<h3>Character sheets (optional)</h3>
    <p>Keeps each character looking the same in every shot.</p>
    <ol><li>Copy the prompt.</li>
      <li>In ChatGPT, fill the [brackets]. One character per sheet.</li>
      <li>Upload the picture, named after the character (captain.png).</li></ol>
    <div class="btns"><button type="button" id="cs-copy">Copy ChatGPT prompt</button></div>
    <div class="lform"><label>Character sheets<input type="file" id="cs-files" accept="image/png,image/jpeg,image/webp" multiple></label></div>
    <div class="btns"><button type="button" id="cs-skip">Skip</button><button type="button" class="main" id="cs-done" hidden>Done</button></div>`;
  el.querySelector('#cs-copy').onclick = () => copyText(CHAR_PROMPT, 'Copied. Fill the [brackets] in ChatGPT.');
  el.querySelector('#cs-files').onchange = async e => { if (await upChars(aid, e.target.files)) { el.querySelector('#cs-done').hidden = false; el.querySelector('#cs-skip').textContent = 'Skip the rest'; } };
  el.querySelector('#cs-skip').onclick = done; el.querySelector('#cs-done').onclick = done;
}

// ------------------------------------------------------------------ cinematic studios: how to film
// The AI video plan the owner already pays for, this computer's graphics card (a local model from the shortlist),
// or RunPod (the owner's own account: they pick a model, then one of the suggested cards).
function renderDialog(aid) {
  let d = $('#rndlg');
  if (!d) { document.body.insertAdjacentHTML('beforeend', '<dialog class="chd" id="rndlg" aria-label="How to film"><button type="button" class="dx" aria-label="Close" style="position:absolute;top:12px;right:12px;z-index:3;width:32px;height:32px;padding:0;border-radius:50%">✕</button><div class="rp" id="rndlg-b"></div></dialog>'); d = $('#rndlg'); d.querySelector('.dx').onclick = () => d.close(); }
  d.showModal(); renderPick(aid, $('#rndlg-b'), () => d.close());
}
// done = a final choice was saved. later = closed early: nothing is saved, so the picker stays open to reopen.
async function renderPick(aid, el, done, later) {
  later = later || done; el.classList.add('rpk');
  el.innerHTML = '<h3>How should Neesmo film this?</h3><small>Checking your computer…</small>';
  const o = await G('/render/options').catch(() => null);
  if (!o) { el.innerHTML = '<p class="err">Could not load the options.</p><div class="btns"><button type="button" id="rp-later">Close</button></div>'; el.querySelector('#rp-later').onclick = later; return; }
  const M = id => o.models.find(m => m.id === id), save = async body => {
    try { const r = await J(chp(aid) + '/render', { ...body, aspect: frame }, 'PUT'); say('Filming: ' + r.text, 'vega');
      if (r.hf_needed) return hfSteps(el, () => { window.dashRefresh?.(); done(); }); done(); }
    catch (x) { const e = el.querySelector('.err'); if (e) { e.textContent = x.message; e.hidden = false; } }
  };
  const g = o.gpu, sg = o.suggest, rec = sg.mode;
  let frame = (await G(chp(aid) + '/render').catch(() => ({})))?.render?.aspect || '9:16';
  const frameRow = () => `<div class="rframe"><small>Format</small>${[['9:16', 'Vertical 9:16'], ['16:9', 'Horizontal 16:9']].map(([v, t]) => `<button type="button" class="nm${v === frame ? ' sel' : ''}" data-frame="${v}">${t}</button>`).join('')}</div>`;
  const card = (m, t, sub) => `<button type="button" class="look" data-m="${m}"><b>${t}${m === rec || (m === 'provider' && !g) ? ' ✓' : ''}</b><small>${sub}</small></button>`;
  el.innerHTML = `<h3>How should Neesmo film this?</h3>
    ${g ? `<small>Your card: <b>${esc(g.name)}</b>, ${g.vram_gb} GB.</small>` : ''}
    ${frameRow()}
    <div class="looks">${card('provider', 'My video plan', 'Higgsfield, Kling, Veo…')}
      ${card('local', 'This computer', g ? `Free. ${g.vram_gb} GB card.` : 'Needs 8 GB or more.')}
      ${card('runpod', 'RunPod', 'Pay only while it films.')}</div>
    <p class="err" hidden></p><div class="btns"><button type="button" id="rp-later">Decide later</button></div>`;
  el.querySelector('#rp-later').onclick = later;
  el.querySelectorAll('[data-frame]').forEach(b => b.onclick = () => { frame = b.dataset.frame; el.querySelectorAll('[data-frame]').forEach(x => x.classList.toggle('sel', x === b)); });
  el.querySelector('.looks').onclick = e => { const b = e.target.closest('[data-m]'); if (!b) return; ({ provider, local, runpod })[b.dataset.m](); };
  const back = '<button type="button" data-back>Back</button>';
  const wireBack = () => el.querySelector('[data-back]').onclick = () => renderPick(aid, el, done, later);
  const yn = v => v ? 'Yes' : 'No';
  const models = (pick, fit) => `<table class="rtab"><thead><tr><th>Model</th><th>VRAM min / best</th><th>Clip</th><th>Quality</th><th>Sound</th><th>Pros</th><th>Cons</th></tr></thead><tbody>${o.models.map(m => {
    const no = fit && fit < m.min_vram;
    return `<tr class="${no ? 'no' : ''}"><td><button type="button" class="nm${m.id === pick ? ' sel' : ''}" data-mod="${m.id}"${no ? ' disabled' : ''}>${esc(m.name)}</button>${m.id === pick ? '<em> suggested</em>' : ''}</td><td>${m.min_vram} / ${m.rec_vram} GB</td><td>${esc(m.clip)}</td><td>${esc(m.quality)}</td><td>${yn(m.audio)}</td><td>${esc(m.pros || '')}</td><td>${esc(m.cons || '')}</td></tr>`; }).join('')}</tbody></table>`;
  function provider() {
    el.innerHTML = `<h3>Your video plan</h3>
      <div class="looks">${o.providers.map(p => `<button type="button" class="look" data-p="${p}"><b>${p}</b></button>`).join('')}</div>
      <small>Log in to its app or CLI on this computer first.</small>
      <p class="err" hidden></p><div class="btns">${back}</div>`;
    wireBack(); el.querySelectorAll('[data-p]').forEach(b => b.onclick = () => save({ mode: 'provider', provider: b.dataset.p }));
  }
  function local() {
    if (!g || g.vram_gb < 8) { el.innerHTML = `<h3>This computer</h3><p>No GPU with 8 GB or more found.</p><div class="btns">${back}<button type="button" class="main" id="go-rp">Use RunPod</button></div>`; wireBack(); el.querySelector('#go-rp').onclick = runpod; return; }
    el.innerHTML = `<h3>Local models</h3><small>Your card: ${g.vram_gb} GB. Click a name to pick.</small>
      ${models(sg.model, g.vram_gb)}<p class="err" hidden></p><div class="btns">${back}</div>`;
    wireBack(); el.querySelectorAll('[data-mod]').forEach(b => b.onclick = () => save({ mode: 'local', model: b.dataset.mod }));
  }
  function runpod() {
    el.innerHTML = `<h3>RunPod: pick a model</h3><small>Click a name. Next: the GPU.</small>${models('wan-2.2-vace')}<div class="btns">${back}</div>`;
    wireBack(); el.querySelectorAll('[data-mod]').forEach(b => b.onclick = () => runpodGpu(b.dataset.mod));
  }
  function runpodGpu(mid) {
    const m = M(mid); let pick = (o.runpod_gpus[mid].find(c => c.recommended) || o.runpod_gpus[mid][0]).name;
    const nv = mid === 'ltx-2.5' ? '<p><small>On RTX 5090 and Blackwell cards Neesmo uses the NVFP4 distilled LTX checkpoint. Larger models run quantised or with CPU offload when the card is tight.</small></p>' : '';
    el.innerHTML = `<h3>RunPod: rent a GPU</h3><small>For ${esc(m.name)}. Click a name to pick; the recommended one is selected. Neesmo turns it on only to film, then deletes it. Billed by the second.</small>
      <table class="rtab"><thead><tr><th>Option</th><th>GPU</th><th>VRAM</th><th>Price (Secure Cloud)</th></tr></thead><tbody>${o.runpod_gpus[mid].map(c =>
        `<tr><td>${esc(c.tier_label)}</td><td><button type="button" class="nm${c.name === pick ? ' sel' : ''}" data-gpu="${esc(c.name)}">${esc(c.name)}</button></td><td>${c.vram_gb} GB</td><td>${esc(c.price_text)}${c.live ? ' <em>live</em>' : ''}${c.stock && c.stock !== 'high' && c.stock !== 'medium' ? ' <em>' + esc(c.stock === 'low' ? 'low stock' : c.stock) + '</em>' : ''}</td></tr>`).join('')}</tbody></table>${nv}
      <div class="btns"><button type="button" data-back>Back</button><button type="button" class="main" id="rp-go">Use this GPU</button></div>`;
    el.querySelector('[data-back]').onclick = runpod;
    el.querySelectorAll('[data-gpu]').forEach(b => b.onclick = () => { pick = b.dataset.gpu; el.querySelectorAll('[data-gpu]').forEach(x => x.classList.toggle('sel', x === b)); });
    el.querySelector('#rp-go').onclick = () => runpodKey(mid, pick);
  }
  async function runpodKey(mid, gpu) {
    const have = (await G('/runpod').catch(() => ({}))).connected;
    if (have) return save({ mode: 'runpod', model: mid, gpu });
    el.innerHTML = `<h3>RunPod: connect</h3><ol>
      <li>Sign up at <a href="https://www.runpod.io" target="_blank" rel="noopener">runpod.io</a>. Add $10 credit.</li>
      <li>Account › Credentials › API Keys › Create API Key. Tick Pods read+write in Developer API and GraphQL API. Serverless: off.</li>
      <li>Paste it here.</li></ol>
      <div class="lform"><label>RunPod API key<input type="password" id="rp-key" autocomplete="off" spellcheck="false"></label></div>
      <p class="err" hidden></p><div class="btns"><button type="button" data-back>Back</button><button type="button" class="main" id="rp-save">Save</button></div>`;
    el.querySelector('[data-back]').onclick = () => runpodGpu(mid);
    el.querySelector('#rp-save').onclick = async () => {
      const e = el.querySelector('.err');
      try { await J('/runpod', { token: el.querySelector('#rp-key').value }); el.querySelector('#rp-key').value = ''; save({ mode: 'runpod', model: mid, gpu }); }
      catch (x) { e.textContent = x.message; e.hidden = false; }
    };
  }
}

// ------------------------------------------------------------------ LTX-2.5: Hugging Face token
// LTX-2.5 is gated: the owner accepts its terms with their own Hugging Face account and gives Neesmo a token.
// Closing is fine, but no new video starts until it works; the agent's dashboard keeps a red notice with Fix.
function hfSteps(el, close) {
  const a = (u, t) => `<a href="${u}" target="_blank" rel="noopener">${t}</a>`;
  el.innerHTML = `<h3>LTX-2.5: connect Hugging Face</h3>
    <small>LTX-2.5 is free, but its makers ask you to accept their terms first. Until then Neesmo can't start new videos.</small>
    <ol><li>Make a free account: ${a('https://huggingface.co/join', 'huggingface.co/join')}</li>
      <li>On both pages press <b>Agree and access repository</b>: ${a('https://huggingface.co/Lightricks/LTX-2.5', 'LTX-2.5')} and ${a('https://huggingface.co/Lightricks/LTX-2.5-22b-IC-LoRA-Layout-To-Render', 'Layout-To-Render')}.</li>
      <li>Make a token: ${a('https://huggingface.co/settings/tokens/new?tokenType=read', 'huggingface.co/settings/tokens')}. Type <b>Read</b>, name it Neesmo, Create, Copy.</li>
      <li>Paste it here.</li></ol>
    <div class="lform"><label>Hugging Face token<input type="password" id="hf-key" autocomplete="off" spellcheck="false" placeholder="hf_..."></label></div>
    <p class="err" hidden></p><div class="btns"><button type="button" id="hf-later">Later</button><button type="button" class="main" id="hf-save">Check</button></div>`;
  el.querySelector('#hf-later').onclick = close;
  el.querySelector('#hf-save').onclick = async () => {
    const e = el.querySelector('.err'), b = el.querySelector('#hf-save'), k = el.querySelector('#hf-key');
    e.hidden = true; b.disabled = true; b.textContent = 'Checking…';
    try { await J('/hf', { token: k.value }); k.value = ''; say('Hugging Face connected: LTX-2.5 is ready.', 'vega'); close(); }
    catch (x) { e.textContent = x.message; e.hidden = false; }
    finally { b.disabled = false; b.textContent = 'Check'; }
  };
}
window.studioHf = () => {
  let d = $('#hfdlg');
  if (!d) { document.body.insertAdjacentHTML('beforeend', '<dialog class="chd" id="hfdlg" aria-label="Connect Hugging Face"><div class="rp rpk" id="hfdlg-b"></div></dialog>'); d = $('#hfdlg'); }
  d.showModal(); hfSteps($('#hfdlg-b'), () => { d.close(); window.dashRefresh?.(); });
};

// ------------------------------------------------------------------ Pinterest login help
// A failed login opens a step-by-step guide. Closed, it stays one tap away (the red pin button) until a login works.
function pinHelp(msg) {
  localStorage.setItem('pinHelp', msg || 'Pinterest did not accept the login.');
  let d = $('#pinhelp');
  if (!d) {
    document.body.insertAdjacentHTML('beforeend', `<dialog class="chd" id="pinhelp" aria-labelledby="ph-t"><div class="rp" style="padding:18px 20px">
      <header style="display:flex;justify-content:space-between;align-items:center"><h2 id="ph-t">Fix the Pinterest login</h2><button type="button" id="ph-x" aria-label="Close">✕</button></header>
      <p class="err" id="ph-msg"></p>
      <ol style="line-height:1.55">
        <li><b>Check the email and password</b> by logging in at <a href="https://www.pinterest.com/login/" target="_blank" rel="noopener">pinterest.com</a> in your browser.</li>
        <li><b>Locked or "reset your password"?</b> Pinterest locks an account after a login from a new place. Open the email Pinterest sent you (check spam), or go to <a href="https://www.pinterest.com/password/reset/" target="_blank" rel="noopener">pinterest.com/password/reset</a>, and choose a new password.</li>
        <li><b>You log in with Google or Apple?</b> Neesmo needs a real Pinterest password: use the same reset link to make one.</li>
        <li><b>Security check?</b> Log in once on pinterest.com and approve the "was this you?" message.</li>
        <li>Come back and type the <b>new</b> password in Settings › System › Pinterest. Never paste it in a chat.</li></ol>
      <div class="btns"><button type="button" id="ph-later">Later</button><button type="button" class="main" id="ph-go">Open Pinterest settings</button></div></div></dialog>
      <button type="button" id="pin-warn" hidden title="Pinterest login needs fixing" aria-label="Pinterest login needs fixing" style="position:fixed;right:16px;bottom:84px;z-index:50;width:44px;height:44px;border-radius:50%;border:0;background:#e60023;color:#fff;font:800 20px/1 system-ui;box-shadow:0 6px 18px rgba(0,0,0,.4);cursor:pointer">P<sup style="font-size:12px">!</sup></button>`);
    d = $('#pinhelp');
    const close = () => { d.close(); pinWarn(); };
    $('#ph-x').onclick = close; $('#ph-later').onclick = close; d.addEventListener('cancel', () => setTimeout(pinWarn));
    $('#ph-go').onclick = () => { d.close(); pinWarn(); if ($('#pop-s').hidden) $('#gear').click(); if (typeof showTab === 'function') showTab('system'); };
    $('#pin-warn').onclick = () => pinHelp(localStorage.getItem('pinHelp'));
  }
  $('#ph-msg').textContent = 'Pinterest said: ' + (msg || localStorage.getItem('pinHelp'));
  $('#pin-warn').hidden = true;
  if (!d.open) d.showModal();
}
function pinWarn() { const b = $('#pin-warn'); if (b) b.hidden = !localStorage.getItem('pinHelp'); }
function pinHelpDone() { localStorage.removeItem('pinHelp'); pinWarn(); }
if (localStorage.getItem('pinHelp')) G('/pinterest').then(p => {
  if (p.connected) return pinHelpDone();
  pinHelp(localStorage.getItem('pinHelp')); $('#pinhelp').close(); pinWarn();   // build it closed, show only the button
}).catch(() => {});
})();
