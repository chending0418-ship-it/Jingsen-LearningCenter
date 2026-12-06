import {el, content, inputGroup, selection, limitChoices, isAnswered, responseIsCorrect} from './question.js';
import {drawPaper, PAPER_SIZE, POINTS} from './paper.js';

const screen = document.querySelector('#screen');
const storageKey = 'jingsen.map-mock.v1';
let bank, byId, paper;

function action(label, handler, secondary = false) {
    const button = el('button', label, secondary ? 'sync-action' : 'action bg-gray-900');
    button.type = 'button';
    button.addEventListener('click', handler);
    return button;
}

function save() {
    try { sessionStorage.setItem(storageKey, JSON.stringify(paper)); }
    catch { document.querySelector('#save-warning').hidden = false; }
}

function loadPaper() {
    const cached = JSON.parse(sessionStorage.getItem(storageKey));
    if (!cached || !Array.isArray(cached.ids) || cached.ids.length !== PAPER_SIZE ||
        new Set(cached.ids).size !== PAPER_SIZE || !cached.ids.every(id => byId.has(id)) ||
        !Number.isInteger(cached.index) || cached.index < 0 || cached.index >= PAPER_SIZE ||
        typeof cached.finished !== 'boolean' || !cached.answers || typeof cached.answers !== 'object') return null;
    return cached;
}

function start() {
    paper = {ids: drawPaper(bank.questions), index: 0, answers: {}, finished: false};
    save();
    questionPage();
}

function answered(id) {
    return byId.get(id).fields.every((field, i) => isAnswered(field, paper.answers[id]?.[i]));
}

function answeredCount() {
    return paper.ids.filter(answered).length;
}

function focusHeading(heading) {
    heading.tabIndex = -1;
    heading.focus();
}

function questionPage() {
    const q = byId.get(paper.ids[paper.index]);
    const heading = el('h2', '第 ' + (paper.index + 1) + ' 题');
    const count = el('span', undefined, 'meta');
    const picker = el('select');
    picker.setAttribute('aria-label', '跳到题目');
    for (const [i, id] of paper.ids.entries()) {
        const option = el('option');
        option.value = String(i);
        option.textContent = '第 ' + (i + 1) + ' 题' + (answered(id) ? ' · 已答' : ' · 未答完');
        picker.append(option);
    }
    picker.value = String(paper.index);

    function go(index) {
        paper.index = index;
        save();
        questionPage();
    }

    picker.addEventListener('change', () => go(Number(picker.value)));
    const top = el('div', undefined, 'sprint-top');
    top.append(heading, count, picker);
    const panel = el('section', undefined, 'glass-card');
    panel.dataset.question = q.id;
    panel.append(content(q.prompt));
    const groups = q.fields.map(inputGroup);
    function updateCount() {
        count.textContent = '已答 ' + answeredCount() + ' / ' + PAPER_SIZE + ' 题';
    }
    for (const [i, group] of groups.entries()) {
        const value = paper.answers[q.id]?.[i];
        if (group.f.text) group.inputs[0].value = typeof value === 'string' ? value : '';
        else for (const input of group.inputs) input.checked = Array.isArray(value) && value.includes(Number(input.value));
        limitChoices(group);
        panel.append(group.fieldset);
    }
    panel.addEventListener('input', () => {
        groups.forEach(limitChoices);
        paper.answers[q.id] = groups.map(g => g.f.text ? g.inputs[0].value : selection(g));
        save();
        updateCount();
        picker.selectedOptions[0].textContent = heading.textContent + (answered(q.id) ? ' · 已答' : ' · 未答完');
    });
    updateCount();

    const nav = el('div', undefined, 'actions');
    const prev = action('上一题', () => go(paper.index - 1), true);
    prev.disabled = paper.index === 0;
    nav.append(prev);
    if (paper.index < PAPER_SIZE - 1) nav.append(action('下一题 →', () => go(paper.index + 1)));
    else nav.append(action('交卷评分', () => {
        const missing = PAPER_SIZE - answeredCount();
        if (missing && !window.confirm('还有 ' + missing + ' 道未答完，将按 0 分计。确认交卷？')) return;
        paper.finished = true;
        save();
        resultPage();
    }));
    nav.append(action('重新组卷', () => {
        if (window.confirm('重新组卷会替换当前试卷和本卷答案。继续吗？')) start();
    }, true));
    screen.replaceChildren(top, panel, nav);
    focusHeading(heading);
}

function describe(field, value) {
    if (field.text) return value?.trim() || '未作答';
    return value?.length ? value.map(n => field.choices[n - 1].replace(/<\/?u>/g, '')).join(' ／ ') : '未作答';
}

function resultPage() {
    const missed = paper.ids.filter(id => !byId.get(id).fields.every((field, i) =>
        responseIsCorrect(field, paper.answers[id]?.[i])));
    const correct = PAPER_SIZE - missed.length;
    const heading = el('h2', '本卷得分 ' + correct * POINTS + ' / ' + PAPER_SIZE * POINTS);
    const missing = PAPER_SIZE - answeredCount();
    screen.replaceChildren(heading, el('p', '答对 ' + correct + ' 题，答错 ' + (missed.length - missing) +
        ' 题，未答完 ' + missing + ' 题。'), action('再生成一套', start));
    for (const id of missed) {
        const q = byId.get(id);
        const review = el('details', undefined, 'archive');
        const topic = bank.topics.find(t => t.id === q.topic);
        review.append(el('summary', '第 ' + (paper.ids.indexOf(id) + 1) + ' 题 · ' + topic.title +
            (answered(id) ? ' · 答错' : ' · 未答完')), content(q.prompt));
        for (const [i, f] of q.fields.entries()) {
            if (f.label) review.append(el('strong', f.label));
            const key = f.text || [f.answer, ...(f.alternatives || [])].map(a => describe(f, a)).join(' 或 ');
            review.append(el('p', '你的答案：' + describe(f, paper.answers[id]?.[i])), el('p', '参考答案：' + key));
        }
        review.append(el('p', q.explanation));
        screen.append(review);
    }
    focusHeading(heading);
}

async function load() {
    try {
        const response = await fetch(new URL('../static/map_sprint/bank.json', document.baseURI));
        if (!response.ok) throw new Error('bank');
        bank = await response.json();
        byId = new Map(bank.questions.map(q => [q.id, q]));
        if (byId.size < PAPER_SIZE) throw new Error('size');
    } catch {
        screen.replaceChildren(el('p', '题库加载失败，请重试。'), action('重新加载', load));
        return;
    }
    try { paper = loadPaper(); } catch { paper = null; }
    if (paper?.finished) resultPage();
    else if (paper) questionPage();
    else screen.replaceChildren(el('p', '按小知识点的题量占比随机抽题。交卷前可以改答案，刷新当前标签页可继续。', 'rule'),
        action('生成模拟卷', start));
}
load();
