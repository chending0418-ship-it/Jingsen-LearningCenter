import {el, marked, content, inputGroup, selection, limitChoices, isAnswered, responseIsCorrect} from './question.js';
import {createAtlas} from './atlas.js?v=20261220';
import {createProgress} from './progress.js';

(() => {

    const assetBase = new URL('../static/map_sprint/', document.baseURI);
    const bankBase = new URL('../api/map-sprint/', document.baseURI);
    const pending = new Map();
    let version;
    let fullRequest;
    let navigation = 0;
    let opening = false;
    const screen = document.querySelector('#screen');
    const progress = document.querySelector('#progress-text');
    let store;
    let rendered = false;
    const pool = {id: 'mistakes', title: '错题池', description: '集中练习答错的题目，答对后移出错题池。'};
    const sourceNames = {
        p1: '练习卷一', p2: '练习卷二', l12: '第一、二讲',
        'l12-hw': '第一、二讲 · 学以致用', l34: '第三、四讲', l5: '第五讲', l6: '第六讲',
        m1128: 'MAP 1128', m1114: '试卷宝 1114'
    };
    let topics = [];
    let questions = [];
    let active;
    const atlasScreen = document.querySelector('#atlas-screen');
    const renderAtlas = createAtlas();
    let queue = [];

    function link(text, hash, className) {
        const anchor = el('a', text, className);
        anchor.href = '#' + hash;
        return anchor;
    }

    function button(text, onClick) {
        const btn = el('button', text, 'action bg-gray-900');
        btn.type = 'button';
        btn.addEventListener('click', onClick);
        return btn;
    }

    function sourceLabel(q) {
        const prefix = q.id.slice(0, q.id.lastIndexOf('-'));
        const name = sourceNames[prefix];
        if (prefix === 'm1128' || prefix === 'm1114') return name + ' · PDF 第 ' + q.page + ' 页';
        const pages = q.endPage ? q.page + '–' + q.endPage : q.page;
        return name + ' · 第 ' + q.n + ' 题 · 第 ' + pages + ' 页';
    }

    function source(q) {
        return [q, ...(q.alsoFrom || [])].map(sourceLabel).join(' ／ ');
    }

    const isDone = q => store.records.get(q.id) === 'correct';
    const isWrong = q => store.reviews.get(q.id)?.wrong === true;
    const wrongQuestions = () => questions.filter(isWrong).sort((a, b) =>
        store.reviews.get(a.id).at - store.reviews.get(b.id).at);
    const poolLabel = () => '错题池（' + questions.filter(isWrong).length + '）';

    function showSync(status, localAvailable) {
        const messages = {
            synced: '进度已同步到服务器',
            syncing: '正在同步进度…',
            locked: localAvailable ? '进度保存在本机，连接后可跨设备续练。' : '连接家庭进度后可保存本次练习。',
            offline: localAvailable ? '暂时连不上服务器，进度已保存在本机，将自动重试。' : '进度尚未保存，请保持页面打开并重新同步。'
        };
        const labels = {synced: '进度已同步', syncing: '正在同步', locked: '连接家庭进度', offline: '同步待重试'};
        document.querySelector('#sync-label').textContent = labels[status];
        document.querySelector('#sync-status').textContent = messages[status];
        document.querySelector('#connect').hidden = status !== 'locked';
        document.querySelector('#retry').hidden = status !== 'offline';
        if (status === 'synced') {
            document.querySelector('#family-login').hidden = true;
            document.querySelector('#connect').setAttribute('aria-expanded', 'false');
        }
    }

    const loginForm = document.querySelector('#family-login');
    const connectButton = document.querySelector('#connect');
    const syncDetails = document.querySelector('#sync-details');
    document.addEventListener('pointerdown', event => {
        if (syncDetails.open && !syncDetails.contains(event.target)) syncDetails.open = false;
    });
    syncDetails.addEventListener('keydown', event => {
        if (event.key === 'Escape') {
            syncDetails.open = false;
            syncDetails.querySelector('summary').focus();
        }
    });
    connectButton.addEventListener('click', () => {
        loginForm.hidden = !loginForm.hidden;
        connectButton.setAttribute('aria-expanded', String(!loginForm.hidden));
        if (!loginForm.hidden) document.querySelector('#family-password').focus();
    });
    document.querySelector('#retry').addEventListener('click', () => store.sync(true));
    loginForm.addEventListener('submit', async e => {
        e.preventDefault();
        const field = document.querySelector('#family-password');
        const error = document.querySelector('#login-error');
        const submit = loginForm.querySelector('button');
        submit.disabled = true;
        error.textContent = '';
        try {
            const response = await fetch(new URL('../api/learning-chat/login', document.baseURI), {
                method: 'POST', headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({password: field.value})
            });
            if (!response.ok) {
                const body = await response.json();
                throw new Error(typeof body.detail === 'string' ? body.detail : '连接失败，请重试。');
            }
            field.value = '';
            await store.sync(true);
            if (loginForm.hidden) {
                syncDetails.open = false;
                syncDetails.querySelector('summary').focus();
            }
        } catch (err) {
            error.textContent = err instanceof TypeError ? '无法连接服务器，请检查网络。' : err.message;
        } finally { submit.disabled = false; }
    });

    const inTopic = id => questions.filter(q => q.topic === id);

    function updateTotals() {
        const complete = topics.filter(t => inTopic(t.id).every(isDone)).length;
        progress.textContent = '已完成 ' + complete + ' / ' + topics.length + ' 个考点';
        progress.hidden = false;
    }

    function focusTitle(node) {
        node.tabIndex = -1;
        node.focus({preventScroll: true});
        node.scrollIntoView({block: 'start'});
    }

    function overview(loading = false) {
        const rows = topics.map(topic => {
            const qs = inTopic(topic.id);
            const done = qs.filter(isDone).length;
            return {...topic, done, total: qs.length, complete: qs.length > 0 && done === qs.length,
                started: qs.some(q => store.records.has(q.id))};
        });
        const wrongCount = questions.filter(isWrong).length;
        const last = rows.find(t => t.id === store.lastTopic);
        const next = rows.find(t => t.started && !t.complete) || rows.find(t => !t.complete);
        const resume = store.lastTopic === pool.id && wrongCount ? pool :
            (last && !last.complete ? last : next || last || rows[0]);
        let resumeLabel = '开始练习';
        if (resume === pool || (last === resume && !resume.complete) || (resume.started && !resume.complete)) resumeLabel = '继续上次练习';
        else if (resume.complete) resumeLabel = '回顾已完成考点';
        else if (store.records.size) resumeLabel = '练习下一个考点';
        renderAtlas({topics: rows, lastTopic: store.lastTopic, wrongCount, resume, resumeLabel, loading});
        if (!loading && resume !== pool) prefetch(resume.id);
    }

    function original(q) {
        const details = el('details');
        details.append(el('summary', '查看原题图片'));
        details.addEventListener('toggle', () => {
            if (!details.open || details.querySelector('img')) return;
            const url = new URL('original/' + q.id + '.webp', assetBase);
            const img = el('img', undefined, 'original');
            img.src = url;
            img.alt = sourceLabel(q) + '的原始排版';
            const full = el('a', '打开原图放大查看', 'text-action');
            full.href = url;
            full.target = '_blank';
            full.rel = 'noopener';
            details.append(img, full);
        });
        return details;
    }

    function allQuestions(qs) {
        const details = el('details', undefined, 'archive');
        details.append(el('summary', '浏览本考点全部原题（' + qs.length + '）'));
        details.addEventListener('toggle', () => {
            if (!details.open || details.querySelector('article')) return;
            for (const q of qs) {
                const article = el('article');
                article.append(el('h3', source(q)), content(q.prompt));
                for (const f of q.fields) {
                    if (f.label) article.append(el('strong', f.label));
                    if (f.choices) {
                        const list = el('ol');
                        list.lang = 'en';
                        for (const option of f.choices) list.append(marked(el('li'), option));
                        article.append(list);
                    }
                }
                details.append(article);
            }
        });
        return details;
    }

    function correctGroup(group) {
        return responseIsCorrect(group.f, selection(group));
    }

    function practice(q, panel, onNext) {
        const form = el('form');
        const title = el('h3', source(q));
        form.dataset.question = q.id;
        if (active === pool) form.append(el('p', topics.find(t => t.id === q.topic).title, 'meta'));
        form.append(title, content(q.prompt));
        if (!q.id.startsWith('p')) form.append(original(q));
        const groups = q.fields.map(inputGroup);
        form.append(...groups.map(g => g.fieldset));
        const submit = el('button', '提交答案', 'action bg-gray-900');
        submit.type = 'submit';
        submit.disabled = true;
        const feedback = el('div', undefined, 'feedback');
        feedback.hidden = true;
        feedback.setAttribute('role', 'status');
        const next = button('继续', onNext);
        next.hidden = true;
        form.addEventListener('input', () => {
            form.dataset.started = 'yes';
            groups.forEach(limitChoices);
            submit.disabled = !groups.every(g => isAnswered(g.f, selection(g)));
        });
        form.addEventListener('submit', event => {
            event.preventDefault();
            if (submit.disabled) return;
            const correct = groups.every(correctGroup);
            store.answer(q.id, correct, active.id);
            if (!correct) queue.push(q);
            for (const group of groups) {
                group.fieldset.disabled = true;
                const {f} = group;
                group.inputs.forEach((input, i) => {
                    if (f.text) return;
                    if (f.answer.includes(i + 1) || (input.checked && correctGroup(group))) input.parentNode.classList.add('correct');
                    else if (input.checked) input.parentNode.classList.add('wrong');
                });
            }
            feedback.append(el('strong', correct ? (active === pool ? '答对了，已移出错题池' : '答对了') : '已加入错题池，稍后再练'));
            const keys = groups.map(({f}) => f.text || f.answer.map(n =>
                '(' + n + ') ' + f.choices[n - 1].replace(/<\/?u>/g, '')).join(' / '));
            feedback.append(el('p', '参考答案：' + keys.join('；')), el('p', q.explanation));
            feedback.hidden = false;
            submit.disabled = true;
            submit.hidden = true;
            next.hidden = false;
            next.textContent = queue.length ? '下一题 →' : '查看完成情况 →';
            updateTotals();
            updateTopicCount();
            next.focus({preventScroll: true});
            feedback.scrollIntoView({block: 'nearest'});
        });
        form.append(feedback, submit, next);
        panel.replaceChildren(form);
        return title;
    }

    function updateTopicCount() {
        if (!active) return;
        const shortcut = screen.querySelector('.pool-link');
        if (shortcut) shortcut.textContent = poolLabel();
        if (active === pool) {
            document.querySelector('#topic-count').textContent = '待复练 ' + questions.filter(isWrong).length + ' 题';
            return;
        }
        const qs = inTopic(active.id);
        document.querySelector('#topic-count').textContent = qs.filter(isDone).length + ' / ' + qs.length + ' 题已答对';
    }

    function pendingQuestions() {
        if (active === pool) return wrongQuestions();
        return inTopic(active.id).filter(q => !isDone(q)).sort((a, b) =>
            Number(store.records.get(a.id) || 0) - Number(store.records.get(b.id) || 0));
    }

    function resetControls(nav, work, topic) {
        const entry = el('button', '清零重练', 'sync-action reset-link');
        entry.type = 'button';
        const confirm = el('div', undefined, 'reset-confirm');
        confirm.hidden = true;
        confirm.id = 'reset-confirm';
        entry.setAttribute('aria-controls', confirm.id);
        entry.setAttribute('aria-expanded', 'false');
        const message = el('p', '清空「' + topic.title + '」的答题记录和错题，从第一题重新开始？');
        const cancel = button('取消', () => {
            confirm.hidden = true;
            entry.setAttribute('aria-expanded', 'false');
            entry.focus();
        });
        cancel.className = 'sync-action';
        const submit = button('确认清零', async () => {
            submit.disabled = true;
            cancel.disabled = true;
            try {
                await store.resetTopic(topic.id);
                if (active === topic) topicPage();
            } catch (err) {
                error.textContent = err instanceof TypeError ? '无法连接服务器，请联网后重试。' : err.message;
                if (!document.querySelector('#connect').hidden) {
                    syncDetails.open = true;
                    loginForm.hidden = false;
                    connectButton.setAttribute('aria-expanded', 'true');
                    document.querySelector('#family-password').focus();
                }
            } finally { submit.disabled = false; cancel.disabled = false; }
        });
        const error = el('p');
        error.setAttribute('role', 'alert');
        const actions = el('div', undefined, 'practice-links');
        actions.append(cancel, submit);
        confirm.append(message, actions, error);
        entry.addEventListener('click', () => {
            confirm.hidden = !confirm.hidden;
            entry.setAttribute('aria-expanded', String(!confirm.hidden));
            if (!confirm.hidden) cancel.focus();
        });
        nav.append(entry);
        work.append(confirm);
    }

    function topicPage(moveFocus = true) {
        const qs = inTopic(active.id);
        let replay = false;
        queue = pendingQuestions();
        const work = el('section', undefined, 'work');
        const count = el('p', undefined, 'meta');
        count.id = 'topic-count';
        const heading = el('h2', active.title);
        const panel = el('div', undefined, 'glass-card');
        panel.id = 'question';
        const nav = el('div', undefined, 'practice-links');
        nav.append(link('← 返回考点目录', '', 'return'));
        if (active !== pool) nav.append(link(poolLabel(), pool.id, 'text-action pool-link'));
        work.append(nav);
        if (active !== pool) resetControls(nav, work, active);
        work.append(heading, el('p', active.description, 'rule'),
            count, panel);
        if (active !== pool) work.append(allQuestions(qs));
        screen.replaceChildren(work);
        updateTopicCount();

        function advance(moveFocus = true) {
            if (!replay) queue = pendingQuestions();
            const q = queue.shift();
            let title;
            if (q) {
                title = practice(q, panel, advance);
            } else if (active === pool) {
                title = el('h3', '当前没有待复练的错题');
                panel.replaceChildren(title, link('返回考点目录', '', 'text-action'));
            } else {
                title = el('h3', '这个考点已完成');
                const actions = el('div', undefined, 'actions');
                const nextTopic = topics.find(t => t.id !== active.id && inTopic(t.id).some(item => !isDone(item)));
                if (nextTopic) actions.append(link('练习下一个考点 →', nextTopic.id, 'text-action'));
                actions.append(button('再练一遍', () => {
                    replay = true;
                    panel.dataset.replay = 'yes';
                    queue = qs.slice();
                    advance();
                }));
                panel.replaceChildren(title, el('p', '已答对本考点全部 ' + qs.length + ' 道题。'), actions);
            }
            if (moveFocus) focusTitle(title);
        }
        advance(false);
        if (moveFocus) focusTitle(heading);
    }

    async function readJSON(url, options) {
        const response = await fetch(url, options);
        if (!response.ok) throw new Error('bank');
        return response.json();
    }

    function fullBank() {
        if (!fullRequest) {
            fullRequest = readJSON(new URL('bank.json', assetBase), {priority: 'low'}).catch(error => {
                fullRequest = null;
                throw error;
            });
        }
        return fullRequest;
    }

    function scheduleOfflineCopy() {
        // Low priority alone does not stop an HTTP/2 transfer from competing
        // with the next page's progress request on a quick exit and return.
        let timer;
        function schedule() {
            clearTimeout(timer);
            if (document.hidden || fullRequest) return;
            timer = setTimeout(() => {
                fullBank().then(bank => fill(questions, bank.questions)).catch(() => {});
            }, 2000);
        }
        document.addEventListener('visibilitychange', schedule);
        window.addEventListener('pagehide', () => clearTimeout(timer));
        schedule();
    }

    // Reuse the very same objects used by progress. Only add the missing
    // question text once the entire set has been checked against the index.
    function fill(target, rows) {
        if (rows.length !== target.length || rows.some((q, i) =>
            q.id !== target[i].id || q.topic !== target[i].topic || !q.fields)) {
            throw new Error('bank');
        }
        rows.forEach((q, i) => {
            if (!target[i].fields) Object.assign(target[i], q);
        });
    }

    function loadQuestions(id) {
        const target = id === pool.id ? questions : inTopic(id);
        if (target.every(q => q.fields)) return;
        if (pending.has(id)) return pending.get(id);
        const request = (async () => {
            // The mixed review pool never sends a list of mistakes to the server.
            if (id !== pool.id) {
                const url = new URL('bank/' + encodeURIComponent(id), bankBase);
                url.searchParams.set('v', version);
                const detail = readJSON(url).then(rows => fill(target, rows));
                // A background copy may finish before this topic on a busy connection.
                if (fullRequest && Promise.any) {
                    return Promise.any([detail, fullRequest.then(bank => fill(questions, bank.questions))]);
                }
                try {
                    await detail;
                    return;
                } catch { /* Older servers and offline browsers may only have bank.json. */ }
            }
            fill(questions, (await fullBank()).questions);
        })().finally(() => pending.delete(id));
        pending.set(id, request);
        return request;
    }

    function prefetch(id) {
        loadQuestions(id)?.catch(() => {}); // A click retries a failed speculative load.
    }

    async function route() {
        const turn = ++navigation;
        const selected = location.hash === '#mistakes' ? pool : topics.find(t => t.id === location.hash.slice(1));
        opening = Boolean(selected);
        if (selected) {
            try {
                const request = loadQuestions(selected.id);
                if (request) await request;
            } catch {
                if (turn !== navigation) return;
                atlasScreen.hidden = true;
                document.querySelector('#practice-shell').hidden = false;
                screen.replaceChildren(el('p', '题库加载失败，请检查网络后重试。'), button('重新加载', route),
                    link('← 返回考点目录', '', 'return'));
                return;
            }
        }
        if (turn !== navigation) return;
        opening = false;
        active = selected;
        atlasScreen.hidden = Boolean(active);
        document.querySelector('#practice-shell').hidden = !active;
        document.querySelector('#practice-header').hidden = !active;
        document.querySelector('#practice-theme').media = active ? 'all' : 'print';
        updateTotals();
        if (active) topicPage();
        else overview();
    }

    async function load() {
        try {
            const request = window.mapCatalogRequest;
            delete window.mapCatalogRequest;
            const catalog = request ? request.then(response => {
                if (!response?.ok) throw new Error('catalog');
                return response.json();
            }) : readJSON(new URL('catalog', bankBase));
            const bank = await catalog.catch(fullBank);
            ({topics, questions, version} = bank);
            store = createProgress(questions, topics, reset => {
                if (!rendered || opening) return;
                updateTotals();
                if (!active) { overview(); return; }
                if (reset?.size && (active === pool || reset.has(active.id))) { topicPage(false); return; }
                updateTopicCount();
                const form = screen.querySelector('#question form');
                if (!screen.querySelector('#question').dataset.replay &&
                    (!form || (!form.dataset.started && pendingQuestions()[0]?.id !== form.dataset.question))) topicPage(false);
            }, showSync);
            // Fetch only static content in parallel. Never commit a practice
            // selection until the existing progress request has settled.
            const initial = location.hash.slice(1) || store.lastTopic || topics[0].id;
            if (topics.some(t => t.id === initial)) prefetch(initial);
            // Show the read-only directory on a slow connection. Never select a
            // practice round or expose cached mastery before accepting reset tokens.
            const preview = setTimeout(() => {
                if (location.hash) return;
                overview(true);
                atlasScreen.hidden = false;
            }, 140);
            try {
                await store.sync();
            } finally {
                clearTimeout(preview);
            }
            rendered = true;
            await route();
            // Keep the original offline coverage and warm the shared mock bank.
            // Let the directory and the likely exercise finish loading first.
            if (version) {
                await Promise.allSettled([...pending.values()]);
                scheduleOfflineCopy();
            }
        } catch {
            screen.replaceChildren(el('p', '题库加载失败，请检查网络后重试。'), button('重新加载', load));
        }
    }

    window.addEventListener('hashchange', () => {
        if (!rendered) return;
        route();
        const id = location.hash.slice(1);
        if (id === pool.id || topics.some(t => t.id === id)) store.selectTopic(id);
        else focusTitle(document.querySelector('#page-title'));
    });
    load();
})();
