// Shared by the Blue Mountains, Northern Beaches and Taylor Swift quizzes:
// leaderboard, phone layout, header height, Enter button and How to play.
// Each page defines LB_GAME, LB_BOARDS, LB_UNIT, lbCounts() and lbHints() first.
// ── Shared leaderboard (Cloudflare: api.jackbuzzie.com, see api/) ───────────────
// Ranks by how many you named, then time. Your progress saves as you play.
const LB_URL = 'https://api.jackbuzzie.com/lb';
const lbOn = () => !!LB_URL;
const lbEsc = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const lbFmt = s => Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0');
const lbB = k => LB_BOARDS.find(b => b.key === k);
const lbId = k => LB_GAME + '/' + k;          // board name in the sheet
const lbRun = Date.now().toString(36) + Math.random().toString(36).slice(2, 8);
let lbName = ''; try { lbName = localStorage.getItem('trainLbName') || ''; } catch (e) {}
let lbClock = 0, lbLast = 0, lbMine = {}, lbTimer = null, lbChain = Promise.resolve(), lbWaiting = null;
const lbStart = {}, lbLastG = {};
// Clock starts on the first guess; each section's clock starts when its first item is found.
function lbOnGuess(){ if (!lbClock) lbClock = Date.now(); }
function lbOnFound(keys){
  const now = Date.now(); lbLast = now;
  (keys || []).forEach(k => { if (!lbStart[k]) lbStart[k] = now; lbLastG[k] = now; });
  lbQueueSave();
}
function lbEntries(){
  const secs = (a, b) => Math.max(1, Math.floor((b - a) / 1000));
  const c = lbCounts(), e = [];
  if (c.overall) e.push({board: lbId('overall'), found: c.overall, seconds: secs(lbClock, lbLast), hints: lbHints()});
  LB_BOARDS.slice(1).forEach(b => { if (c[b.key]) e.push({board: lbId(b.key), found: c[b.key], seconds: secs(lbStart[b.key], lbLastG[b.key]), hints: 0}); });
  return e;
}
const lbPayload = () => JSON.stringify({name: lbName, run: lbRun, entries: lbEntries()});
// During play, save at most every 20 seconds; ending the game and leaving the page save straight away.
const LB_EVERY = 20000;
function lbQueueSave(){ if (!lbOn() || !lbName || lbTimer) return; lbTimer = setTimeout(() => { lbTimer = null; lbFlush().catch(() => {}); }, LB_EVERY); }
function lbFlush(){
  clearTimeout(lbTimer); lbTimer = null;
  if (!lbOn() || !lbName || !lbEntries().length) return Promise.resolve(null);
  if (lbWaiting) return lbWaiting;
  const p = lbChain.then(() => {
    lbWaiting = null;
    // text/plain keeps this a simple request (no CORS preflight)
    return fetch(LB_URL, {method: 'POST', headers: {'Content-Type': 'text/plain;charset=utf-8'}, body: lbPayload()})
      .then(r => r.json()).then(d => { if (d.error) throw new Error(d.error); lbMine = d.ids || {}; return d; });
  });
  lbWaiting = p; lbChain = p.catch(() => {});
  return p;
}
window.addEventListener('pagehide', () => {
  if (!(gameActive) || !lbOn() || !lbName || !lbEntries().length) return;
  try { navigator.sendBeacon(LB_URL, new Blob([lbPayload()], {type: 'text/plain;charset=utf-8'})); } catch (e) {}
});
document.addEventListener('visibilitychange', () => {
  if (document.visibilityState !== 'hidden' || !(gameActive) || !lbOn() || !lbName || !lbEntries().length) return;
  clearTimeout(lbTimer); lbTimer = null;
  try { navigator.sendBeacon(LB_URL, new Blob([lbPayload()], {type: 'text/plain;charset=utf-8'})); } catch (e) {}
});
let lbBadName = false;   // set when the leaderboard refuses a name
const lbRank = (d, b) => d.ranks && d.ranks[b] ? `<b>#${d.ranks[b]}</b>` : '<span style="opacity:.6">not saved</span>';
async function lbFetch(k, limit){
  const r = await fetch(`${LB_URL}?board=${encodeURIComponent(lbId(k))}&limit=${limit}`);
  const d = await r.json(); if (d.error) throw new Error(d.error); return d.rows;
}
const lbIsMe = n => !!lbName && String(n).trim().toLowerCase() === lbName.trim().toLowerCase();   // all your scores, not just this run
function lbRows(rows, k){
  if (!rows.length) return '<div class="lb-empty">No scores yet. Be the first!</div>';
  const t = lbB(k).total;
  return '<div class="lb-list">' + rows.map((r, i) =>
    `<div class="lb-row${(r.id && r.id === lbMine[lbId(k)]) || lbIsMe(r.name) ? ' me' : ''}"><span class="lb-rank">${i + 1}</span><span class="lb-name">${lbEsc(r.name)}</span>` +
    `<span class="lb-found">${(r.found || 0) >= t ? '<b>ALL</b>' : (r.found || 0) + '/' + t}</span><span class="lb-time">${lbFmt(r.seconds)}</span></div>`).join('') + '</div>';
}
const lbSel = {};
function lbView(elId, limit, k){
  const box = document.getElementById(elId);
  if (!lbOn() || !box) return;
  k = k || lbSel[elId] || 'overall'; lbSel[elId] = k;
  const tabs = LB_BOARDS.length > 1 ? '<div class="lb-tabs">' + LB_BOARDS.map(b =>
    (window.LB_ICONS && LB_ICONS[b.key]
      ? `<button class="lb-tab lb-ic${b.key === k ? ' on' : ''}" data-b="${b.key}" title="${lbEsc(b.name)}" style="--c:${b.color}">${LB_ICONS[b.key]}<span>${lbEsc(b.label)}</span></button>`
      : `<button class="lb-tab${b.key === k ? ' on' : ''}" data-b="${b.key}" title="${lbEsc(b.name)}" style="${b.key === k ? 'background:' + b.color : ''}">${lbEsc(b.label)}</button>`)).join('') + '</div>' : '';
  box.innerHTML = `<div class="lb-title">Leaderboard</div>${tabs}<div class="lb-body"><div class="lb-empty">Loading…</div></div>` +
    `<a class="lb-all" href="leaderboard?game=${LB_GAME}${k === 'overall' ? '' : '&board=' + k}">See the full leaderboard</a>`;
  box.querySelectorAll('.lb-tab').forEach(t => t.onclick = () => lbView(elId, limit, t.dataset.b));
  lbFetch(k, limit).then(rows => { if (lbSel[elId] === k) box.querySelector('.lb-body').innerHTML = lbRows(rows, k); })
    .catch(() => { if (lbSel[elId] === k) box.querySelector('.lb-body').innerHTML = '<div class="lb-empty">Couldn\'t load the leaderboard.</div>'; });
}
async function lbAfterGame(){
  const box = document.getElementById('lbModal');
  if (!lbOn() || !box) return;
  const entries = lbEntries();
  box.innerHTML = '<div class="lb-msg" id="lbMsg"></div><div id="lbBoard"></div>';
  const msg = document.getElementById('lbMsg');
  if (!entries.length) { msg.textContent = `Name some ${LB_UNIT} to get on the leaderboard.`; lbView('lbBoard', 10, 'overall'); return; }
  if (!lbName) {
    // Played without a name? Let them save the run now.
    msg.textContent = lbBadName ? 'That name isn\'t allowed on the leaderboard. Try another:' : 'Want this run on the leaderboard? Add your name:';
    msg.insertAdjacentHTML('afterend', `<div class="lb-form" id="lbForm"><input type="text" id="lbLateWho" maxlength="20" placeholder="Your name" autocomplete="off"><button class="btn btn-primary" id="lbLateSave">Save</button></div>`);
    const late = document.getElementById('lbLateWho');
    const go = () => {
      const n = late.value.trim().slice(0, 20);
      if (!n) { late.focus(); return; }
      lbName = n;
      try { localStorage.setItem('trainLbName', n); } catch (e) {}
      lbAfterGame();
    };
    document.getElementById('lbLateSave').onclick = go;
    late.addEventListener('keydown', e => { if (e.key === 'Enter') go(); });
    late.focus();
    lbView('lbBoard', 10, 'overall');
    return;
  }
  msg.textContent = `Saving your score as ${lbName}…`;
  try {
    const d = await lbFlush();
    msg.innerHTML = `Saved for ${lbEsc(lbName)}! ` + entries.map(x => { const k = x.board.split('/')[1]; return `${lbEsc(lbB(k).label)} ${lbRank(d, x.board)}`; }).join(' | ');
    lbView('lbBoard', 10, 'overall');
  } catch (e) {
    if (e.message === 'name') {
      lbBadName = true; lbName = '';
      try { localStorage.removeItem('trainLbName'); } catch (err) {}
      lbAfterGame(); return;
    }
    msg.innerHTML = 'Couldn\'t save your score. <button class="btn btn-secondary" id="lbRetry" style="width:auto;padding:5px 10px;margin-left:4px">Retry</button>';
    document.getElementById('lbRetry').onclick = lbAfterGame;
  }
}
// Start screen: name box + top 5
(function lbInit(){
  const inp = document.getElementById('lbPlayer');
  if (!lbOn()) { document.getElementById('lbOpenBtn').style.display = 'none'; if (inp) inp.parentElement.style.display = 'none'; return; }
  inp.value = lbName;
  inp.addEventListener('keydown', e => { if (e.key === 'Enter') document.getElementById('startBtn').click(); });
  document.getElementById('startBtn').addEventListener('click', () => {
    lbName = inp.value.trim().slice(0, 20);
    try { localStorage.setItem('trainLbName', lbName); } catch (e) {}
  });
  document.getElementById('lbOpenBtn').addEventListener('click', e => {
    if (gameActive && guessed.size && !tapTwice(e.currentTarget, 'Tap again to leave. Your progress is saved.')) e.preventDefault();
  });
  lbView('lbStart', 3, 'overall');
})();

// ── Phone layout helpers ──
(function(){
  const panel = document.querySelector('.left-panel');
  const row = panel.firstElementChild;
  const input = row.querySelector('input');
  const mini = document.createElement('span'); mini.className = 'mini-prog';
  const btn = document.createElement('button'); btn.type = 'button'; btn.className = 'sheet-toggle';
  btn.setAttribute('aria-expanded', 'false'); btn.innerHTML = 'Menu <span class="car">▴</span>';
  input.after(mini, btn);
  btn.addEventListener('click', () => btn.setAttribute('aria-expanded', panel.classList.toggle('open')));
  const found = document.getElementById('totalScore'), left = document.getElementById('remaining');
  const upd = () => { const f = +found.textContent || 0, l = +left.textContent || 0; mini.textContent = f + ' / ' + (f + l); };
  new MutationObserver(upd).observe(found, {childList: true, characterData: true, subtree: true});
  new MutationObserver(upd).observe(left, {childList: true, characterData: true, subtree: true});
  upd();
  const phone = () => window.innerWidth <= 880, root = document.documentElement;
  function sync(){
    const vv = window.visualViewport;
    const kb = (phone() && vv) ? Math.max(0, Math.round(window.innerHeight - vv.height - vv.offsetTop)) : 0;
    root.style.setProperty('--kb', kb + 'px');
    root.style.setProperty('--panelH', (phone() ? panel.offsetHeight : 0) + 'px');
  }
  if (window.ResizeObserver) new ResizeObserver(sync).observe(panel);
  if (window.visualViewport) { visualViewport.addEventListener('resize', sync); visualViewport.addEventListener('scroll', sync); }
  window.addEventListener('resize', sync); sync();
})();

// Header height, for the phone layout
(function(){const h=document.querySelector('header');if(!h)return;const set=()=>document.documentElement.style.setProperty('--hdrH',h.offsetHeight+'px');set();addEventListener('resize',set);if(window.ResizeObserver)new ResizeObserver(set).observe(h);})();
// Enter button: moves Submit next to the guess box; keeps the phone keyboard open when tapped.
(function(){const b=document.getElementById('submitBtn'),i=document.querySelector('.left-panel input[type=text]');if(!b||!i)return;
const w=document.createElement('div');w.className='guess-wrap';i.before(w);w.append(i,b);b.textContent='Enter';b.classList.add('go-btn');
b.addEventListener('pointerdown',e=>e.preventDefault());b.addEventListener('click',()=>{if(!i.disabled)i.focus();});})();
(function(){const m=document.getElementById('hsHelp');document.getElementById('hsHelpBtn').addEventListener('click',()=>m.classList.add('active'));document.getElementById('hsHelpOk').addEventListener('click',()=>m.classList.remove('active'));m.addEventListener('pointerdown',e=>{if(e.target===m)m.classList.remove('active');});})();
