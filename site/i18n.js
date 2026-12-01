/* Neesmo site language switcher — mirrors the app: globe button + per-language
   JSON dictionaries keyed by the English text, applied by walking text nodes. */
(function () {
  var LANGS = {
    en: { n: 'English',    f: '🇬🇧' },
    it: { n: 'Italiano',   f: '🇮🇹' },
    fr: { n: 'Français',   f: '🇫🇷' },
    de: { n: 'Deutsch',    f: '🇩🇪' },
    es: { n: 'Español',    f: '🇪🇸' },
    pt: { n: 'Português',  f: '🇵🇹' },
    nl: { n: 'Nederlands', f: '🇳🇱' },
    pl: { n: 'Polski',     f: '🇵🇱' },
    sv: { n: 'Svenska',    f: '🇸🇪' }
  };
  var HERO_EN = 'A film crew for your channel.';
  var KEY = 'neesmo-site-lang';
  var LS = null; try { LS = window.localStorage; } catch (e) {}
  var ATTRS = ['title', 'aria-label', 'placeholder', 'alt'];
  var origText = [], origAttr = [], origHeroHTML = null;

  function skipNode(n) {
    for (var el = n.parentNode; el && el !== document.body; el = el.parentNode) {
      if (el.nodeType !== 1) continue;
      var t = el.tagName;
      if (t === 'SCRIPT' || t === 'STYLE' || t === 'NOSCRIPT' || t === 'SVG' || t === 'svg') return true;
      if (el.classList && (el.classList.contains('bw') || el.classList.contains('w') || el.classList.contains('marq__t'))) return true;
      if (el.hasAttribute && el.hasAttribute('data-noi18n')) return true;
    }
    return false;
  }

  function collect() {
    var w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, null, false);
    var n;
    while ((n = w.nextNode())) {
      if (!n.nodeValue || !n.nodeValue.trim()) continue;
      if (skipNode(n)) continue;
      origText.push({ node: n, val: n.nodeValue });
    }
    var sel = document.querySelectorAll('[title],[aria-label],[placeholder],[alt]');
    for (var i = 0; i < sel.length; i++) {
      var el = sel[i];
      for (var a = 0; a < ATTRS.length; a++) {
        if (el.hasAttribute(ATTRS[a])) origAttr.push({ el: el, attr: ATTRS[a], val: el.getAttribute(ATTRS[a]) });
      }
    }
    var h = document.getElementById('hero-h');
    if (h) origHeroHTML = h.innerHTML;
  }

  function esc(s) { return s.replace(/[&<>]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c]; }); }

  function heroApply(tr) {
    var h = document.getElementById('hero-h');
    if (!h) return;
    if (tr == null) { if (origHeroHTML != null) h.innerHTML = origHeroHTML; h.setAttribute('aria-label', HERO_EN); return; }
    h.setAttribute('aria-label', tr);
    h.innerHTML = '<span class="w" style="--i:0" aria-hidden="true">' + esc(tr) + '</span>';
  }

  function apply(dict) {
    for (var i = 0; i < origText.length; i++) {
      var o = origText[i], key = o.val.trim(), tr = dict[key];
      o.node.nodeValue = (tr != null) ? o.val.replace(key, tr) : o.val;
    }
    for (var j = 0; j < origAttr.length; j++) {
      var a = origAttr[j], k2 = (a.val || '').trim(), t2 = dict[k2];
      a.el.setAttribute(a.attr, (t2 != null) ? t2 : a.val);
    }
    heroApply(dict[HERO_EN] != null ? dict[HERO_EN] : null);
  }

  function applyEnglish() {
    for (var i = 0; i < origText.length; i++) origText[i].node.nodeValue = origText[i].val;
    for (var j = 0; j < origAttr.length; j++) origAttr[j].el.setAttribute(origAttr[j].attr, origAttr[j].val);
    heroApply(null);
  }

  function detect() {
    var s = null; if (LS) try { s = LS.getItem(KEY); } catch (e) {}
    if (s && LANGS[s]) return s;
    var navs = navigator.languages || [navigator.language || 'en'];
    for (var i = 0; i < navs.length; i++) { var p = (navs[i] || '').slice(0, 2).toLowerCase(); if (LANGS[p]) return p; }
    return 'en';
  }

  function setLang(lang, persist) {
    if (!LANGS[lang]) lang = 'en';
    if (persist && LS) try { LS.setItem(KEY, lang); } catch (e) {}
    document.documentElement.setAttribute('lang', lang);
    markCurrent(lang);
    var btn = document.getElementById('langbtn');
    if (btn) { btn.querySelector('.langbtn__f').textContent = LANGS[lang].f; btn.setAttribute('aria-label', 'Language: ' + LANGS[lang].n); }
    if (lang === 'en') { applyEnglish(); return; }
    fetch('i18n/' + lang + '.json', { cache: 'force-cache' })
      .then(function (r) { return r.ok ? r.json() : {}; })
      .then(function (d) { apply(d); })
      .catch(function () {});
  }

  var menuEl = null, btnEl = null;
  function markCurrent(cur) {
    if (!menuEl) return;
    for (var i = 0; i < menuEl.children.length; i++) {
      menuEl.children[i].setAttribute('aria-current', menuEl.children[i].dataset.k === cur ? 'true' : 'false');
    }
  }
  function position() {
    var r = btnEl.getBoundingClientRect();
    menuEl.style.top = (r.bottom + 8) + 'px';
    menuEl.style.right = Math.max(8, window.innerWidth - r.right) + 'px';
  }
  function openMenu() { position(); menuEl.hidden = false; document.addEventListener('click', onDoc, true); }
  function closeMenu() { menuEl.hidden = true; document.removeEventListener('click', onDoc, true); }
  function onDoc(e) { if (e.target !== btnEl && !btnEl.contains(e.target) && !menuEl.contains(e.target)) closeMenu(); }

  function buildUI(cur) {
    btnEl = document.getElementById('langbtn');
    if (!btnEl) return;
    btnEl.innerHTML = '<span class="langbtn__f" aria-hidden="true">' + LANGS[cur].f + '</span>';
    btnEl.setAttribute('aria-haspopup', 'true');
    menuEl = document.createElement('div');
    menuEl.id = 'langmenu'; menuEl.className = 'langmenu'; menuEl.setAttribute('role', 'menu'); menuEl.hidden = true;
    Object.keys(LANGS).forEach(function (k) {
      var b = document.createElement('button');
      b.type = 'button'; b.className = 'langmenu__i'; b.setAttribute('role', 'menuitem'); b.dataset.k = k;
      b.innerHTML = '<span aria-hidden="true">' + LANGS[k].f + '</span><span>' + LANGS[k].n + '</span>';
      b.onclick = function () { setLang(k, true); closeMenu(); };
      menuEl.appendChild(b);
    });
    document.body.appendChild(menuEl);
    btnEl.onclick = function (e) { e.stopPropagation(); menuEl.hidden ? openMenu() : closeMenu(); };
    window.addEventListener('resize', function () { if (!menuEl.hidden) position(); });
  }

  function injectCSS() {
    var css = '.langbtn{display:inline-flex;align-items:center;justify-content:center;width:40px;height:40px;padding:0;border:1px solid rgba(243,233,223,.14);border-radius:50%;background:rgba(243,233,223,.05);color:var(--ink);cursor:pointer;font-size:17px;line-height:1;margin-left:6px;vertical-align:middle}'
      + '.langbtn:hover{background:rgba(243,233,223,.12);border-color:rgba(243,233,223,.28)}'
      + '.langbtn__f{display:block}'
      + '.langmenu{position:fixed;z-index:9999;min-width:180px;padding:7px;border-radius:16px;background:rgba(23,17,14,.94);-webkit-backdrop-filter:blur(14px);backdrop-filter:blur(14px);border:1px solid rgba(243,233,223,.12);box-shadow:0 16px 50px rgba(0,0,0,.5)}'
      + '.langmenu__i{display:flex;align-items:center;gap:10px;width:100%;padding:9px 11px;border:0;border-radius:10px;background:transparent;color:var(--ink);font:500 14px/1.2 "Geist",system-ui,sans-serif;text-align:left;cursor:pointer}'
      + '.langmenu__i:hover{background:rgba(243,233,223,.08)}'
      + '.langmenu__i[aria-current="true"]{background:rgba(239,135,70,.20);font-weight:700}'
      + '.langmenu__i span:first-child{font-size:16px}';
    var s = document.createElement('style'); s.textContent = css; document.head.appendChild(s);
  }

  function init() {
    injectCSS();
    collect();
    var cur = detect();
    buildUI(cur);
    setLang(cur, false);
  }
  if (document.readyState !== 'loading') init();
  else document.addEventListener('DOMContentLoaded', init);
})();
