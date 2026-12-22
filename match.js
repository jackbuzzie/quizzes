// Forgiving answer matcher, shared by every quiz (Sydney Trains, Blue Mountains, Northern Beaches, Taylor Swift).
// Load before the page's game script:  <script src="match.js"></script>
//
// - Case, accents, punctuation and spaces don't matter; & = and, $ = s
// - Mt/Mount, St/Saint/Street and Nth/North are interchangeable
// - Each quiz can ignore extra words (e.g. "station", "beach")
// - Longer answers allow a small typo (1 letter from 8 letters, 2 from 13; a swapped pair counts as one),
//   as long as only one answer is that close
(function () {
  const SWAP = {mt: 'mount', saint: 'st', street: 'st', nth: 'north'};

  function matchKey(s, drop) {
    return String(s).toLowerCase().normalize('NFKD').replace(/[̀-ͯ]/g, '')
      .replace(/&/g, ' and ').replace(/\$/g, 's').replace(/[’']/g, '').replace(/[^a-z0-9]+/g, ' ')
      .split(' ').filter(w => w && !(drop || []).includes(w)).map(w => SWAP[w] || w).join('');
  }

  // edit distance where swapping two neighbouring letters counts as one
  function osa(a, b) {
    const m = a.length, n = b.length; if (Math.abs(m - n) > 2) return 9;
    const d = []; for (let i = 0; i <= m; i++) d[i] = [i]; for (let j = 0; j <= n; j++) d[0][j] = j;
    for (let i = 1; i <= m; i++) for (let j = 1; j <= n; j++) {
      const c = a[i - 1] === b[j - 1] ? 0 : 1;
      d[i][j] = Math.min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + c);
      if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) d[i][j] = Math.min(d[i][j], d[i - 2][j - 2] + 1);
    }
    return d[m][n];
  }

  // entries: [{item, names: [name, ...aliases]}]; returns guess => item, or null
  window.makeMatcher = function (entries, opts) {
    const drop = (opts && opts.drop) || [];
    const keys = [];
    entries.forEach(e => e.names.forEach(n => { const k = matchKey(n, drop); if (k) keys.push({item: e.item, k}); }));
    return function (raw) {
      const g = matchKey(raw, drop); if (!g) return null;
      const exact = keys.find(x => x.k === g); if (exact) return exact.item;
      let best = 9, hits = [];
      keys.forEach(x => {
        const allow = x.k.length >= 13 ? 2 : x.k.length >= 8 ? 1 : 0; if (!allow) return;
        const d = osa(g, x.k); if (d > allow) return;
        if (d < best) { best = d; hits = [x.item]; } else if (d === best && !hits.includes(x.item)) hits.push(x.item);
      });
      return hits.length === 1 ? hits[0] : null;
    };
  };
  window.matchKey = matchKey;
})();
