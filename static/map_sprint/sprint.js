import {createProgress} from './progress.js';

(() => {

    const assetBase = new URL('../static/map_sprint/', document.baseURI);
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
    let selectedGroup = "";
    let queue = [];

    function el(tag, text, className) {
        const node = document.createElement(tag);
        if (text !== undefined) node.textContent = text;
        if (className) node.className = className;
        return node;
    }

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

    function marked(node, text) {
        for (const part of text.split(/(<u>[^<>]*<\/u>)/g)) {
            node.append(part.startsWith('<u>') ? el('u', part.slice(3, -4)) : part);
        }
        return node;
    }

    function content(text) {
        const box = el('div', undefined, 'prompt');
        box.lang = 'en';
        for (const paragraph of text.split(/\n\n+/)) box.append(marked(el('p'), paragraph));
        return box;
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

    function overview() {
        const head = el('div', undefined, 'sprint-top');
        head.append(el('h2', '选择考点'), el('p', questions.filter(isDone).length + ' / ' +
            questions.length + ' 题已答对'));
        const shortcuts = el('div', undefined, 'practice-links');
        shortcuts.append(link(poolLabel(), pool.id, 'text-action'));
        const last = topics.find(t => t.id === store.lastTopic && inTopic(t.id).some(q => !isDone(q)))
            || topics.find(t => inTopic(t.id).some(q => store.records.has(q.id)) && inTopic(t.id).some(q => !isDone(q)));
        if (last && !(store.lastTopic === pool.id && questions.some(isWrong))) shortcuts.append(link('继续练习 · ' + last.title, last.id, 'text-action'));
        const groups = [...new Set(topics.map(topic => topic.group))];
        const filter = el('select');
        filter.setAttribute('aria-label', '按考点分类筛选');
        for (const group of ['', ...groups]) {
            const option = el('option', group || '全部分类');
            option.value = group;
            filter.append(option);
        }
        filter.value = selectedGroup;
        filter.addEventListener('change', () => {
            selectedGroup = filter.value;
            for (const section of screen.querySelectorAll('.topic-group')) {
                section.hidden = Boolean(selectedGroup && section.dataset.group !== selectedGroup);
            }
        });
        head.append(filter);
        screen.replaceChildren(head, shortcuts);
        for (const group of groups) {
            const section = el('section', undefined, 'topic-group');
            section.dataset.group = group;
            section.hidden = Boolean(selectedGroup && group !== selectedGroup);
            let total = 0;
            let correct = 0;
            const grid = el('div', undefined, 'topic-grid');
            for (const topic of topics.filter(t => t.group === group)) {
                const qs = inTopic(topic.id);
                const done = qs.filter(isDone).length;
                total += qs.length;
                correct += done;
                const row = link('', topic.id);
                row.classList.toggle('is-complete', done === qs.length);
                row.append(el('strong', topic.title), el('span',
                    (done === qs.length ? '已完成' : done || qs.some(q => store.records.has(q.id)) ? '继续练习' : '开始练习') +
                    ' · ' + done + ' / ' + qs.length + ' 题已答对'));
                grid.append(row);
            }
            const heading = el('div', undefined, 'group-heading');
            const percent = total ? Math.round(100 * correct / total) : 0;
            heading.append(el('h3', group), el('span', `已答对 ${correct} / ${total} 题（${percent}%）`, 'group-progress'));
            section.append(heading, grid);
            screen.append(section);
        }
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

    function inputGroup(f, index) {
        const fieldset = el('fieldset');
        const multi = f.answer?.length > 1;
        fieldset.append(el('legend', f.label || (multi ? '选择 ' + f.answer.length + ' 项' : '选择一项')));
        const inputs = [];
        if (f.text) {
            const input = el('input', undefined, 'text-entry');
            input.type = 'text';
            input.autocapitalize = 'none';
            input.spellcheck = false;
            input.autocomplete = 'off';
            input.setAttribute('aria-label', f.label);
            fieldset.append(input);
            inputs.push(input);
        } else {
            f.choices.forEach((choice, i) => {
                const label = el('label', undefined, 'option-btn');
                const input = el('input');
                input.type = multi ? 'checkbox' : 'radio';
                input.name = 'field-' + index;
                input.value = String(i + 1);
                const text = marked(el('span', undefined, 'option-text'), (i + 1) + '. ' + choice);
                text.lang = 'en';
                label.append(input, text);
                inputs.push(input);
                fieldset.append(label);
            });
        }
        return {f, fieldset, inputs};
    }

    function selection(group) {
        if (group.f.text) return group.inputs[0].value.trim().toLowerCase();
        return group.inputs.filter(input => input.checked).map(input => Number(input.value));
    }

    function correctGroup(group) {
        const {f} = group;
        const response = selection(group);
        if (f.text) return response === f.text.toLowerCase();
        return [f.answer, ...(f.alternatives || [])].some(key =>
            key.length === response.length && key.every((n, i) => n === response[i]));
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
            for (const g of groups) {
                if (g.f.answer?.length > 1) {
                    const full = selection(g).length >= g.f.answer.length;
                    for (const input of g.inputs) input.disabled = full && !input.checked;
                }
            }
            submit.disabled = !groups.every(g => g.f.text ? !!selection(g) : selection(g).length === g.f.answer.length);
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

    function route() {
        active = location.hash === '#mistakes' ? pool : topics.find(t => t.id === location.hash.slice(1));
        updateTotals();
        if (active) topicPage();
        else overview();
    }

    async function load() {
        try {
            const response = await fetch(new URL('bank.json', assetBase));
            if (!response.ok) throw new Error('bank');
            ({topics, questions} = await response.json());
            store = createProgress(questions, topics, reset => {
                if (!rendered) return;
                updateTotals();
                if (!active) { overview(); return; }
                if (reset?.size && (active === pool || reset.has(active.id))) { topicPage(false); return; }
                updateTopicCount();
                const form = screen.querySelector('#question form');
                if (!screen.querySelector('#question').dataset.replay &&
                    (!form || (!form.dataset.started && pendingQuestions()[0]?.id !== form.dataset.question))) topicPage(false);
            }, showSync);
            await store.sync();
            route();
            rendered = true;
        } catch {
            screen.replaceChildren(el('p', '题库加载失败，请检查网络后重试。'), button('重新加载', load));
        }
    }

    window.addEventListener('hashchange', () => {
        if (!rendered) return;
        route();
        if (active) store.selectTopic(active.id);
        if (!active) focusTitle(screen.querySelector('h2'));
    });
    load();
})();
