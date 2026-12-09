// interfata Dice & Coffee. vorbeste doar cu gateway-ul de pe tomcat (adrese relative "api/...");
// gateway-ul trimite mai departe la jetty (catalog) si wildfly (booking).

// scurtaturi: $ ia un element din pagina, $$ le ia pe toate
const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];

// scap caracterele speciale, ca textul sa nu fie citit ca html
const esc = s => String(s ?? '').replace(/[&<>"']/g,
    c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));

// functii mici pt afisare: eticheta de dificultate, initialele jocului, culoarea categoriei, nr. de jucatori
const DIFFICULTY = {EASY: 'Easy', MEDIUM: 'Medium', HARD: 'Hard'};
const badge = d => `<span class="badge ${esc(d)}">${DIFFICULTY[d] || esc(d)}</span>`;
const initials = name => name.replace(/[^A-Za-z0-9 ]/g, '').split(' ').filter(Boolean).slice(0, 2).map(w => w[0]).join('').toUpperCase();
const catClass = c => 'cat-' + String(c).toLowerCase();
const players = g => g.minPlayers === g.maxPlayers ? g.minPlayers : `${g.minPlayers}–${g.maxPlayers}`;

// ---------------------------------------------------------------- cereri http

// trimit un request la gateway (tomcat) si intorc json-ul; daca raspunsul e eroare, arunc mesajul primit
async function api(method, path, body) {
    const opts = {method, headers: {Accept: 'application/json'}};
    if (body !== undefined) {
        opts.headers['Content-Type'] = 'application/json';
        opts.body = JSON.stringify(body);
    }
    let res, data;
    try {
        // aici browserul face request la tomcat (gateway), toate cererile din pagina trec pe aici
        res = await fetch('api/' + path, opts);
        data = await res.json().catch(() => ({}));
    } catch (e) {
        throw new Error('The Tomcat gateway is not reachable');
    }
    if (!res.ok) {
        throw new Error(data.error || ('HTTP ' + res.status));
    }
    return data;
}

// mesaj mic jos pe ecran, dispare singur dupa 3.5 secunde
let toastTimer;
function toast(msg, isError = false) {
    const t = $('#toast');
    t.textContent = msg;
    t.className = 'toast show' + (isError ? ' error' : '');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => t.className = 'toast', 3500);
}

// ---------------------------------------------------------------- taburi

// schimb tabul afisat; la New reservation si My reservations cer datele din nou
function showTab(name) {
    $$('.tab').forEach(b => b.classList.toggle('active', b.dataset.tab === name));
    $$('.panel').forEach(p => p.classList.toggle('active', p.id === 'tab-' + name));
    if (name === 'book') refreshBooking();
    if (name === 'mine') loadMine();
}
$$('.tab').forEach(b => b.addEventListener('click', () => showTab(b.dataset.tab)));

// ---------------------------------------------------------------- jocuri

// tabul Games: cer jocurile de la jetty (prin tomcat) cu filtrele alese si le desenez
async function loadGames(e) {
    e?.preventDefault();
    const params = new URLSearchParams();
    for (const [k, v] of new FormData($('#filters'))) if (v) params.set(k, v);
    const qs = params.toString();
    try {
        const games = await api('GET', 'catalog/games' + (qs ? '?' + qs : ''));
        $('#games-count').textContent = `${games.length} game${games.length === 1 ? '' : 's'}`;
        $('#games').innerHTML = games.length ? games.map(g => `
            <tr>
                <td><div class="game-cell">
                    <span class="avatar ${catClass(g.category)}">${esc(initials(g.name))}</span>
                    <div><b>${esc(g.name)}</b><span class="sub">${esc(g.description)}</span></div>
                </div></td>
                <td><span class="chip ${catClass(g.category)}">${esc(g.category)}</span></td>
                <td class="num">${players(g)}</td>
                <td class="num">${g.playTime} min</td>
                <td>${badge(g.difficulty)}</td>
                <td class="num">${g.copies}</td>
                <td class="actions"><button class="btn btn-small btn-outline" data-book="${g.id}">Reserve</button></td>
            </tr>`).join('')
            : '<tr><td colspan="7" class="empty">No games match these filters.</td></tr>';
    } catch (err) {
        $('#games').innerHTML = `<tr><td colspan="7" class="empty">${esc(err.message)}</td></tr>`;
    }
}
$('#filters').addEventListener('submit', loadGames);
$('#filters').addEventListener('reset', () => setTimeout(loadGames));

// butoanele "Reserve" din catalog si din recomandari: duc la rezervare cu jocul deja ales
let preselectedGame = null;
document.addEventListener('click', e => {
    const id = e.target.closest('[data-book]')?.dataset.book;
    if (!id) return;
    preselectedGame = Number(id);
    showTab('book');
});

// ---------------------------------------------------------------- recomandari

// tabul Recommendations: cer recomandari de la jetty si le pun in tabel
$('#recommend-form').addEventListener('submit', async e => {
    e.preventDefault();
    const params = new URLSearchParams();
    for (const [k, v] of new FormData(e.target)) if (v) params.set(k, v);
    try {
        const list = await api('GET', 'catalog/recommend?' + params);
        $('#recommendations').innerHTML = list.length ? list.map((r, i) => `
            <tr>
                <td><span class="rank">${i + 1}</span></td>
                <td><b>${esc(r.name)}</b><span class="sub">${r.playTime} min · ${DIFFICULTY[r.difficulty]}</span></td>
                <td><div class="score"><b>${r.score}</b><span class="bar"><span style="width:${r.score}%"></span></span></div></td>
                <td><ul>${r.reasons.map(x => `<li>${esc(x)}</li>`).join('')}</ul></td>
                <td class="actions"><button class="btn btn-small btn-outline" data-book="${r.gameId}">Reserve</button></td>
            </tr>`).join('')
            : '<tr><td colspan="5" class="empty">No game fits this group size.</td></tr>';
    } catch (err) {
        toast(err.message, true);
    }
});

// ---------------------------------------------------------------- popup

// popup cu titlu, text si butoane; intoarce ce buton s-a apasat
function showModal(title, html, buttons = [{label: 'OK', primary: true, value: true}]) {
    return new Promise(resolve => {
        const modal = $('#modal');
        $('#modal-title').textContent = title;
        $('#modal-text').innerHTML = html;
        const actions = $('#modal-actions');
        actions.innerHTML = '';
        const close = value => {
            modal.hidden = true;
            modal.onclick = null;
            document.removeEventListener('keydown', onKey);
            resolve(value);
        };
        const onKey = e => { if (e.key === 'Escape') close(false); };
        for (const b of buttons) {
            const btn = document.createElement('button');
            btn.type = 'button';
            btn.className = 'btn' + (b.primary ? '' : ' btn-secondary');
            btn.textContent = b.label;
            btn.onclick = () => close(b.value);
            actions.append(btn);
        }
        modal.onclick = e => { if (e.target === modal) close(false); };
        document.addEventListener('keydown', onKey);
        modal.hidden = false;
        actions.lastChild.focus();
    });
}

// ---------------------------------------------------------------- id-ul browserului

// nu exista login: fiecare browser primeste un id aleator, trimis cu fiecare rezervare,
// ca la My reservations sa apara doar rezervarile facute din browserul asta
// citire si scriere in localStorage (cu try, ca sa nu crape daca e blocat)
const store = {
    get(k) { try { return localStorage.getItem(k); } catch { return null; } },
    set(k, v) { try { localStorage.setItem(k, v); } catch { /* private mode */ } }
};
// (cheile rp-* sunt de la numele vechi al aplicatiei; le pastrez ca sa apara rezervarile vechi)
const OWNER = store.get('dc-owner') || store.get('rp-owner') || (() => {
    const id = (crypto.randomUUID ? crypto.randomUUID() : Date.now() + '-' + Math.random().toString(36).slice(2));
    return id;
})();
store.set('dc-owner', OWNER);

// ---------------------------------------------------------------- rezervare noua

// transformari: "18:30" <-> minute, data afisata frumos, durata ca text
const toMin = t => Number(t.slice(0, 2)) * 60 + Number(t.slice(3, 5));
const toTime = m => String(Math.floor(m / 60)).padStart(2, '0') + ':' + String(m % 60).padStart(2, '0');
const prettyDate = d => new Date(d + 'T00:00').toLocaleDateString('en-GB', {weekday: 'short', day: 'numeric', month: 'short', year: 'numeric'});
const duration = m => (m >= 60 ? Math.floor(m / 60) + ' h' : '') + (m % 60 ? ' ' + (m % 60) + ' min' : '');

let rules = null;                       // programul etc., vine de la wildfly
let bookTables = [], bookGames = [];
const chosen = {tableId: null, gameId: null};

// tabul New reservation: cer de la wildfly programul si regulile, apoi umplu data si orele
async function initBooking() {
    rules = await api('GET', 'booking/tables');
    const f = $('#book-form');
    f.date.min = rules.firstDate;
    f.date.max = rules.lastDate;
    f.date.value = rules.firstDate;
    f.customerName.value = (store.get('dc-name') || store.get('rp-name')) || '';
    fillStartOptions();
    if (!f.start.value) {                // too late for today -> start with tomorrow
        const d = new Date(rules.firstDate + 'T00:00');
        d.setDate(d.getDate() + 1);
        f.date.value = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
        fillStartOptions();
    }
}

// orele de inceput din 30 in 30 min; azi doar orele care nu au trecut
function fillStartOptions() {
    const f = $('#book-form');
    const prev = f.start.value;
    const now = new Date();
    const isToday = f.date.value === rules.firstDate;
    const nowMin = now.getHours() * 60 + now.getMinutes();
    const opts = [];
    for (let m = toMin(rules.opens); m < toMin(rules.closes); m += rules.stepMinutes) {
        if (!isToday || m > nowMin) opts.push(toTime(m));
    }
    f.start.innerHTML = opts.length ? opts.map(t => `<option>${t}</option>`).join('')
        : '<option value="">Closed for today</option>';
    f.start.value = opts.includes(prev) ? prev : (opts.includes('18:00') ? '18:00' : (opts[0] || ''));
    fillEndOptions();
}

// orele de sfarsit: de la inceput + 30 min pana la durata maxima (si ora de inchidere)
function fillEndOptions() {
    const f = $('#book-form');
    const prev = f.end.value;
    if (!f.start.value) { f.end.innerHTML = ''; return; }
    const s = toMin(f.start.value);
    const last = Math.min(s + rules.maxMinutes, toMin(rules.closes));
    const opts = [];
    for (let m = s + rules.stepMinutes; m <= last; m += rules.stepMinutes) opts.push(toTime(m));
    f.end.innerHTML = opts.map(t => `<option value="${t}">${t}  (${duration(toMin(t) - s).trim()})</option>`).join('');
    const def = toTime(Math.min(s + 120, last));
    f.end.value = opts.includes(prev) ? prev : def;
}

// de ce nu se poate alege masa (ocupata sau prea mica); null daca e ok
function tableProblem(t, n) {
    if (!t.free) return `${t.name} is already booked at this time. Please choose another table or another time.`;
    if (t.seats < n) return `${t.name} has only ${t.seats} seats, but you are ${n} players. Please choose a bigger table.`;
    return null;
}

// de ce nu se poate alege jocul (nu merge pt grup sau nu mai e exemplar); null daca e ok
function gameProblem(g, n) {
    if (n < g.minPlayers || n > g.maxPlayers) return `${g.name} can be played by ${players(g)} players, but you are ${n}.`;
    if (g.availableCopies <= 0) return `All copies of ${g.name} are already reserved at this time. Please choose another game or another time.`;
    return null;
}

// cand se schimba data, ora sau jucatorii: cer iar mesele libere (wildfly) si jocurile libere (jetty)
async function refreshBooking() {
    const f = $('#book-form');
    try {
        if (!rules) await initBooking();
        const date = f.date.value, start = f.start.value, end = f.end.value;
        if (!date || !start || !end) { renderBooking(); return; }

        // wildfly: ce mese sunt libere? jetty: ce jocuri mai au un exemplar liber?
        const [tables, games] = await Promise.all([
            api('GET', `booking/tables?date=${date}&start=${start}&end=${end}`),
            api('GET', `catalog/games?slot=${encodeURIComponent(`${date} ${start}-${end}`)}`)
        ]);
        bookTables = tables.tables;
        bookGames = games;

        const n = Number(f.players.value) || 1;
        if (preselectedGame !== null) {
            chosen.gameId = preselectedGame;
            preselectedGame = null;
        }
        // scot alegerea care nu mai e posibila dupa noua data / ora / nr. de jucatori
        const t = bookTables.find(x => x.id === chosen.tableId);
        if (t && tableProblem(t, n)) chosen.tableId = null;
        const g = bookGames.find(x => x.id === chosen.gameId);
        if (g && gameProblem(g, n)) chosen.gameId = null;
        renderBooking();
    } catch (err) {
        showModal('Something went wrong', esc(err.message));
    }
}

// desenez mesele si jocurile ca butoane
function renderBooking() {
    const f = $('#book-form');
    const n = Number(f.players.value) || 1;
    $('#tables').innerHTML = bookTables.map(t => `
        <button type="button" class="tile ${tableProblem(t, n) ? 'unavailable' : ''} ${t.id === chosen.tableId ? 'selected' : ''}"
                data-table="${t.id}">${esc(t.name)}</button>`).join('');
    $('#book-games').innerHTML = bookGames.map(g => `
        <button type="button" class="tile ${gameProblem(g, n) ? 'unavailable' : ''} ${g.id === chosen.gameId ? 'selected' : ''}"
                data-game="${g.id}">
            <span class="avatar ${catClass(g.category)}">${esc(initials(g.name))}</span>
            <span class="tile-name">${esc(g.name)}</span>
        </button>`).join('');
    renderSummary();
}

// rezumatul din dreapta cu ce ai ales
function renderSummary() {
    const f = $('#book-form');
    const table = bookTables.find(t => t.id === chosen.tableId);
    const game = bookGames.find(g => g.id === chosen.gameId);
    const time = f.start.value && f.end.value
        ? `${f.start.value} – ${f.end.value}` : null;
    const row = (label, value) => `<dt>${label}</dt><dd class="${value ? '' : 'none'}">${value ? esc(value) : 'not chosen'}</dd>`;
    $('#summary').innerHTML =
        row('Name', f.customerName.value.trim()) +
        row('Date', f.date.value ? prettyDate(f.date.value) : null) +
        row('Time', time) +
        row('Players', f.players.value) +
        row('Table', table?.name) +
        row('Game', game?.name);
}

// click pe o masa: daca nu se poate, popup cu motivul, altfel o aleg
$('#tables').addEventListener('click', e => {
    const tile = e.target.closest('[data-table]');
    if (!tile) return;
    const t = bookTables.find(x => x.id === Number(tile.dataset.table));
    const problem = tableProblem(t, Number($('#book-form').players.value) || 1);
    if (problem) { showModal('Table not available', esc(problem)); return; }
    chosen.tableId = chosen.tableId === t.id ? null : t.id;
    renderBooking();
});

// click pe un joc: la fel ca la mese
$('#book-games').addEventListener('click', e => {
    const tile = e.target.closest('[data-game]');
    if (!tile) return;
    const g = bookGames.find(x => x.id === Number(tile.dataset.game));
    const problem = gameProblem(g, Number($('#book-form').players.value) || 1);
    if (problem) { showModal('Game not available', esc(problem)); return; }
    chosen.gameId = chosen.gameId === g.id ? null : g.id;
    renderBooking();
});

// cand se schimba campurile din formular, actualizez orele si mesele / jocurile libere
{
    const f = $('#book-form');
    f.date.addEventListener('change', () => { fillStartOptions(); refreshBooking(); });
    f.start.addEventListener('change', () => { fillEndOptions(); refreshBooking(); });
    f.end.addEventListener('change', refreshBooking);
    f.players.addEventListener('change', refreshBooking);
    f.customerName.addEventListener('input', renderSummary);
}

// trimit rezervarea la wildfly (prin tomcat) si arat codul primit sau eroarea
$('#book-form').addEventListener('submit', async e => {
    e.preventDefault();
    const f = e.target;
    if (!chosen.tableId) { showModal('Choose a table', 'Please choose a table for your reservation.'); return; }
    if (!chosen.gameId) { showModal('Choose a game', 'Please choose a game for your reservation.'); return; }
    const btn = $('button[type=submit]', f);
    btn.disabled = true;
    try {
        const r = await api('POST', 'booking/reservations', {
            customerName: f.customerName.value.trim(), date: f.date.value, start: f.start.value, end: f.end.value,
            players: Number(f.players.value), tableId: chosen.tableId, gameId: chosen.gameId, ownerId: OWNER
        });
        store.set('dc-name', r.customerName);
        chosen.tableId = chosen.gameId = null;
        refreshBooking();
        const go = await showModal('Reservation confirmed',
            `<span class="modal-code">${esc(r.code)}</span><br>` +
            `${esc(prettyDate(r.date))}, ${esc(r.start)} – ${esc(r.end)}<br>` +
            `${esc(r.tableName)} · ${esc(r.gameName)} · ${r.players} players`,
            [{label: 'Close', value: false}, {label: 'See my reservations', primary: true, value: true}]);
        if (go) showTab('mine');
    } catch (err) {
        showModal('Could not make the reservation', esc(err.message));
        refreshBooking();
    } finally {
        btn.disabled = false;
    }
});

// ---------------------------------------------------------------- rezervarile mele

// tabul My reservations: cer de la wildfly doar rezervarile browserului asta (dupa ownerId)
async function loadMine() {
    try {
        const list = await api('GET', 'booking/reservations?owner=' + encodeURIComponent(OWNER));
        $('#mine').innerHTML = list.length ? list.map(r => {
            const d = new Date(r.date + 'T00:00');
            return `
            <div class="res">
                <div class="res-date"><b>${d.getDate()}</b><span>${d.toLocaleDateString('en-GB', {month: 'short'})}</span></div>
                <div>
                    <div class="res-title">${esc(r.gameName)} <span class="res-time">· ${esc(r.start)} – ${esc(r.end)}</span></div>
                    <div class="res-meta">${esc(prettyDate(r.date))} · ${esc(r.tableName)} · ${r.players} players · code ${esc(r.code)}</div>
                </div>
                <button class="btn btn-small btn-danger" data-cancel="${esc(r.code)}">Cancel</button>
            </div>`;
        }).join('')
            : `<div class="empty-state">You have no reservations yet.<br>
                   <button class="btn" type="button" id="go-book">Make a reservation</button></div>`;
        $('#go-book')?.addEventListener('click', () => showTab('book'));
    } catch (err) {
        $('#mine').innerHTML = `<div class="empty-state">${esc(err.message)}</div>`;
    }
}

// butonul Cancel: cer confirmare, apoi trimit DELETE la wildfly
$('#mine').addEventListener('click', async e => {
    const code = e.target.dataset.cancel;
    if (!code) return;
    const ok = await showModal('Cancel reservation?',
        `Reservation <b>${esc(code)}</b> will be cancelled and the table and game become free again.`,
        [{label: 'Keep it', value: false}, {label: 'Cancel reservation', primary: true, value: true}]);
    if (!ok) return;
    try {
        await api('DELETE', 'booking/reservations/' + encodeURIComponent(code));
        toast('Reservation ' + code + ' cancelled');
        loadMine();
    } catch (err) {
        showModal('Could not cancel', esc(err.message));
    }
});

// ---------------------------------------------------------------- pornire

// la deschiderea paginii incarc lista de jocuri
loadGames();
