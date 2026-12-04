// Keep the original per-question keys so existing browsers and open tabs can contribute.
const legacy = 'jingsen.map-sprint.v1.';
const reviewKey = 'jingsen.map-sprint.review.';
const topicKey = 'jingsen.map-sprint.last-topic';
const endpoint = new URL('../api/map-sprint/progress', document.baseURI);

export function createProgress(questions, topics, notify, status) {
    const ids = new Set(questions.map(q => q.id));
    const topicIds = new Set([...topics.map(t => t.id), 'mistakes']);
    const records = new Map();
    const reviews = new Map();
    let lastTopic = null;
    let localAvailable = true;
    let dirty = false;
    let inFlight = null;
    let again = false;
    let timer;
    let locked = false;

    const timestamp = n => Number.isSafeInteger(n) && n > 0 && n <= 9999999999999;

    function read(key) {
        try { return localStorage.getItem(key); }
        catch { localAvailable = false; return null; }
    }

    function write(key, value) {
        try { localStorage.setItem(key, value); }
        catch { localAvailable = false; }
    }

    function parse(value) {
        try { return JSON.parse(value); }
        catch { return null; }
    }

    function record(id, value, persist) {
        if (!ids.has(id) || (value !== 'correct' && !/^[1-9][0-9]{0,12}$/.test(value))) return false;
        const old = records.get(id);
        if (old === 'correct' || (value !== 'correct' && Number(value) <= Number(old || 0))) return false;
        records.set(id, value);
        if (persist) write(legacy + id, value);
        return true;
    }

    function review(id, event, persist) {
        if (!ids.has(id) || !timestamp(event?.at) || typeof event.wrong !== 'boolean') return false;
        const old = reviews.get(id);
        if (old && (old.at > event.at || (old.at === event.at && (!old.wrong || event.wrong)))) return false;
        reviews.set(id, event);
        if (persist) write(reviewKey + id, JSON.stringify(event));
        return true;
    }

    function topic(event, persist) {
        if (!topicIds.has(event?.id) || !timestamp(event.at)) return false;
        if (lastTopic && (lastTopic.at > event.at || (lastTopic.at === event.at && lastTopic.id >= event.id))) return false;
        lastTopic = event;
        if (persist) write(topicKey, JSON.stringify(event));
        return true;
    }

    for (const id of ids) {
        const value = read(legacy + id);
        if (record(id, value, false) && value !== 'correct') review(id, {at: Number(value), wrong: true}, false);
        review(id, parse(read(reviewKey + id)), false);
    }
    topic(parse(read(topicKey)), false);
    dirty = Boolean(records.size || reviews.size || lastTopic);

    async function exchange() {
        const sending = dirty;
        dirty = false;
        const timeout = new AbortController();
        const timeoutId = setTimeout(() => timeout.abort(), 6500);
        const options = {cache: 'no-store', keepalive: true, signal: timeout.signal};
        if (sending) {
            options.method = 'POST';
            options.headers = {'Content-Type': 'application/json'};
            options.body = JSON.stringify({records: Object.fromEntries(records), reviews: Object.fromEntries(reviews), lastTopic});
        }
        try {
            const response = await fetch(endpoint, options);
            if (response.status === 401) {
                locked = true;
                dirty ||= sending;
                status('locked', localAvailable);
                return;
            }
            if (!response.ok) throw new Error('sync');
            const state = await response.json();
            let changed = false;
            for (const [id, value] of Object.entries(state.records)) if (record(id, value, true)) changed = true;
            for (const [id, value] of Object.entries(state.reviews)) if (review(id, value, true)) changed = true;
            if (topic(state.lastTopic, true)) changed = true;
            if (changed) notify();
            if (!dirty) status('synced', localAvailable);
        } catch {
            dirty ||= sending;
            status('offline', localAvailable);
            timer = setTimeout(() => sync(), 15000);
        } finally { clearTimeout(timeoutId); }
    }

    function sync(force = false) {
        clearTimeout(timer);
        if (force) locked = false;
        if (locked) { status('locked', localAvailable); return Promise.resolve(); }
        if (inFlight) { again = true; return inFlight; }
        status('syncing', localAvailable);
        inFlight = (async () => {
            do {
                again = false;
                await exchange();
            } while (again && !locked);
        })().finally(() => { inFlight = null; });
        return inFlight;
    }

    function selectTopic(id) {
        if (lastTopic?.id === id) return;
        topic({id, at: Math.max(Date.now(), (lastTopic?.at || 0) + 1)}, true);
        dirty = true;
        sync();
    }

    function answer(id, correct, topicId) {
        const at = Math.max(Date.now(), (reviews.get(id)?.at || 0) + 1, (lastTopic?.at || 0) + 1);
        record(id, correct ? 'correct' : String(at), true);
        review(id, {at, wrong: !correct}, true);
        topic({id: topicId, at}, true);
        dirty = true;
        sync();
    }

    window.addEventListener('storage', e => {
        let changed = false;
        if (e.key?.startsWith(legacy)) {
            const id = e.key.slice(legacy.length);
            changed = record(id, e.newValue, false);
            if (changed && e.newValue !== 'correct') review(id, {at: Number(e.newValue), wrong: true}, false);
        } else if (e.key?.startsWith(reviewKey)) {
            changed = review(e.key.slice(reviewKey.length), parse(e.newValue), false);
        } else if (e.key === topicKey) changed = topic(parse(e.newValue), false);
        if (changed) { dirty = true; notify(); sync(); }
    });

    window.addEventListener('online', () => sync(true));
    document.addEventListener('visibilitychange', () => { if (!document.hidden) sync(true); });
    window.addEventListener('pageshow', e => { if (e.persisted) sync(true); });
    return {records, reviews, get lastTopic() { return lastTopic?.id; }, answer, selectTopic, sync};
}
