// jackbuzzie.com API (Cloudflare Worker + D1): quiz leaderboards and the feedback box.
// Replaces the Google Sheets / Apps Script backend; requests and replies keep the same shape.
//   GET  /lb?board=T1&limit=10                              -> {rows: [{name, seconds, hints, found, date}]}
//   POST /lb  {name, run, entries: [{board, seconds, hints, found}]} -> {ids, ranks} | {error}
//   POST /feedback  {text, cid, page, name}                 -> {ok: true} | {error}
// To remove a score or read feedback: Cloudflare dashboard -> Storage & databases -> D1 -> jackbuzzie.
// Extra banned name words: add rows to the "blocked" table.

const ORIGINS = [/^https:\/\/(www\.)?(jackbuzzie\.com|make10game\.com)$/, /^https:\/\/jackbuzzie\.github\.io$/, /^http:\/\/(localhost|127\.0\.0\.1)(:\d+)?$/];
const MIN_SECONDS_PER_ANSWER = 1;   // anything faster is treated as a fake score
const MIN_FOUND = 2;                // scores with fewer answers aren't kept, so one-guess games don't clutter the boards
const FEEDBACK_MAX_CHARS = 500;
const FEEDBACK_PER_HOUR = 100;      // site-wide cap
const FEEDBACK_PER_IP = 6;          // an hour, from one connection
const GAMES_PER_IP = 100;           // new games saved a day, from one connection (a school or phone network can share one)
const EDIT_FOR = 12 * 3600000;      // a game's rows can only be updated this long after its first save
const FEEDBACK_COOLDOWN = 120;      // seconds between messages from the same browser

// Every board and how many answers it has. Saves for unknown boards, or with more answers, are refused.
const TOTALS = {
  overall: 195, T1: 55, T2: 37, T3: 30, T4: 33, T5: 30, T6: 6, T7: 2, T8: 34, T9: 31, M1: 31, M2: 6, M3: 9,
  'taylor/overall': 247, 'taylor/debut': 14, 'taylor/fearless': 25, 'taylor/speakNow': 23, 'taylor/red': 28,
  'taylor/i1989': 21, 'taylor/reputation': 15, 'taylor/lover': 18, 'taylor/folklore': 17, 'taylor/evermore': 17,
  'taylor/midnights': 22, 'taylor/ttpd': 31, 'taylor/showgirl': 16,
  '5sos/overall': 77, '5sos/debut': 12, '5sos/sgfg': 14, '5sos/youngblood': 13, '5sos/calm': 12, '5sos/fivesos5': 14, '5sos/star': 12,
  'mountains/overall': 18, 'beaches/overall': 20,
};

// Name filter. Letters are normalised first (accents stripped, 0→o, 1→i, 3→e, 4→a, 5/$→s, 7→t, @→a).
// ANYWHERE words are blocked inside other words; WHOLE words only when they stand alone ("Dickson" is fine).
const ANYWHERE = ['fuck','shit','cunt','bitch','nigg','faggot','fagot','retard','whore','slut','bastard','twat',
  'nazi','hitler','kike','chink','gook','tranny','wetback','paedo','penis','vagina','dildo','jizz','molest','porn'];
const WHOLE = ['ass','arse','asshole','dick','dicks','cock','cocks','cum','tit','tits','fag','fags','prick','anal','anus',
  'knob','kkk','piss','rape','raped','rapist','pedo','pedos','paki','pakis','coon','coons','spic','spics','wank','wanker'];
const norm = t => String(t).toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f]/g, '')
  .replace(/0/g, 'o').replace(/[1!|]/g, 'i').replace(/3/g, 'e').replace(/[4@]/g, 'a').replace(/[5$]/g, 's').replace(/7/g, 't');
let extra = {at: 0, words: []};
async function badName(db, name) {
  if (Date.now() - extra.at > 60000) {
    const {results} = await db.prepare('SELECT word FROM blocked').all();
    extra = {at: Date.now(), words: results.map(r => norm(r.word).replace(/[^a-z]/g, '')).filter(Boolean)};
  }
  const n = norm(name), squashed = n.replace(/[^a-z]/g, ''), words = n.split(/[^a-z]+/).filter(Boolean);
  return ANYWHERE.concat(extra.words).some(w => squashed.includes(w)) || words.some(w => WHOLE.includes(w));
}

// counts something done from one connection in a period ('2026-12-24', or an hour), and says if it's over the limit.
// Only a hash of the address is kept, and rows are deleted once their period is over
async function overLimit(db, req, kind, ms, max) {
  let ip = req.headers.get('CF-Connecting-IP') || '';
  if (ip.includes(':')) { // IPv6: one home gets a whole /64, so count that rather than each address in it
    const [a, b = ''] = ip.split('::'), h = a.split(':'), t = b ? b.split(':') : [];
    ip = [...h, ...(ip.includes('::') ? Array(Math.max(0, 8 - h.length - t.length)).fill('0') : []), ...t].slice(0, 4).map(x => x.replace(/^0+(?=.)/, '')).join(':');
  }
  const now = Date.now(), period = Math.floor(now / ms);
  const buf = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(`${kind}:${period}:${ip}`));
  const key = kind + ':' + [...new Uint8Array(buf)].slice(0, 12).map(b => b.toString(16).padStart(2, '0')).join('');
  const n = await db.prepare('INSERT INTO hits (key, n, expires) VALUES (?, 1, ?) ON CONFLICT(key) DO UPDATE SET n = n + 1 RETURNING n').bind(key, (period + 1) * ms).first('n');
  if (n === 1) await db.prepare('DELETE FROM hits WHERE expires < ?').bind(now).run();
  return n > max;
}

function cors(req) {
  const o = req.headers.get('Origin') || '';
  return {'Access-Control-Allow-Origin': ORIGINS.some(r => r.test(o)) ? o : 'https://jackbuzzie.com',
    'Access-Control-Allow-Methods': 'GET, POST, OPTIONS', 'Access-Control-Allow-Headers': 'Content-Type', 'Vary': 'Origin'};
}
const json = (req, body, status = 200, cache = 'no-store') =>
  new Response(JSON.stringify(body), {status, headers: {'Content-Type': 'application/json', 'Cache-Control': cache, ...cors(req)}});
const ORDER = 'ORDER BY found DESC, seconds ASC, hints ASC, date ASC';
// Blue Mountains and Northern Beaches: most named, then fewest hints, then fastest
const HINTS_FIRST = new Set(['mountains/overall', 'beaches/overall']);
const orderFor = b => HINTS_FIRST.has(b) ? 'ORDER BY found DESC, hints ASC, seconds ASC, date ASC' : ORDER;
const betterFor = b => HINTS_FIRST.has(b)
  ? '(o.found > m.found OR (o.found = m.found AND (o.hints < m.hints OR (o.hints = m.hints AND (o.seconds < m.seconds OR (o.seconds = m.seconds AND o.date < m.date))))))'
  : '(o.found > m.found OR (o.found = m.found AND (o.seconds < m.seconds OR (o.seconds = m.seconds AND (o.hints < m.hints OR (o.hints = m.hints AND o.date < m.date))))))';

// leaderboard reads, kept 15 seconds per board so a busy board doesn't hit the database every time
const lbCache = new Map();
// Never send a row's id: it holds the game's run code, which is what lets that game update its own rows
async function top(db, board, limit) {
  const hit = lbCache.get(board);
  if (hit && Date.now() - hit.at < 15000) return hit.rows.slice(0, limit);
  const {results} = await db.prepare(`SELECT name, seconds, hints, found, date FROM leaderboard WHERE board = ? ${orderFor(board)} LIMIT 50`).bind(board).all();
  lbCache.set(board, {at: Date.now(), rows: results});
  return results.slice(0, limit);
}

async function save(req, env, d) {
  const name = String(d.name || '').trim().slice(0, 20);
  if (!name) return json(req, {error: 'bad input'});
  if (await badName(env.DB, name)) return json(req, {error: 'name'});
  const run = /^[a-z0-9]{6,40}$/i.test(String(d.run || '')) ? String(d.run) : '';
  let entries = (Array.isArray(d.entries) ? d.entries : []).slice(0, 20)
    .map(x => ({board: String(x.board || 'overall'), seconds: Math.round(Number(x.seconds)),
      hints: Math.max(0, Math.round(Number(x.hints) || 0)), found: Math.min(500, Math.max(0, Math.round(Number(x.found) || 0)))}))
    // a real board, no more answers than it has, and no faster than about a second per answer
    .filter(x => Object.hasOwn(TOTALS, x.board) && x.seconds > 0 && x.found > 0 && x.found <= TOTALS[x.board] && x.seconds >= (x.found - 1) * MIN_SECONDS_PER_ANSWER);
  if (!entries.length) return json(req, {error: 'rejected'});
  entries = entries.filter(x => x.found >= Math.min(MIN_FOUND, TOTALS[x.board]));
  if (!entries.length) return json(req, {ids: {}, ranks: {}});   // too few to keep: the game shows 'not saved'
  const now = Date.now(), ids = {}, ranks = {};
  entries.forEach(x => { ids[x.board] = run ? run + '-' + x.board : crypto.randomUUID(); });
  // games save every 20 seconds, so only a new game counts towards the limit
  const all = Object.values(ids);
  const known = run && await env.DB.prepare(`SELECT 1 AS y FROM leaderboard WHERE id IN (${all.map(() => '?').join(',')}) LIMIT 1`).bind(...all).first('y');
  if (!known && await overLimit(env.DB, req, 'game', 864e5, GAMES_PER_IP)) return json(req, {error: 'busy'}, 429);
  // a run's later saves update its rows (keeping the first save's date) instead of adding new ones
  await env.DB.batch(entries.map(x => {
    return env.DB.prepare('INSERT INTO leaderboard (id, board, name, found, seconds, hints, date) VALUES (?,?,?,?,?,?,?) ' +
      'ON CONFLICT(id) DO UPDATE SET name = excluded.name, found = excluded.found, seconds = excluded.seconds, hints = excluded.hints WHERE leaderboard.date > ?')
      .bind(ids[x.board], x.board, name, x.found, x.seconds, x.hints, now, now - EDIT_FOR);
  }));
  const res = await env.DB.batch(entries.map(x => env.DB.prepare(
    'SELECT 1 + COUNT(*) AS rank FROM leaderboard o, leaderboard m WHERE m.id = ? AND o.board = m.board AND o.id != m.id AND ' + betterFor(x.board))
    .bind(ids[x.board])));
  entries.forEach((x, i) => { ranks[x.board] = res[i].results[0].rank; lbCache.delete(x.board); });
  return json(req, {ids, ranks});
}

async function feedback(req, env, d) {
  const text = String(d.text || '').trim().slice(0, FEEDBACK_MAX_CHARS);
  if (text.length < 3) return json(req, {error: 'empty'});
  const cid = /^[a-z0-9]{6,40}$/i.test(String(d.cid || '')) ? String(d.cid) : 'anon';
  const page = String(d.page || '').replace(/[^a-z0-9_.\-\/]/gi, '').slice(0, 40);
  let name = String(d.name || '').trim().slice(0, 20);
  if (name && await badName(env.DB, name)) name = '';
  const hash = [...new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(text.toLowerCase())))].slice(0, 12).map(b => b.toString(16).padStart(2, '0')).join('');
  const now = Date.now();
  const r = await env.DB.prepare('SELECT ' +
    '(SELECT COUNT(*) FROM feedback WHERE date > ?1) AS hour, ' +
    '(SELECT COUNT(*) FROM feedback WHERE cid = ?2 AND ?2 != \'anon\' AND date > ?3) AS mine, ' +
    '(SELECT COUNT(*) FROM feedback WHERE hash = ?4 AND date > ?1) AS dup')
    .bind(now - 3600000, cid, now - FEEDBACK_COOLDOWN * 1000, hash).first();
  if (r.mine) return json(req, {error: 'slow'});
  if (r.dup) return json(req, {error: 'dup'});
  if (r.hour >= FEEDBACK_PER_HOUR) return json(req, {error: 'busy'});
  if (await overLimit(env.DB, req, 'feedback', 3600000, FEEDBACK_PER_IP)) return json(req, {error: 'busy'});
  await env.DB.prepare('INSERT INTO feedback (date, name, page, message, cid, hash) VALUES (?,?,?,?,?,?)').bind(now, name, page, text, cid, hash).run();
  return json(req, {ok: true});
}

export default {
  async fetch(req, env) {
    const url = new URL(req.url);
    if (req.method === 'OPTIONS') return new Response(null, {status: 204, headers: cors(req)});
    try {
      if (url.pathname === '/lb' && req.method === 'GET') {
        const board = url.searchParams.get('board') || 'overall';
        if (!Object.hasOwn(TOTALS, board)) return json(req, {error: 'bad board'});
        const limit = Math.min(parseInt(url.searchParams.get('limit'), 10) || 10, 50);
        return json(req, {rows: await top(env.DB, board, limit)});
      }
      if ((url.pathname === '/lb' || url.pathname === '/feedback') && req.method === 'POST') {
        let d; try { d = JSON.parse(await req.text()); } catch { return json(req, {error: 'bad json'}); }
        if (!d || typeof d !== 'object') return json(req, {error: 'bad json'});
        return url.pathname === '/feedback' || d.type === 'feedback' ? feedback(req, env, d) : save(req, env, d);
      }
      return json(req, {error: 'not found'}, 404);
    } catch (e) {
      return json(req, {error: 'server error'}, 500);
    }
  },
};
