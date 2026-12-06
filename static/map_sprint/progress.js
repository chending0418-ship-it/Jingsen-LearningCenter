// Keep the original per-question keys so existing browsers and open tabs can contribute.
const legacy = 'jingsen.map-sprint.v1.';
const reviewKey = 'jingsen.map-sprint.review.';
const roundPrefix = 'jingsen.map-sprint.round.';
const topicKey = 'jingsen.map-sprint.last-topic';
const endpoint = new URL('../api/map-sprint/progress', document.baseURI);

export function createProgress(questions, topics, notify, status) {
    const ids = new Set(questions.map(q => q.id));
    const aliases = new Map();
    const storageIds = new Map();
    for (const q of questions) {
        const former = (q.alsoFrom || []).filter(source => source.legacy).map(source => source.id);
        storageIds.set(q.id, [q.id, ...former]);
        for (const old of former) aliases.set(old, q.id);
    }
    const canonical = id => aliases.get(id) || id;
    const topicIds = new Set([...topics.map(t => t.id), 'mistakes']);
    const questionTopics = new Map(questions.map(q => [q.id, q.topic]));
    const rounds = new Map();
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

    function remove(key) {
        try { localStorage.removeItem(key); }
        catch { localAvailable = false; }
    }

    function answerKey(prefix, id) {
        const round = rounds.get(questionTopics.get(canonical(id)));
        return prefix + id + (round ? '/' + round : '');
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
        if (persist) write(answerKey(legacy, id), value);
        return true;
    }

    function review(id, event, persist) {
        if (!ids.has(id) || !timestamp(event?.at) || typeof event.wrong !== 'boolean') return false;
        const old = reviews.get(id);
        if (old && (old.at > event.at || (old.at === event.at && (!old.wrong || event.wrong)))) return false;
        reviews.set(id, event);
        if (persist) write(answerKey(reviewKey, id), JSON.stringify(event));
        return true;
    }

    function topic(event, persist) {
        if (!topicIds.has(event?.id) || !timestamp(event.at)) return false;
        if (lastTopic && (lastTopic.at > event.at || (lastTopic.at === event.at && lastTopic.id >= event.id))) return false;
        lastTopic = event;
        if (persist) write(topicKey, JSON.stringify({...event, round: rounds.get(event.id) || ''}));
        return true;
    }

    function loadQuestion(id) {
        for (const key of storageIds.get(id)) {
            const value = read(answerKey(legacy, key));
            record(id, value, false);
            if (timestamp(Number(value))) review(id, {at: Number(value), wrong: true}, false);
            review(id, parse(read(answerKey(reviewKey, key))), false);
        }
    }

    function cachedTopic(value) {
        return value && (value.round || '') === (rounds.get(value.id) || '') && topic(value, false);
    }

    for (const id of topicIds) {
        const token = read(roundPrefix + id);
        if (token) rounds.set(id, token);
    }
    for (const id of ids) loadQuestion(id);
    cachedTopic(parse(read(topicKey)));
    dirty = Boolean(records.size || reviews.size || lastTopic);

    function acceptRounds(current = {}) {
        const changed = new Set();
        for (const id of topicIds) {
            const token = current[id] || '';
            if ((rounds.get(id) || '') === token) continue;
            changed.add(id);
            for (const q of questions) {
                if (q.topic !== id) continue;
                for (const key of storageIds.get(q.id)) {
                    remove(answerKey(legacy, key));
                    remove(answerKey(reviewKey, key));
                }
                records.delete(q.id);
                reviews.delete(q.id);
            }
            if (lastTopic?.id === id) lastTopic = null;
            rounds.set(id, token);
            write(roundPrefix + id, token);
        }
        if (changed.size) {
            for (const q of questions) if (changed.has(q.topic)) loadQuestion(q.id);
            cachedTopic(parse(read(topicKey)));
        }
        return changed;
    }

    async function exchange() {
        const sending = dirty;
        dirty = false;
        const timeout = new AbortController();
        const timeoutId = setTimeout(() => timeout.abort(), 6500);
        const options = {cache: 'no-store', keepalive: true, signal: timeout.signal};
        if (sending) {
            options.method = 'POST';
            options.headers = {'Content-Type': 'application/json'};
            options.body = JSON.stringify({records: Object.fromEntries(records), reviews: Object.fromEntries(reviews), rounds: Object.fromEntries(rounds), lastTopic});
        }
        try {
            const response = await fetch(endpoint, options);
            if (response.status === 401) {
                const versions = await fetch(new URL('rounds', endpoint), {cache: 'no-store', signal: timeout.signal});
                if (!versions.ok) throw new Error('rounds');
                const changed = acceptRounds((await versions.json()).rounds);
                if (changed.size) notify(changed);
                locked = true;
                dirty ||= sending;
                status('locked', localAvailable);
                return;
            }
            if (!response.ok) throw new Error('sync');
            const state = await response.json();
            const reset = acceptRounds(state.rounds);
            let changed = reset.size > 0;
            for (const [id, value] of Object.entries(state.records)) if (record(id, value, true)) changed = true;
            for (const [id, value] of Object.entries(state.reviews)) if (review(id, value, true)) changed = true;
            if (topic(state.lastTopic, true)) changed = true;
            if (changed) notify(reset);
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

    async function resetTopic(id) {
        const previous = rounds.get(id) || '';
        const response = await fetch(new URL('topics/' + encodeURIComponent(id) + '/reset', endpoint), {
            method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({round: previous})
        });
        if (response.status === 401) {
            await sync(true);
            throw new Error('请先连接家庭进度，再清零重练。');
        }
        if (!response.ok && response.status !== 409) throw new Error('清零失败，请检查网络后重试。');
        await sync(true);
        if ((rounds.get(id) || '') === previous) throw new Error('请重新同步，以确认服务器上的最新进度。');
    }

    window.addEventListener('storage', e => {
        if (e.key?.startsWith(roundPrefix)) {
            const id = e.key.slice(roundPrefix.length);
            if ((rounds.get(id) || '') !== e.newValue) sync(true);
            return;
        }
        let changed = false;
        if (e.key === topicKey) changed = cachedTopic(parse(e.newValue));
        else {
            const prefix = [legacy, reviewKey].find(key => e.key?.startsWith(key));
            if (!prefix || !e.newValue) return;
            const [raw, token = ''] = e.key.slice(prefix.length).split('/');
            const id = canonical(raw);
            if (token !== (rounds.get(questionTopics.get(canonical(id))) || '')) return;
            if (prefix === legacy) {
                changed = record(id, e.newValue, false);
                if (timestamp(Number(e.newValue))) changed = review(id, {at: Number(e.newValue), wrong: true}, false) || changed;
            } else changed = review(id, parse(e.newValue), false);
        }
        if (changed) { dirty = true; notify(); sync(); }
    });

    window.addEventListener('online', () => sync(true));
    document.addEventListener('visibilitychange', () => { if (!document.hidden) sync(true); });
    window.addEventListener('pageshow', e => { if (e.persisted) sync(true); });
    return {records, reviews, get lastTopic() { return lastTopic?.id; }, answer, selectTopic, resetTopic, sync};
}
