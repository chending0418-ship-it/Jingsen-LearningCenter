// Only the current page holds a pending submission. No browser persistence.
// Each correction carries the original errors so requests can arrive out of order.
export function recordMistakes(state, paper, correct) {
    const blanks = paper.flatMap(q => q.blanks);
    if (!state.original) {
        const mistakes = {};
        for (const b of blanks) {
            if (!correct(b, state.answers[b.base])) mistakes[b.base] = state.answers[b.base];
        }
        if (!Object.keys(mistakes).length) return;
        state.original = {sequence: state.sequence, token: state.token,
            first_at: new Date().toISOString(), mistakes};
    }
    const corrections = {};
    for (const b of blanks) {
        if (b.base in state.original.mistakes && correct(b, state.answers[b.base])) {
            corrections[b.base] = state.answers[b.base];
        }
    }
    const body = JSON.stringify({...state.original, corrections});
    if (state.lastSubmission === body) return;
    state.lastSubmission = state.unsaved = body;
    retrySave(state);
}

export async function retrySave(state) {
    if (!state?.unsaved || state.sending === state.unsaved) return;
    const body = state.unsaved;
    state.sending = body;
    const error = document.getElementById('sync-error');
    const next = document.getElementById('next-round');
    error.hidden = true;
    next.disabled = true;
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 10000);
    try {
        const response = await fetch('../api/english/verb-forms/mistakes', {
            method: 'POST', headers: {'Content-Type': 'application/json'},
            body, keepalive: true, cache: 'no-store', signal: controller.signal
        });
        if (response.ok && (await response.json()).saved && state.sending === body) {
            state.unsaved = null;
        }
    } catch {
        // The page can retry on reconnect or with the explicit retry button.
    } finally {
        clearTimeout(timer);
        if (state.sending === body) {
            state.sending = null;
            if (next.dataset.sequence === String(state.sequence)) {
                next.disabled = Boolean(state.unsaved);
                error.hidden = !state.unsaved;
            }
        }
    }
}
