// Game and map for the "along a route" quizzes (Blue Mountains, Northern Beaches).
// Each page defines CONFIG (the places, in order) and MAPV (the map drawing) first.
const groups = CONFIG.groups;

// ── Forgiving matcher ──
const normalize = s => {
  let n = s.toLowerCase().replace(/&/g,' and ').replace(/[^a-z0-9\s]/g,' ').replace(/\s+/g,' ').trim();
  n = n.replace(/^mt /,'mount ').replace(/ mt /g,' mount ');
  (CONFIG.dropWords||[]).forEach(w => { n = n.replace(new RegExp('(^| )'+w+'( |$)','g'),' ').trim(); });
  return n.replace(/\s+/g,' ').trim();
};
const squash = s => s.replace(/ /g,'');

const items = [];
let seq = 0;
groups.forEach(g => g.items.forEach(it => {
  const obj = typeof it === 'string' ? {name: it} : it;
  const keys = [obj.name, ...(obj.aliases||[])].map(normalize).map(squash);
  items.push({ id: ++seq, group: g.key, name: obj.name, off: !!obj.off, keys });
}));
const TOTAL = items.length;
const byId = Object.fromEntries(items.map(i => [i.id, i]));

let guessed = new Set(), gameActive = false, gameStarted = false, globalSeconds = 0, totalHints = 0;
const groupSeconds = {}, groupDone = {}, hintState = {};
groups.forEach(g => { groupSeconds[g.key] = 0; groupDone[g.key] = false; });
const fmt = s => `${Math.floor(s/60)}:${(s%60).toString().padStart(2,'0')}`;

function hintText(name, level){
  const reveal = Math.max(0, level-1); let i = 0;
  return Array.from(name).map(c => /[a-z0-9]/i.test(c) ? (i++ < reveal ? c : '_') : c).join('');
}
function useHint(id, tag){
  if (!gameActive || guessed.has(id)) return;
  const it = byId[id];
  const max = 1 + Array.from(it.name).filter(c => /[a-z0-9]/i.test(c)).length;
  if ((hintState[id]||0) >= max) return;
  hintState[id] = (hintState[id]||0) + 1;
  totalHints++;
  document.getElementById('hintCount').textContent = totalHints;
  tag.querySelector('.txt').textContent = hintText(it.name, hintState[id]);
  tag.classList.add('hinted');
}

function buildBoard(){
  const wrap = document.getElementById('groups');
  groups.forEach(g => {
    const card = document.createElement('div');
    card.className = 'group-card';
    card.style.setProperty('--accent', g.accent); card.style.setProperty('--accent-soft', g.accentSoft);
    card.innerHTML = `<div class="group-header"><div class="group-info"><div class="group-title">${g.name}</div><div class="group-meta"><span id="hc-${g.key}">0</span>/${g.items.length} | ${g.meta}</div></div><div class="group-timer" id="gt-${g.key}">0:00</div></div><div class="progress-bar"><div class="progress-fill" id="bar-${g.key}"></div></div><div class="tags" id="tags-${g.key}"></div>`;
    wrap.appendChild(card);
    const tags = card.querySelector('.tags');
    items.filter(i => i.group === g.key).forEach((it, idx) => {
      if (idx > 0) { const sep = document.createElement('span'); sep.className = 'tag-sep'; sep.textContent = '›'; tags.appendChild(sep); }
      const tag = document.createElement('div');
      tag.className = 'tag' + (it.off ? ' off' : '');
      tag.dataset.id = it.id;
      tag.innerHTML = `<span class="num">${it.id}</span><span class="txt">${it.name}</span>`;
      const hb = document.createElement('button');
      hb.className = 'hint-btn'; hb.type = 'button'; hb.title = 'Reveal a letter'; hb.textContent = '?';
      hb.addEventListener('click', e => { e.stopPropagation(); useHint(it.id, tag); });
      tag.appendChild(hb);
      tag.addEventListener('click', () => useHint(it.id, tag));
      tags.appendChild(tag);
    });
  });
}

function updateProgress(){
  groups.forEach(g => {
    const list = items.filter(i => i.group === g.key);
    const c = list.filter(i => guessed.has(i.id)).length;
    document.getElementById(`hc-${g.key}`).textContent = c;
    document.getElementById(`bar-${g.key}`).style.width = (c/list.length*100) + '%';
    if (!groupDone[g.key] && c === list.length) {
      groupDone[g.key] = true;
      document.getElementById(`gt-${g.key}`).classList.add('done');
    }
  });
  document.getElementById('totalScore').textContent = guessed.size;
  document.getElementById('remaining').textContent = TOTAL - guessed.size;
}

function submitGuess(){
  if (!gameActive) return;
  const input = document.getElementById('guessInput'), fb = document.getElementById('feedback');
  const raw = input.value.trim(); if (!raw) return;
  lbOnGuess();
  const g = squash(normalize(raw));
  const match = items.find(i => i.keys.includes(g));
  if (match && guessed.has(match.id)) {
    fb.className = 'feedback show incorrect'; fb.textContent = `Already found ${match.name}`;
  } else if (match) {
    guessed.add(match.id);
    lbOnFound([]);
    const tag = document.querySelector(`.tag[data-id="${match.id}"]`);
    tag.querySelector('.txt').textContent = match.name;
    tag.classList.remove('hinted'); tag.classList.add('guessed','new');
    setTimeout(() => tag.classList.remove('new'), 400);
    fb.className = 'feedback show correct';
    fb.textContent = `#${match.id} ${match.name}`;
    updateProgress();
    if (guessed.size === TOTAL) endGame(true);
  } else {
    fb.className = 'feedback show incorrect'; fb.textContent = CONFIG.wrongMsg;
  }
  input.value = ''; input.focus();
}

setInterval(() => {
  if (!gameStarted || !gameActive || !lbClock) return;
  globalSeconds++;
  document.getElementById('globalTimer').textContent = fmt(globalSeconds);
  groups.forEach(g => {
    if (groupDone[g.key]) return;
    groupSeconds[g.key]++;
    document.getElementById(`gt-${g.key}`).textContent = fmt(groupSeconds[g.key]);
  });
}, 1000);

function startGame(){
  gameStarted = gameActive = true;
  document.getElementById('startOverlay').style.display = 'none';
  const input = document.getElementById('guessInput');
  input.disabled = false; document.getElementById('submitBtn').disabled = false; input.focus();
}
function giveUp(){ if (gameActive && tapTwice(document.getElementById('giveUpBtn'), 'Tap again to give up')) endGame(false); }
function endGame(completed){
  if (window.gcEvent) gcEvent(completed ? 'Finished' : 'Gave up');
  gameActive = false;
  document.getElementById('guessInput').disabled = true;
  document.getElementById('submitBtn').disabled = true;
  document.querySelectorAll('.tag').forEach(tag => {
    if (tag.classList.contains('guessed')) return;
    tag.querySelector('.txt').textContent = byId[tag.dataset.id].name;
    tag.classList.remove('hinted'); tag.classList.add('missed');
  });
  const pct = Math.round(guessed.size/TOTAL*100);
  document.getElementById('modalTitle').textContent = completed ? CONFIG.winTitle : 'Revealed';
  document.getElementById('modalSub').textContent = `${fmt(globalSeconds)} | ${totalHints} hint${totalHints !== 1 ? 's' : ''} used`;
  document.getElementById('finalScore').textContent = `${guessed.size} / ${TOTAL}`;
  document.getElementById('finalMessage').textContent = CONFIG.messages.find(m => pct >= m[0])[1];
  const bd = document.getElementById('finalBreakdown'); bd.innerHTML = '';
  if (groups.length > 1) groups.forEach(g => {
    const list = items.filter(i => i.group === g.key), c = list.filter(i => guessed.has(i.id)).length;
    const row = document.createElement('div'); row.className = 'final-row';
    row.innerHTML = `<div class="final-dot" style="background:${g.accent}"></div><div class="final-name">${g.name}</div><div class="final-stat ${groupDone[g.key] ? 'complete' : ''}">${groupDone[g.key] ? '✓ ' + fmt(groupSeconds[g.key]) : c + '/' + list.length}</div>`;
    bd.appendChild(row);
  });
  document.getElementById('endModal').classList.add('active');
  lbAfterGame();
}

buildBoard(); updateProgress();
document.getElementById('guessInput').disabled = true;
document.getElementById('submitBtn').disabled = true;
document.getElementById('startBtn').addEventListener('click', startGame);
document.getElementById('submitBtn').addEventListener('click', submitGuess);
document.getElementById('guessInput').addEventListener('keypress', e => { if (e.key === 'Enter') submitGuess(); });
document.getElementById('giveUpBtn').addEventListener('click', giveUp);
document.getElementById('viewBoardBtn').addEventListener('click', () => { document.getElementById('endModal').classList.remove('active'); document.getElementById('reopenResults').classList.add('show'); });
document.getElementById('reopenResults').addEventListener('click', () => { document.getElementById('reopenResults').classList.remove('show'); document.getElementById('endModal').classList.add('active'); });
document.getElementById('resetBtn').addEventListener('click', e => { if (tapTwice(e.currentTarget, 'Tap again to reset')) location.reload(); });


// ── Map view (line diagram) ──
// Labels mirror the board's tiles, so the game logic is untouched: when a tile is
// guessed, hinted or revealed, its label on the map updates to match.
(function(){
  const C = MAPV;
  const stage = document.getElementById('mvStage'), panel = document.querySelector('.right-panel');
  const FONT = '600 13px "Public Sans", sans-serif', LH = 24, PAD = 9;
  const meas = document.createElement('canvas').getContext('2d');
  const textW = t => { meas.font = FONT; return Math.ceil(meas.measureText(t).width); };
  // Wide enough for the full name and for the hint version (underscores, spaced .06em apart).
  const boxW = it => { const h = it.name.replace(/[a-z0-9]/gi, '_');
    return Math.max(30, textW(it.name), textW(h) + Math.ceil(h.length * 13 * .06)) + PAD * 2; };
  let view = 'map', lineState = null, lastFound = new Set();
  // Phones get the narrower, vertical diagram when the map has one.
  const narrowQ = matchMedia('(max-width:880px)'), isNarrow = () => !!C.lineNarrow && narrowQ.matches;
  const LC = () => isNarrow() ? C.lineNarrow : C.line, PREF = () => isNarrow() ? (C.preferNarrow || C.prefer) : C.prefer;

  // Tile state, read from the board
  function state(it){
    const tag = document.querySelector(`.tag[data-id="${it.id}"]`);
    if (!tag) return { cls: '', text: '' };
    const txt = tag.querySelector('.txt').textContent;
    if (tag.classList.contains('guessed')) return { cls: 'found', text: it.name };
    if (tag.classList.contains('missed')) return { cls: 'missed', text: it.name };
    if (tag.classList.contains('hinted')) return { cls: 'hinted', text: txt };
    return { cls: '', text: String(it.id) };
  }

  // Greedy label placement: try spots around each point, nearest first, avoiding overlaps.
  function place(pts, sizes, bounds, obst){
    const taken = pts.map(p => ({ x: p.x - 9, y: p.y - 9, w: 18, h: 18 })).concat((obst || []).map(o => ({ x: o[0], y: o[1], w: o[2], h: o[3] })));
    const hit = r => taken.some(t => r.x < t.x + t.w + 3 && r.x + r.w + 3 > t.x && r.y < t.y + t.h + 3 && r.y + r.h + 3 > t.y);
    const inB = r => !bounds || (r.x >= bounds.x && r.y >= bounds.y && r.x + r.w <= bounds.x + bounds.w && r.y + r.h <= bounds.y + bounds.h);
    return pts.map((p, i) => {
      const { w, h } = sizes[i];
      const dirs = PREF() === 'left'
        ? ['l', 'lu', 'ld', 'r']
        : PREF() === 'lr' ? (i % 2 ? ['r', 'l', 'ur', 'dr', 'ul', 'dl'] : ['l', 'r', 'ul', 'dl', 'ur', 'dr'])
        : (i % 2 ? ['u', 'd', 'r', 'l', 'ur', 'dr', 'ul', 'dl'] : ['d', 'u', 'r', 'l', 'dr', 'ur', 'dl', 'ul']);
      const at = (d, g) => {
        const r = { w, h, d, g };
        r.x = d.includes('l') ? p.x - g - w : d.includes('r') ? p.x + g : p.x - w / 2;
        r.y = d.includes('u') ? p.y - g - h : d.includes('d') ? p.y + g : p.y - h / 2;
        if (d === 'lu' || d === 'ld') r.y = p.y - h / 2 + (d === 'lu' ? -1 : 1) * (h + 4) * 0.6;
        return r;
      };
      let pick = null;
      for (const g of [12, 30, 52, 80, 115]) {
        for (const d of dirs) { const r = at(d, g); if (!hit(r) && inB(r)) { pick = r; break; } }
        if (pick) break;
      }
      if (!pick) pick = at(dirs[0], 12);
      taken.push(pick);
      return pick;
    });
  }
  // Point on the label edge nearest the dot, for leader lines
  const edge = (r, p) => ({ x: Math.max(r.x, Math.min(p.x, r.x + r.w)), y: Math.max(r.y, Math.min(p.y, r.y + r.h)) });

  // ── Line diagram ──
  function along(wp, n){
    const seg = []; let L = 0;
    for (let i = 1; i < wp.length; i++) { const l = Math.hypot(wp[i][0] - wp[i-1][0], wp[i][1] - wp[i-1][1]); seg.push(l); L += l; }
    return Array.from({ length: n }, (_, k) => {
      let d = L * k / (n - 1), i = 0;
      while (i < seg.length - 1 && d > seg[i]) { d -= seg[i]; i++; }
      const t = seg[i] ? d / seg[i] : 0;
      return { x: wp[i][0] + (wp[i+1][0] - wp[i][0]) * t, y: wp[i][1] + (wp[i+1][1] - wp[i][1]) * t };
    });
  }
  function drawLine(){
    const L = LC(), [VW, VH] = L.size;
    const pts = along(L.waypoints, items.length);
    const sizes = items.map(it => ({ w: boxW(it), h: LH }));
    const rects = place(pts, sizes, { x: 6, y: 6, w: VW - 12, h: VH - 12 }, L.obst);
    const d = 'M' + L.waypoints.map(p => p.join(' ')).join(' L');
    let s = `<svg class="mv-svg${L.fitWidth ? ' fitw' : ''}" viewBox="0 0 ${VW} ${VH}" style="--mvminw:${L.minW || 0}px;max-width:${L.maxW ? L.maxW + 'px' : 'none'}">` + (L.decor || '') +
      `<path d="${d}" fill="none" stroke="${C.color}" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"/>`;
    items.forEach((it, i) => {
      const r = rects[i], p = pts[i];
      if (r.g > 12) { const e = edge(r, p); s += `<line x1="${p.x}" y1="${p.y}" x2="${e.x}" y2="${e.y}" stroke="#9aa3a8" stroke-width="1"/>`; }
      s += `<circle cx="${p.x}" cy="${p.y}" r="6" fill="#fff" stroke="${C.color}" stroke-width="3"/>`;
    });
    items.forEach((it, i) => {
      const r = rects[i];
      s += `<g class="mvl" data-id="${it.id}" transform="translate(${r.x} ${r.y})"><rect width="${r.w}" height="${r.h}" rx="6"/><text x="${r.w / 2}" y="${r.h / 2 + 4.5}" text-anchor="middle"></text></g>`;
    });
    stage.innerHTML = s + '</svg>';
    lineState = { pts };
    sync();
  }

  // ── Shared ──
  function sync(){
    const fresh = [];
    items.forEach(it => {
      const lab = stage.querySelector(`.mvl[data-id="${it.id}"]`); if (!lab) return;
      const st = state(it);
      lab.classList.remove('found', 'missed', 'hinted'); if (st.cls) lab.classList.add(st.cls);
      const t = lab.querySelector('text') || lab; t.textContent = st.text;
      if (st.cls === 'found' && !lastFound.has(it.id)) { lastFound.add(it.id); fresh.push(it); }
    });
    if (fresh.length === 1) focus(fresh[0]);
  }
  function focus(it){
    const lab = stage.querySelector(`.mvl[data-id="${it.id}"]`); if (!lab) return;
    lab.classList.remove('pulse'); void lab.getBoundingClientRect(); lab.classList.add('pulse');
    if (lineState) {
      const r = lab.getBoundingClientRect(), s = stage.getBoundingClientRect();
      if (r.left < s.left || r.right > s.right) stage.scrollBy({ left: r.left - s.left - s.width / 2, behavior: 'smooth' });
      if (r.top < s.top || r.bottom > s.bottom) stage.scrollBy({ top: r.top - s.top - s.height / 2, behavior: 'smooth' });
    }
  }
  // drag the map with the mouse (touch screens already scroll it with a finger)
  let drag = null, dragged = false;
  stage.addEventListener('pointerdown', e => {
    if (e.pointerType !== 'mouse' || e.button !== 0) return;
    drag = { x: e.clientX, y: e.clientY, l: stage.scrollLeft, t: stage.scrollTop }; dragged = false;
  });
  addEventListener('pointermove', e => {
    if (!drag) return;
    const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
    if (!dragged && Math.hypot(dx, dy) < 4) return;
    if (!dragged) { dragged = true; stage.classList.add('dragging'); }
    stage.scrollLeft = drag.l - dx; stage.scrollTop = drag.t - dy;
  });
  addEventListener('pointerup', () => { if (drag) { drag = null; stage.classList.remove('dragging'); } });
  stage.addEventListener('click', e => { if (dragged) { dragged = false; e.stopImmediatePropagation(); } }, true); // a drag isn't a tap
  stage.addEventListener('click', e => {
    const lab = e.target.closest('.mvl'); if (!lab) return;
    const tag = document.querySelector(`.tag[data-id="${lab.dataset.id}"]`);
    if (tag && typeof useHint === 'function') useHint(Number(lab.dataset.id), tag);
  });
  let q = false;
  new MutationObserver(() => { if (q) return; q = true; requestAnimationFrame(() => { q = false; sync(); }); })
    .observe(document.getElementById('groups'), { subtree: true, attributes: true, attributeFilter: ['class'], childList: true, characterData: true });

  function draw(){ lineState = null; drawLine(); }
  function setView(v){
    view = v; panel.classList.toggle('mv-on', v === 'map');
    document.querySelectorAll('.mv-toggle button').forEach(b => b.classList.toggle('on', b.dataset.v === v));
    if (v === 'map' && lineState && LC().startScroll && !lineState.scrolled) requestAnimationFrame(() => { if (LC().startScroll === 'right') stage.scrollLeft = stage.scrollWidth; else stage.scrollTop = stage.scrollHeight; lineState.scrolled = true; });
  }
  document.querySelectorAll('.mv-toggle button').forEach(b => b.addEventListener('click', () => setView(b.dataset.v)));
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(draw);
  draw(); setView('map');
  narrowQ.addEventListener('change', () => { if (C.lineNarrow) { draw(); setView(view); } });
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => setView(view));
})();
