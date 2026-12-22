// Shared by every page. Load with:
//   <script src="site.js" data-accent="#F99D1C" defer></script>
//
// 1. Feedback box: opens from any button with id="fbkBtn". Messages go to the
//    Feedback tab of the leaderboard sheet; the Apps Script also rate-limits.
// 2. tapTwice(button, message): in-page "are you sure?". The first tap shows the
//    message and returns false; a second tap within 3 seconds returns true.
// 4. Support button: a Ko-fi link next to Feedback on every page.
// 5. Analytics: Cloudflare Web Analytics, only on jackbuzzie.com and make10game.com.
// 6. GoatCounter (jackbuzzie.goatcounter.com): visits plus button presses and finishes.
//    Events are named 'page: thing', e.g. 'make10: Share'. Pages call gcEvent('Finished').
// 7. "Other games by jackbuzzie" link on each game's start and end cards (and below make10),
//    back to the hub. Not on the hub, leaderboard or 404.
// 8. Start screens lock the page behind them from scrolling.
// 9. Text boxes never get iOS's AutoFill Contact bar.
// 3. No-name check: on a start screen with a name box (#lbPlayer), the first press
//    of Start with no name warns that the score won't be saved.

// ── 5. Cloudflare Web Analytics (only on the real domains; tokens are public and domain-locked) ──
(function () {
  const T = {'jackbuzzie.com': 'ef9d529737da4d9faa484b1d43c34ac8', 'make10game.com': 'fdbf762fb2714b5da385473d944e6a6a'};
  const tok = T[location.hostname.replace(/^www\./, '')];
  if (!tok) return;
  const s = document.createElement('script');
  s.defer = true; s.src = 'https://static.cloudflareinsights.com/beacon.min.js';
  s.setAttribute('data-cf-beacon', JSON.stringify({token: tok}));
  document.head.appendChild(s);
})();

// ── 8. Start screens: the page behind doesn't scroll while one is showing (phones especially) ──
(function () {
  const open = ':is(#startOverlay,#start):not([style*="none"])';
  const st = document.createElement('style');
  st.textContent = 'html:has(' + open + '),body:has(' + open + '){overflow:hidden;overscroll-behavior:none;}' +
    '#startOverlay,#start{overflow-y:auto;overscroll-behavior:contain;}';
  document.head.appendChild(st);
})();

// ── 9. No "AutoFill Contact" bar on phones ──
// iOS offers contact autofill when a box's placeholder or label mentions a name, email, phone or address,
// and ignores autocomplete="off" for it. An invisible word joiner inside those words stops the match;
// boxes added later (end-of-game name box, feedback box) are caught too.
(function () {
  const WJ = '⁠', RX = /(na)(me)|(e)(mail)|(pho)(ne)|(addr)(ess)/gi;
  function fix(el) {
    if (el.dataset.noaf) return; el.dataset.noaf = 1;
    el.setAttribute('autocomplete', 'off'); el.setAttribute('data-lpignore', 'true'); el.setAttribute('data-1p-ignore', '');
    if (el.placeholder) el.placeholder = el.placeholder.replace(RX, (m, ...g) => g.slice(0, 8).filter(Boolean).join(WJ));
  }
  const all = root => root.querySelectorAll && root.querySelectorAll('input[type=text],input:not([type]),textarea').forEach(fix);
  function init() {
    all(document);
    new MutationObserver(ms => ms.forEach(m => m.addedNodes.forEach(n => { if (n.nodeType === 1) { if (n.matches('input[type=text],input:not([type]),textarea')) fix(n); all(n); } }))).observe(document.body, {childList: true, subtree: true});
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();

// ── 2. Tap twice to confirm ──
(function () {
window.tapTwice = function (btn, message) {
  if (matchMedia('(hover: hover) and (pointer: fine)').matches) message = message.replace(/^Tap\b/, 'Click');
  if (btn._armed) { disarm(btn); if (btn.id !== 'giveUpBtn' && window.gcEvent) gcEvent(btn.id === 'resetBtn' ? 'Reset' : btn.tagName === 'A' ? 'Leave' : btn.textContent.trim() || btn.id); return true; }
  btn._armed = true;
  const iconOnly = !!btn.querySelector('svg');
  if (iconOnly) toast(message); else { btn._label = btn.textContent; btn.textContent = message; }
  btn.classList.add('armed');
  btn._t = setTimeout(() => disarm(btn), 3000);
  return false;
  function disarm(b) {
    clearTimeout(b._t); b._armed = false; b.classList.remove('armed');
    if (b._label !== undefined) { b.textContent = b._label; b._label = undefined; }
  }
};
function toast(message) {
  let t = document.getElementById('siteToast');
  if (!t) { t = document.createElement('div'); t.id = 'siteToast'; t.className = 'site-toast'; document.body.appendChild(t); }
  t.textContent = message; t.classList.add('on');
  clearTimeout(t._t); t._t = setTimeout(() => t.classList.remove('on'), 3000);
}
})();

// ── 3. Starting without a name ──
(function () {
  function init() {
    const btn = document.getElementById('startBtn'), inp = document.getElementById('lbPlayer');
    if (!btn || !inp) return;
    const note = inp.parentElement.querySelector('.lb-note'), noteTxt = note ? note.textContent : '', btnTxt = btn.textContent;
    let ok = false;
    inp.addEventListener('input', () => { ok = false; btn.textContent = btnTxt; if (note) { note.textContent = noteTxt; note.classList.remove('warn'); } });
    document.addEventListener('click', e => {
      if (e.target !== btn || inp.value.trim() || ok || !inp.offsetParent) return; // no check when the name box is hidden
      e.stopImmediatePropagation(); e.preventDefault();
      ok = true; btn.textContent = 'Play without saving';
      if (note) { note.textContent = 'No name, so your score won\u2019t be saved.'; note.classList.add('warn'); }
      inp.focus();
    }, true);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();

// ── 4. Support (Ko-fi) button, placed just before the Feedback button ──
(function () {
  const KOFI = 'https://ko-fi.com/jackbuzzie';
  const CUP = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 9h13v5a5 5 0 0 1-5 5H9a5 5 0 0 1-5-5V9z"/><path d="M17 10.5h1.5a2.5 2.5 0 0 1 0 5H17"/><path d="M8 3.5c.6.7.6 1.6 0 2.3M12 3.5c.6.7.6 1.6 0 2.3"/></svg>';
  function init() {
    const fb = document.getElementById('fbkBtn'); if (!fb || document.getElementById('kofiBtn')) return;
    const a = document.createElement('a');
    a.id = 'kofiBtn'; a.className = fb.className; a.href = KOFI; a.target = '_blank'; a.rel = 'noopener';
    a.title = 'Support on Ko-fi'; a.setAttribute('aria-label', 'Support on Ko-fi');
    const label = fb.querySelector('span');
    a.innerHTML = CUP + (label ? '<span class="' + label.className + '">Support</span>' : (fb.textContent.trim() ? 'Support' : ''));
    fb.parentNode.insertBefore(a, fb);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();

// ── 1. Feedback box ──
(function () {
  const SUB = 'Questions, comments, concerns, ideas.';
  const URL = 'https://api.jackbuzzie.com/feedback';
  const GAP = 120000;
  const accent = (document.currentScript && document.currentScript.dataset.accent) || '#1a1a1a';
  const FILE = location.pathname.split('/').pop();
  const PAGE = location.hostname.includes('make10') ? 'make10game/' + (FILE || 'index.html')
    : FILE || {'/': 'home', '/books/': 'books'}[location.pathname] || 'index.html';

  const css = `
.fbk{position:fixed;inset:0;z-index:200;display:none;align-items:center;justify-content:center;padding:16px;background:rgba(248,249,250,.8);backdrop-filter:blur(6px);-webkit-backdrop-filter:blur(6px);overscroll-behavior:contain;}
.fbk.on{display:flex;}
html:has(.fbk.on),body:has(.fbk.on){overflow:hidden;}
.fbk-c{position:relative;overflow:hidden;width:min(440px,100%);max-height:calc(100dvh - 32px);overflow-y:auto;background:#fff;color:#1a1a1a;border-radius:20px;padding:26px 24px 22px;box-shadow:0 20px 60px rgba(0,0,0,.12);text-align:left;font-family:'Plus Jakarta Sans',sans-serif;}
.fbk-c::before{content:'';position:absolute;left:0;top:0;right:0;height:6px;background:${accent};}
.fbk-c h2{font-size:1.3rem;font-weight:800;letter-spacing:-.03em;margin:0 0 4px;}
.fbk-sub{font-size:.85rem;color:#6c757d;margin-bottom:14px;}
.fbk-c input,.fbk-c textarea{display:block;width:100%;box-sizing:border-box;font:inherit;font-size:.92rem;padding:10px 12px;margin:0 0 8px;border:1px solid rgba(0,0,0,.12);border-radius:12px;background:transparent;color:inherit;}
.fbk-c input:focus,.fbk-c textarea:focus{outline:none;border-color:rgba(0,0,0,.35);}
.fbk-c textarea{min-height:120px;resize:vertical;}
.fbk-meta{display:flex;justify-content:flex-end;font-size:.72rem;color:#6c757d;margin:-2px 0 10px;}
.fbk-msg{min-height:1.2em;font-size:.82rem;font-weight:600;text-align:center;margin-bottom:10px;}
.fbk-row{display:flex;gap:8px;}
.fbk-row button{flex:1;font:inherit;font-weight:700;font-size:.9rem;padding:12px;border-radius:12px;cursor:pointer;}
.fbk-close{background:transparent;color:#6c757d;border:1px solid rgba(0,0,0,.12);}
.fbk-send{background:#1a1a1a;color:#fff;border:none;}
.fbk-send:disabled{opacity:.5;}
.lb-note.warn{color:#d2544a;font-weight:600;}
.armed{border-color:#d2544a!important;color:#d2544a!important;}
.site-toast{position:fixed;left:50%;top:calc(var(--hdrH,60px) + 10px);transform:translate(-50%,-6px);z-index:300;max-width:calc(100vw - 32px);padding:9px 16px;border-radius:999px;
  background:#1a1a1a;color:#fff;font:600 .85rem 'Plus Jakarta Sans',sans-serif;box-shadow:0 6px 20px rgba(0,0,0,.18);opacity:0;pointer-events:none;transition:opacity .15s,transform .15s;}
.site-toast.on{opacity:1;transform:translate(-50%,0);}
@media (prefers-color-scheme:dark){
  .fbk{background:rgba(25,25,25,.8);}
  .fbk-c{background:#202020;color:#ebebeb;box-shadow:0 20px 60px rgba(0,0,0,.5);}
  .fbk-sub,.fbk-meta,.fbk-close{color:#9b9b9b;}
  .fbk-c input,.fbk-c textarea,.fbk-close{border-color:rgba(255,255,255,.12);}
  .fbk-c input:focus,.fbk-c textarea:focus{border-color:rgba(255,255,255,.35);}
  .fbk-send{background:#ebebeb;color:#191919;}
  .site-toast{background:#ebebeb;color:#191919;}
}`;

  function init() {
    const st = document.createElement('style'); st.textContent = css; document.head.appendChild(st);
    const box = document.createElement('div');
    box.className = 'fbk'; box.id = 'fbkBox';
    box.setAttribute('role', 'dialog'); box.setAttribute('aria-modal', 'true'); box.setAttribute('aria-labelledby', 'fbkTitle');
    box.innerHTML = `<div class="fbk-c">
  <h2 id="fbkTitle">Send feedback</h2><div class="fbk-sub">${SUB}</div>
  <input id="fbkWho" maxlength="20" placeholder="Your name (optional)" autocomplete="off">
  <textarea id="fbkText" maxlength="500" placeholder="What's on your mind?"></textarea>
  <div class="fbk-meta"><span id="fbkCount">0/500</span></div>
  <div class="fbk-msg" id="fbkMsg"></div>
  <div class="fbk-row"><button class="fbk-close" id="fbkClose" type="button">Close</button><button class="fbk-send" id="fbkSend" type="button">Send</button></div></div>`;
    document.body.appendChild(box);

    const $ = id => document.getElementById(id);
    const t = $('fbkText'), nm = $('fbkWho'), msg = $('fbkMsg'), btn = $('fbkSend'), count = $('fbkCount');
    const ls = (k, v) => { try { return v === undefined ? localStorage.getItem(k) : localStorage.setItem(k, v); } catch (e) { return null; } };
    function cid() {
      let c = ls('fbCid') || '';
      if (!/^[a-z0-9]{6,40}$/i.test(c)) { c = Math.random().toString(36).slice(2, 12) + Date.now().toString(36); ls('fbCid', c); }
      return c;
    }
    function open() { box.classList.add('on'); msg.textContent = ''; if (!nm.value) nm.value = ls('trainLbName') || ''; t.focus(); }
    function close() { box.classList.remove('on'); }

    document.querySelectorAll('#fbkBtn,[data-feedback]').forEach(b => b.addEventListener('click', e => { e.preventDefault(); open(); }));
    $('fbkClose').addEventListener('click', close);
    box.addEventListener('pointerdown', e => { if (e.target === box) close(); });
    document.addEventListener('keydown', e => { if (e.key === 'Escape' && box.classList.contains('on')) close(); });
    t.addEventListener('input', () => { count.textContent = t.value.length + '/500'; });
    btn.addEventListener('click', async () => {
      const text = t.value.trim();
      if (text.length < 3) { msg.textContent = 'Write a bit more first.'; return; }
      if (Date.now() - (+ls('fbLast') || 0) < GAP) { msg.textContent = 'Thanks! Please wait a couple of minutes before sending another.'; return; }
      btn.disabled = true; msg.textContent = 'Sending…';
      try {
        const r = await fetch(URL, { method: 'POST', headers: { 'Content-Type': 'text/plain;charset=utf-8' },
          body: JSON.stringify({ type: 'feedback', cid: cid(), page: PAGE, name: nm.value.trim().slice(0, 20), text: text.slice(0, 500) }) });
        const d = await r.json();
        if (d.ok || d.error === 'dup') { ls('fbLast', String(Date.now())); t.value = ''; count.textContent = '0/500'; msg.textContent = 'Sent, thank you!'; setTimeout(close, 1400); }
        else msg.textContent = { slow: 'Thanks! Please wait a couple of minutes before sending another.', busy: 'Lots of feedback right now. Please try again later.', empty: 'Write a bit more first.' }[d.error] || 'Couldn\'t send. Please try again.';
      } catch (e) { msg.textContent = 'Couldn\'t send. Please try again.'; }
      btn.disabled = false;
    });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();

// ── Computers with a mouse: say "Click" instead of "Tap" ──
if (matchMedia('(hover: hover) and (pointer: fine)').matches)
  document.querySelectorAll('.tap-word').forEach(el => { el.textContent = 'Click'; });

// ── 6. GoatCounter: visits and button presses (only on the real domains) ──
(function () {
  const host = location.hostname.replace(/^www\./, '');
  const live = host === 'jackbuzzie.com' || host === 'make10game.com';
  // which game this page is, for event names
  const page = host === 'make10game.com' ? 'make10'
    : (location.pathname.replace(/\/+$/, '').split('/').pop().replace(/\.html$/, '') || 'home').replace(/^quizzes$/, 'hub');
  window.gcEvent = function (name) {
    if (!live) return;
    const send = () => window.goatcounter.count({path: page + ': ' + name, title: page + ': ' + name, event: true});
    if (window.goatcounter && window.goatcounter.count) send(); else (window._gcQ = window._gcQ || []).push(send);
  };
  // errors players hit, logged as events ("Error: message @ file:line"); a few per visit at most
  let errs = 0; const seen = new Set();
  function logError(msg, src, line) {
    if (!msg || msg === 'Script error.' || errs >= 3 || /^(chrome|moz|safari)-extension:/.test(src || '')) return; // 'Script error.' is another site's script: no detail to log
    const file = (src || '').split('/').pop().split('?')[0] || 'page';
    const key = String(msg).slice(0, 90) + ' @ ' + file + (line ? ':' + line : '');
    if (seen.has(key)) return; seen.add(key); errs++;
    window.gcEvent('Error: ' + key);
  }
  addEventListener('error', e => logError(e.message, e.filename, e.lineno));
  addEventListener('unhandledrejection', e => { const r = e.reason; logError(r && r.message ? r.message : String(r), r && r.stack ? (r.stack.match(/(https?:[^\s)]+?):(\d+):\d+/) || [])[1] : '', r && r.stack ? (r.stack.match(/:(\d+):\d+/) || [])[1] : ''); });
  if (!live) return;
  // both sites share one dashboard, so prefix paths with the domain
  window.goatcounter = {path: p => host + p};
  const s = document.createElement('script');
  s.async = true; s.src = 'https://gc.zgo.at/count.js';
  s.setAttribute('data-goatcounter', 'https://jackbuzzie.goatcounter.com/count');
  s.onload = () => { (window._gcQ || []).forEach(f => f()); window._gcQ = []; };
  document.head.appendChild(s);

  // buttons worth counting (give up and reset are counted when confirmed)
  const NAMES = {fbkBtn: 'Feedback', kofiBtn: 'Support', howToBtn: 'How to play', hsHelpBtn: 'How to play', helpBtn: 'How to play',
    startBtn: 'Start', dailyStartBtn: 'Start', hintBtn: 'Hint', lbOpenBtn: 'Leaderboard', statsBtn: 'Stats',
    copyBtn: 'Copy result', shareBtn: 'Share', toUnlimitedBtn: 'Play unlimited', skipBtn: 'Skip', revealBtn: 'Reveal', play: 'Play'};
  document.addEventListener('click', e => {
    const el = e.target.closest('button, a'); if (!el) return;
    if (el.id === 'harderBtn') return gcEvent(el.textContent.trim()); // Go harder / Play anyway
    if (NAMES[el.id]) return gcEvent(NAMES[el.id]);
    if (el.dataset.tab) return gcEvent('Tab: ' + el.dataset.tab);
    if (el.matches('a.card')) return gcEvent('Open ' + (el.querySelector('h2') || el).textContent.trim());
    if (el.closest('.site-foot')) return gcEvent(el.textContent.trim());
  });
})();

// ── 7. "Other games by jackbuzzie" ──
(function () {
  const HUB = 'https://jackbuzzie.com/quizzes/';
  const page = location.pathname.split('/').pop().replace(/\.html$/, '');
  if (!location.hostname.includes('make10') && ['', 'index', 'leaderboard', '404'].includes(page)) return;
  const css = '.more-games{display:block;margin-top:16px;text-align:center;font-size:.85rem;font-weight:600;color:#6c757d;text-decoration:none;font-family:inherit;}' +
    '.more-games:hover{color:inherit;}div.more-games a{color:inherit;text-decoration:none;}div.more-games a:hover{color:var(--text,#1a1a1a);}div.more-games:hover{color:#6c757d;}';
  function link() {
    const a = document.createElement('a');
    a.className = 'more-games'; a.href = HUB; a.textContent = 'Other games by jackbuzzie';
    a.addEventListener('click', () => { if (window.gcEvent) gcEvent('Other games'); });
    return a;
  }
  // make10: Feedback and Support sit in the footer too, after "Other games" (pipes between)
  function footer() {
    const row = document.createElement('div'); row.className = 'more-games';
    const fb = document.createElement('a'); fb.href = '#'; fb.textContent = 'Feedback';
    fb.addEventListener('click', e => { e.preventDefault(); const b = document.getElementById('fbkBtn'); if (b) b.click(); });
    const sp = document.createElement('a'); sp.href = 'https://ko-fi.com/jackbuzzie'; sp.target = '_blank'; sp.rel = 'noopener'; sp.textContent = 'Support';
    sp.addEventListener('click', () => { if (window.gcEvent) gcEvent('Support (footer)'); });
    const og = link(); og.className = '';
    [og, sp, fb].forEach((x, i) => { if (i) row.appendChild(document.createTextNode(' | ')); row.appendChild(x); });
    return row;
  }
  function init() {
    const st = document.createElement('style'); st.textContent = css; document.head.appendChild(st);
    const spots = [
      document.querySelector('#startBtn') && document.querySelector('#startBtn').closest('.start-card'),
      document.querySelector('#endModal .modal-content'),
      document.querySelector('#modal .modal-c'),
      location.hostname.includes('make10') ? document.querySelector('main') : null,
    ];
    spots.forEach(el => { if (el) el.appendChild(el.tagName === 'MAIN' ? footer() : link()); });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
