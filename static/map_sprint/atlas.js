import {el} from './question.js';

const byId = id => document.getElementById(id);
const statusText = topic => topic.complete ? '已完成' : '待练';

function icon(name) {
    const ns = 'http://www.w3.org/2000/svg';
    const svg = document.createElementNS(ns, 'svg');
    const use = document.createElementNS(ns, 'use');
    svg.setAttribute('class', 'ico');
    svg.setAttribute('aria-hidden', 'true');
    use.setAttribute('href', '#' + name);
    svg.append(use);
    return svg;
}

function control(text, className) {
    const button = el('button', text, className);
    button.type = 'button';
    return button;
}

export function createAtlas() {
    const mobile = window.matchMedia('(max-width: 710px)');
    const bands = byId('bands');
    const nav = byId('group-nav');
    const select = byId('group-select');
    const list = byId('topic-list');
    const filters = document.querySelector('.filters');
    let loading = false;
    let topics = [];
    let groups = new Map();
    let lastTopic;
    let category = '';
    let filter = 'all';
    let expanded = '';
    let located = '';
    let reading = '';

    function readTopic(topic) {
        reading = topic?.id || '';
        const readout = byId('readout');
        readout.replaceChildren();
        if (!topic) return;
        if (loading) { readout.append(el('b', topic.number), topic.title); return; }
        if (topic.id === lastTopic) readout.append('上次练习　');
        readout.append(el('b', topic.number), topic.title + '　' + topic.done + ' / ' + topic.total + ' 题曾答对');
    }

    function locate(topic) {
        filter = 'all';
        located = topic.id;
        selectCategory(topic.group);
        readTopic(topic);
        const row = list.querySelector('[data-topic="' + CSS.escape(topic.id) + '"]');
        row.focus({preventScroll: true});
        row.scrollIntoView({block: 'center'});
    }

    function cell(topic) {
        const button = control(undefined, 'cell');
        if (!loading) button.classList.add(topic.complete ? 'done' : 'pending');
        button.classList.toggle('is-last', topic.id === lastTopic);
        button.dataset.locate = topic.id;
        button.title = loading ? topic.title : topic.title + ' · ' + statusText(topic);
        button.setAttribute('aria-label', topic.number + ' ' + button.title + '，定位到练习目录');
        button.append(el('span', topic.number, 'cell-face'), el('span', topic.title, 'cell-name'));
        button.addEventListener('pointerenter', () => readTopic(topic));
        button.addEventListener('focus', () => readTopic(topic));
        button.addEventListener('click', () => locate(topic));
        return button;
    }

    function renderBands() {
        bands.replaceChildren();
        for (const [name, items] of groups) {
            const band = el('div', undefined, 'band');
            const label = control(name, 'band-label');
            label.addEventListener('click', () => {
                located = '';
                filter = 'all';
                selectCategory(name);
                document.querySelector('.list-title').focus();
            });
            const summary = control(undefined, 'mobile-summary');
            const cells = el('div', undefined, 'cells');
            cells.id = 'points-' + items[0].number;
            summary.setAttribute('aria-controls', cells.id);
            const mini = el('span', undefined, 'mini');
            mini.setAttribute('aria-hidden', 'true');
            for (const topic of items) {
                mini.append(el('i', undefined, topic.complete ? 'done' : 'pending'));
                cells.append(cell(topic));
            }
            summary.append(el('span', name, 'group-name'), mini, icon('down'));
            summary.setAttribute('aria-expanded', String(expanded === name));
            band.classList.toggle('open', expanded === name);
            summary.addEventListener('click', () => {
                const previous = bands.querySelector('.open');
                previous?.classList.remove('open');
                previous?.querySelector('.mobile-summary').setAttribute('aria-expanded', 'false');
                expanded = expanded === name ? '' : name;
                band.classList.toggle('open', Boolean(expanded));
                summary.setAttribute('aria-expanded', String(Boolean(expanded)));
            });
            band.append(label, summary, cells);
            bands.append(band);
        }
    }

    function renderNav() {
        nav.replaceChildren();
        select.replaceChildren();
        for (const name of ['', ...groups.keys()]) {
            const count = name ? groups.get(name).length : topics.length;
            const title = name || '全部分类';
            const button = control(undefined, 'group-btn');
            button.dataset.group = name;
            button.append(el('span', title), el('span', count));
            nav.append(button);
            select.add(new Option(title + '（' + count + ' 个知识点）', name));
        }
    }

    function topicRow(topic) {
        const row = el('a', undefined, 'topic-row');
        if (!loading) row.className += topic.complete ? ' done is-complete' : ' pending';
        row.classList.toggle('located', located === topic.id);
        if (!loading) row.href = '#' + topic.id;
        row.dataset.topic = topic.id;
        row.setAttribute('aria-label', loading ? topic.title : '练习 ' + topic.title + '，' + statusText(topic) + '，曾答对 ' + topic.done + ' / ' + topic.total + ' 题');
        const state = el('span', undefined, 'state');
        state.append(icon(topic.complete ? 'check' : 'partial'), statusText(topic));
        row.append(el('span', topic.number, 'row-no'), el('span', topic.title, 'topic-name'),
            el('span', topic.done + ' / ' + topic.total + ' 题', 'row-count'), state, icon('forward'));
        return row;
    }

    function renderList() {
        list.replaceChildren();
        let count = 0;
        for (const button of filters.querySelectorAll('button')) {
            button.setAttribute('aria-pressed', String(button.dataset.filter === filter));
        }
        for (const [name, items] of groups) {
            if (category && category !== name) continue;
            const visible = items.filter(topic => filter === 'all' || topic.complete === (filter === 'done'));
            if (!visible.length) continue;
            count += visible.length;
            const section = el('section', undefined, 'list-group');
            const heading = el('h4', name);
            const done = items.reduce((n, t) => n + t.done, 0);
            const total = items.reduce((n, t) => n + t.total, 0);
            heading.append(el('small', '已答对 ' + done + ' / ' + total + ' 题', 'group-score'));
            const rows = el('div', undefined, 'topic-rows');
            rows.append(...visible.map(topicRow));
            section.append(heading, rows);
            list.append(section);
        }
        byId('list-name').textContent = category || '全部知识点';
        byId('list-count').textContent = count + ' 项';
        if (!count) list.append(el('p', filter === 'pending' ? '此范围内的知识点已全部完成。' : '此范围内还没有已完成的知识点。', 'empty'));
    }

    function selectCategory(name) {
        category = name;
        select.value = category;
        for (const button of nav.children) {
            button.setAttribute('aria-pressed', String(button.dataset.group === category));
        }
        renderList();
    }

    nav.addEventListener('click', event => {
        const button = event.target.closest('button');
        if (button) { located = ''; selectCategory(button.dataset.group); }
    });
    select.addEventListener('change', () => { located = ''; selectCategory(select.value); });
    filters.addEventListener('click', event => {
        const button = event.target.closest('button');
        if (!button) return;
        filter = button.dataset.filter;
        located = '';
        renderList();
    });
    function updateHint() {
        byId('atlas-hint').textContent = mobile.matches ? '展开分类，选择知识点可定位到练习目录' : '选择编号，在目录中定位';
    }
    mobile.addEventListener('change', updateHint);
    updateHint();

    return function update(data) {
        loading = data.loading;
        byId('atlas-screen').setAttribute('aria-busy', String(loading));
        filters.inert = loading;
        topics = data.topics;
        lastTopic = loading ? null : data.lastTopic;
        groups = new Map();
        for (const topic of topics) {
            if (!groups.has(topic.group)) groups.set(topic.group, []);
            groups.get(topic.group).push(topic);
        }
        let index = 0;
        for (const items of groups.values()) {
            for (const topic of items) topic.number = String(++index).padStart(2, '0');
        }
        byId('finished').textContent = topics.filter(t => t.complete).length;
        byId('total').textContent = topics.length;
        byId('group-count').textContent = groups.size + ' 类';
        byId('question-count').textContent = topics.reduce((n, t) => n + t.total, 0);
        byId('correct-count').textContent = topics.reduce((n, t) => n + t.done, 0);
        byId('mistake-count').textContent = data.wrongCount + ' 道待复练';
        if (loading) byId('resume').removeAttribute('href');
        else byId('resume').href = '#' + data.resume.id;
        byId('resume-name').textContent = data.resume.title;
        byId('resume-label').textContent = data.resumeLabel;
        renderBands();
        renderNav();
        selectCategory(category);
        readTopic(topics.find(t => t.id === reading) || topics.find(t => t.id === lastTopic));
    };
}
