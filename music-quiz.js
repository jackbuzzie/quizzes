// shared game for the music quizzes (Taylor Swift, 5SOS).
// Each page defines albums, ERA_ICONS, LB_GAME and LB_BOARDS before loading this.

    // ── Normalization (forgiving matcher) ────────────────────────────────
    const normalize = s => s.toLowerCase()
        .replace(/&/g, ' and ')
        .replace(/\$/g, 's')
        .replace(/[^a-z0-9\s]/g, ' ')
        .replace(/\s+/g, ' ')
        .trim();
    const stripSpaces = s => s.replace(/ /g, '');

    // ── Build lookup index ───────────────────────────────────────────────
    const byKey = {};                 // key -> album
    const trackList = [];             // {album, title, norm, noSpace}
    albums.forEach(a => {
        byKey[a.key] = a;
        a.tracks.forEach(title => {
            const norm = normalize(title);
            trackList.push({ albumKey: a.key, title, norm, noSpace: stripSpaces(norm) });
        });
    });
    const TOTAL = trackList.length;
    // forgiving matcher: match.js (shared with every quiz); a title on two albums is one answer
    const seenNorm = new Set();
    const matchTrack = makeMatcher(trackList.filter(t => !seenNorm.has(t.norm) && seenNorm.add(t.norm)).map(t => ({item: t, names: [t.title]})));

    // ── Game state ───────────────────────────────────────────────────────
    let guessed = new Set();          // normalized titles found
    let gameActive = false;
    let gameStarted = false;
    let globalSeconds = 0;
    let albumSeconds = {};
    let albumDone = {};
    albums.forEach(a => { albumSeconds[a.key] = 0; albumDone[a.key] = false; });
    const hintState = {};             // norm -> hint level
    let totalHints = 0;

    const fmt = s => `${Math.floor(s/60)}:${(s%60).toString().padStart(2,'0')}`;

    // ── Hint text ──────────────────────────────────────────────────────────
    // level 0 hidden | level 1 all underscores | level 2+ reveal (level-1) letters
    function getHintText(title, level) {
        if (level <= 0) return title;
        const reveal = Math.max(0, level - 1);
        let letterIdx = 0;
        return Array.from(title).map(c => {
            if (/[a-z0-9]/i.test(c)) {
                const show = letterIdx < reveal;
                letterIdx++;
                return show ? c : '_';
            }
            return c; // keep spaces & punctuation visible
        }).join('');
    }

    function useHint(norm, tagEl) {
        if (!gameActive || guessed.has(norm)) return;
        const t = trackList.find(t => t.norm === norm);
        if (!t) return;
        const maxLevel = 1 + Array.from(t.title).filter(c => /[a-z0-9]/i.test(c)).length;
        if ((hintState[norm] || 0) >= maxLevel) return;
        lbOnGuess();
        hintState[norm] = (hintState[norm] || 0) + 1;
        totalHints++;
        document.getElementById('hintCount').textContent = totalHints;
        const textEl = tagEl.querySelector('.song-text');
        textEl.textContent = getHintText(t.title, hintState[norm]);
        tagEl.classList.add('hinted');
    }

    // ── Build the board ──────────────────────────────────────────────────
    window.LB_ICONS = ERA_ICONS; // leaderboard tabs use the era symbols
    function buildBoard() {
        const grid = document.getElementById('albumsGrid');
        const summaries = document.getElementById('albumSummaries');

        albums.forEach(a => {

            // left-panel summary row
            const sum = document.createElement('div');
            sum.className = 'album-summary';
            sum.id = `sum-${a.key}`;
            sum.style.setProperty('--accent', a.accent);
            sum.innerHTML = `
                <div class="summary-dot sym">${ERA_ICONS[a.key]}</div>
                <div class="summary-name">${a.name}</div>
                <div class="summary-count"><span id="sumCount-${a.key}">0</span>/${a.tracks.length}</div>
                <div class="summary-timer" id="sumTimer-${a.key}">0:00</div>`;
            summaries.appendChild(sum);

            // album card
            const card = document.createElement('div');
            card.className = 'album-card';
            card.style.setProperty('--accent', a.accent);
            card.style.setProperty('--accent-soft', a.accentSoft);
            card.innerHTML = `
                <div class="album-header">
                    <div class="album-badge sym" title="${a.badge}">${ERA_ICONS[a.key]}</div>
                    <div class="album-header-info">
                        <div class="album-title">${a.name}</div>
                        <div class="album-meta"><span id="hdrCount-${a.key}">0</span>/${a.tracks.length} | ${a.meta}</div>
                    </div>
                    <div class="album-timer" id="cardTimer-${a.key}">0:00</div>
                </div>
                <div class="progress-bar"><div class="progress-fill" id="bar-${a.key}"></div></div>
                <div class="songs-list" id="list-${a.key}"></div>`;
            grid.appendChild(card);

            // song tags
            const list = card.querySelector(`#list-${a.key}`);
            a.tracks.forEach(title => {
                const norm = normalize(title);
                const tag = document.createElement('div');
                tag.className = 'song-tag';
                tag.dataset.norm = norm;

                const textEl = document.createElement('span');
                textEl.className = 'song-text';
                textEl.textContent = title; // hidden by transparent color
                tag.appendChild(textEl);

                const hintBtn = document.createElement('button');
                hintBtn.className = 'hint-btn';
                hintBtn.type = 'button';
                hintBtn.title = 'Reveal a letter';
                hintBtn.textContent = '?';
                hintBtn.addEventListener('click', e => { e.stopPropagation(); useHint(norm, tag); });
                tag.appendChild(hintBtn);
                tag.addEventListener('click', () => useHint(norm, tag));

                list.appendChild(tag);
            });
        });
    }

    // ── Reveal a guessed song (handles same title on >1 album) ───────────
    function revealGuessed(norm) {
        document.querySelectorAll('.song-tag').forEach(tag => {
            if (tag.dataset.norm === norm && !tag.classList.contains('guessed')) {
                const t = trackList.find(x => x.norm === norm);
                const textEl = tag.querySelector('.song-text');
                if (t) textEl.textContent = t.title;
                tag.classList.remove('hinted');
                tag.classList.add('guessed', 'new');
                setTimeout(() => tag.classList.remove('new'), 400);
            }
        });
    }

    // ── Progress + score ─────────────────────────────────────────────────
    function updateProgress() {
        let found = 0;
        albums.forEach(a => {
            const c = a.tracks.filter(t => guessed.has(normalize(t))).length;
            found += c;
            document.getElementById(`sumCount-${a.key}`).textContent = c;
            document.getElementById(`hdrCount-${a.key}`).textContent = c;
            document.getElementById(`bar-${a.key}`).style.width = (c / a.tracks.length * 100) + '%';
        });
        document.getElementById('totalScore').textContent = guessed.size;
        document.getElementById('remaining').textContent = TOTAL - guessed.size;
    }

    function checkCompletion() {
        albums.forEach(a => {
            if (!albumDone[a.key] && a.tracks.every(t => guessed.has(normalize(t)))) {
                albumDone[a.key] = true;
                document.getElementById(`sum-${a.key}`).classList.add('done');
                document.getElementById(`cardTimer-${a.key}`).classList.add('done');
            }
        });
        if (albums.every(a => albumDone[a.key])) endGame(true);
    }

    // ── Submit a guess ──────────────────────────────────────────────────
    function submitGuess() {
        if (!gameActive) return;
        const input = document.getElementById('songInput');
        const raw = input.value.trim();
        if (!raw) return;
        lbOnGuess();
        const feedback = document.getElementById('feedback');
        const match = matchTrack(raw);

        if (match && guessed.has(match.norm)) {
            feedback.className = 'feedback show incorrect';
            feedback.textContent = 'Already found';
        } else if (match) {
            guessed.add(match.norm);
            lbOnFound(albums.filter(a => a.tracks.some(t => normalize(t) === match.norm)).map(a => a.key));
            feedback.className = 'feedback show correct';
            feedback.textContent = `${match.title} (${byKey[match.albumKey].name})`;
            revealGuessed(match.norm);
            updateProgress();
            checkCompletion();
        } else {
            feedback.className = 'feedback show incorrect';
            feedback.textContent = 'Not a track in this game';
        }
        input.value = '';
        input.focus();
    }

    // ── Timers ──────────────────────────────────────────────────────────
    function startTimers() {
        setInterval(() => {
            if (!gameStarted || !gameActive || !lbClock) return;
            globalSeconds++;
            document.getElementById('globalTimer').textContent = fmt(globalSeconds);
            albums.forEach(a => {
                if (!albumDone[a.key] && lbStart[a.key]) {
                    albumSeconds[a.key]++;
                    const ts = fmt(albumSeconds[a.key]);
                    document.getElementById(`cardTimer-${a.key}`).textContent = ts;
                    document.getElementById(`sumTimer-${a.key}`).textContent = ts;
                }
            });
        }, 1000);
    }

    // ── Start / give up / end ────────────────────────────────────────────
    function startGame() {
        gameStarted = true; gameActive = true;
        document.getElementById('startOverlay').style.display = 'none';
        const input = document.getElementById('songInput');
        input.disabled = false;
        document.getElementById('submitBtn').disabled = false;
        input.focus();
    }

    function giveUp() {
        if (!gameActive) return;
        if (!tapTwice(document.getElementById('giveUpBtn'), 'Tap again to give up')) return;
        gameActive = false;
        endGame(false);
    }

    function endGame(completed) {
        if (window.gcEvent) gcEvent(completed ? 'Finished' : 'Gave up');
        gameActive = false;
        document.getElementById('songInput').disabled = true;
        document.getElementById('submitBtn').disabled = true;

        // reveal misses
        document.querySelectorAll('.song-tag').forEach(tag => {
            if (!tag.classList.contains('guessed')) {
                const t = trackList.find(x => x.norm === tag.dataset.norm);
                if (t) tag.querySelector('.song-text').textContent = t.title;
                tag.classList.remove('hinted');
                tag.classList.add('missed');
            }
        });

        const score = guessed.size;
        const pct = Math.round(score / TOTAL * 100);
        document.getElementById('modalTitle').textContent = completed ? 'Complete' : 'Revealed';
        document.getElementById('modalSub').textContent = `${fmt(globalSeconds)} | ${totalHints} hint${totalHints !== 1 ? 's' : ''} used`;
        document.getElementById('finalScore').textContent = `${score} / ${TOTAL}`;

        let msg;
        if (pct === 100) msg = "Every track.";
        else if (pct >= 85) msg = "Nearly every track.";
        else if (pct >= 65) msg = "Most of the catalogue.";
        else if (pct >= 40) msg = "About half the catalogue.";
        else msg = "Plenty left to find.";
        document.getElementById('finalMessage').textContent = msg;

        const bd = document.getElementById('finalBreakdown');
        bd.innerHTML = '';
        albums.forEach(a => {
            const c = a.tracks.filter(t => guessed.has(normalize(t))).length;
            const done = albumDone[a.key];
            const row = document.createElement('div');
            row.className = 'final-row';
            row.innerHTML = `
                <div class="final-dot" style="background:${a.accent}"></div>
                <div class="final-name">${a.name}</div>
                <div class="final-stat ${done ? 'complete' : ''}">${done ? '✓ ' + fmt(albumSeconds[a.key]) : c + '/' + a.tracks.length}</div>`;
            bd.appendChild(row);
        });

        document.getElementById('endModal').classList.add('active');
        lbAfterGame();
    }

    function resetQuiz() { if (tapTwice(document.getElementById('resetBtn'), 'Tap again to reset')) location.reload(); }

    // ── Init ────────────────────────────────────────────────────────────
    function init() {
        buildBoard();
        updateProgress();
        startTimers();
        const input = document.getElementById('songInput');
        input.disabled = true;
        document.getElementById('submitBtn').disabled = true;
        document.getElementById('startBtn').addEventListener('click', startGame);
        document.getElementById('submitBtn').addEventListener('click', submitGuess);
        input.addEventListener('keypress', e => { if (e.key === 'Enter') submitGuess(); });
        document.getElementById('giveUpBtn').addEventListener('click', giveUp);
        document.getElementById('resetBtn').addEventListener('click', resetQuiz);
    }

    init();

const LB_UNIT = 'songs';
const lbCounts = () => { const c = {overall: trackList.filter(t => guessed.has(t.norm)).length}; albums.forEach(a => { c[a.key] = a.tracks.filter(t => guessed.has(normalize(t))).length; }); return c; };
const lbHints = () => totalHints;
