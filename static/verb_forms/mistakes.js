// Keep only unsent errors. Nothing here is used to restore an old worksheet.
// A correction includes the original errors, even if the first POST is still in flight.
const prefix = 'english.verb-mistakes.v1:';
const queued = new Map();
const sending = new Set();
const blocked = new Set();
const memoryOnly = new Set();
const status = document.getElementById('sync-status');
const retry = document.getElementById('sync-retry');
let retryTimer;

function showStatus() {
    const pending = queued.size > 0;
    const failed = [...queued.keys()].some(key => !sending.has(key) && !blocked.has(key));
    retry.hidden = !failed && !blocked.size;
    status.classList.toggle('error', failed || blocked.size > 0);
    status.textContent = blocked.size ? '有错题未能保存，请保留批改截图。'
        : memoryOnly.size ? '浏览器无法暂存，请等错题保存后再离开。'
        : failed ? '有错题尚未同步，请联网重试。'
        : pending ? '正在保存错题…' : '错题已保存，首次错答会保留。';
    if (failed && !retryTimer) retryTimer = setTimeout(flush, 30000);
}

function post(body, signal) {
    return fetch('../api/english/verb-forms/mistakes', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body, keepalive: true, cache: 'no-store', signal
    });
}

async function send(key) {
    if (sending.has(key)) return;
    blocked.delete(key);
    sending.add(key);
    showStatus();
    const body = queued.get(key);
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 10000);
    try {
        const response = await post(body, controller.signal);
        if ([400, 403, 404, 422].includes(response.status)) blocked.add(key);
        if (!response.ok || !(await response.json()).saved) return;
        if (queued.get(key) === body) {
            queued.delete(key);
            memoryOnly.delete(key);
        }
        // Another tab or a new correction may have saved a newer version.
        if (localStorage.getItem(key) === body) localStorage.removeItem(key);
    } catch {
        // Storage can be restricted. Grading and in-memory retries still work.
    } finally {
        clearTimeout(timeout);
        sending.delete(key);
        if (queued.has(key) && queued.get(key) !== body) send(key);
        else showStatus();
    }
}

function flush() {
    clearTimeout(retryTimer);
    retryTimer = null;
    for (const key of queued.keys()) if (!blocked.has(key)) send(key);
}

export function recordMistakes(state, paper, correct) {
    if (!state.original) {
        const mistakes = {};
        for (const {blanks} of paper) {
            for (const b of blanks) {
                const value = state.answers[b.base];
                if (!correct(b, value)) mistakes[b.base] = value;
            }
        }
        if (!Object.keys(mistakes).length) return;
        state.original = {sequence: state.sequence, token: state.token,
            first_at: new Date().toISOString(), mistakes};
    }
    const corrections = {};
    for (const {blanks} of paper) {
        for (const b of blanks) {
            if (Object.prototype.hasOwnProperty.call(state.original.mistakes, b.base) && correct(b, state.answers[b.base])) {
                corrections[b.base] = state.answers[b.base];
            }
        }
    }
    const count = Object.keys(corrections).length;
    if (count === state.savedCount) return;
    state.savedCount = count;
    const key = prefix + state.sequence;
    const body = JSON.stringify({...state.original, corrections});
    queued.set(key, body);
    try {
        localStorage.setItem(key, body);
        memoryOnly.delete(key);
    } catch {
        memoryOnly.add(key);
    }
    send(key);
}

export function startSync() {
    retry.addEventListener('click', () => { blocked.clear(); flush(); });
    window.addEventListener('pagehide', () => {
        // If storage was blocked, a newer correction may only exist in memory.
        for (const key of memoryOnly) {
            if (!blocked.has(key)) post(queued.get(key)).catch(() => {});
        }
    });
    window.addEventListener('online', flush);
    window.addEventListener('pageshow', event => { if (event.persisted) flush(); });
    try {
        for (const key of Object.keys(localStorage)) {
            if (!key.startsWith(prefix)) continue;
            const body = localStorage.getItem(key);
            if (body) queued.set(key, body);
        }
    } catch { /* Storage is optional for online use. */ }
    flush();
}

export function clearSavedMessage() {
    if (!queued.size) status.textContent = '';
}
