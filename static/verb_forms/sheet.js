import {recordMistakes, retrySave} from './mistakes.js?v=server1';
import {practiceDate, paperFor, correct, score} from './practice.js?v=3';

const get = id => document.getElementById(id);
const date = get('date');
let state;
let paper;
let pending;
const form = get('practice');
const action = get('action');
const nextRound = get('next-round');
const message = get('message');
const inputs = new Map();

const footer = form.querySelector('footer');

function showLoading() {
    get('paper').hidden = true;
    footer.hidden = true;
    get('loading').hidden = false;
    get('retry').hidden = true;
    get('load-status').textContent = '正在出题…';
}

async function startRound() {
    if (pending || state?.unsaved) return;
    const controller = new AbortController();
    pending = controller;
    const timeout = setTimeout(() => controller.abort(), 10000);
    if (!state) showLoading();
    action.disabled = nextRound.disabled = true;
    nextRound.textContent = '正在出题…';
    try {
        const response = await fetch('../api/english/verb-forms/next', {
            method: 'POST', cache: 'no-store', signal: controller.signal,
        });
        if (!response.ok) throw new Error('Round unavailable');
        const {sequence} = await response.json();
        const token = response.headers.get('X-Verb-Sheet');
        if (pending !== controller) return;
        if (!token || !Number.isSafeInteger(sequence) || sequence < 1) throw new Error('Invalid round');
        const continuing = Boolean(state);
        paper = paperFor(sequence);
        nextRound.dataset.sequence = String(sequence);
        get('sync-error').hidden = true;
        state = {
            sequence, token,
            firstScore: null, submitted: false, fixed: [],
            answers: Object.fromEntries(paper.flatMap(q => q.blanks.map(b => [b.base, ''])))
        };
        date.dateTime = practiceDate();
        date.textContent = date.dateTime.replaceAll('-', ' / ');
        get('loading').hidden = true;
        get('paper').hidden = footer.hidden = false;
        message.classList.remove('error');
        render();
        window.scrollTo(0, 0);
        if (continuing) editable()[0].focus({preventScroll: true});
    } catch {
        if (pending !== controller) return;
        if (state) {
            message.classList.add('error');
            message.textContent = '未能获取新题，请再试一次。';
        } else {
            get('load-status').textContent = '未能获取新题，请检查网络后重试。';
            get('retry').hidden = false;
        }
    } finally {
        clearTimeout(timeout);
        if (pending === controller) {
            pending = null;
            action.disabled = nextRound.disabled = false;
            nextRound.textContent = '再练一组';
        }
    }
}

function field(b, number, index) {
    const label = document.createElement('label');
    const input = document.createElement('input');
    input.type = 'text';
    input.maxLength = 32;
    input.name = b.base;
    input.autocomplete = 'off';
    input.autocapitalize = 'none';
    input.setAttribute('autocorrect', 'off');
    input.spellcheck = false;
    input.setAttribute('aria-label', '第 ' + number + ' 题第 ' + (index + 1) + ' 空，' + b.base);
    input.value = state.answers[b.base];
    input.readOnly = state.submitted || state.fixed.includes(b.base);
    if (input.readOnly) {
        const ok = correct(b, input.value);
        input.className = ok ? 'right' : 'wrong';
        input.setAttribute('aria-invalid', String(!ok));
        if (!ok) input.setAttribute('aria-describedby', 'feedback-' + number);
    }
    label.append(input, ' (' + b.base + ')');
    inputs.set(b.base, input);
    return label;
}

function row(q, i) {
    const li = document.createElement('li');
    const number = document.createElement('span');
    number.className = 'number';
    number.textContent = String(i + 1).padStart(2, '0');
    const sentence = document.createElement('div');
    sentence.lang = 'en';
    sentence.className = 'sentence';
    q.text.split('_').forEach((part, j) => {
        if (j) sentence.append(field(q.blanks[j - 1], i + 1, j - 1));
        sentence.append(part);
    });
    if (state.submitted) {
        const wrong = q.blanks.filter(b => !correct(b, state.answers[b.base]));
        const feedback = document.createElement('p');
        feedback.id = 'feedback-' + (i + 1);
        feedback.lang = 'zh-CN';
        feedback.className = wrong.length ? 'feedback error' : 'feedback';
        feedback.textContent = wrong.length
            ? '✗  ' + wrong.map(b => b.base + ' 的' + b.form + '是 ' + b.answers.join(' 或 ')).join('，')
            : '✓  正确';
        sentence.append(feedback);
    }
    li.append(number, sentence);
    return li;
}

function progress() {
    const marked = state.submitted;
    const complete = paper.map(q => q.blanks.every(b => marked
        ? correct(b, state.answers[b.base]) : state.answers[b.base].trim() !== ''));
    const count = complete.filter(Boolean).length;
    const label = (marked ? '答对 ' : '已填 ') + count + ' / 10 题';
    if (get('progress').textContent !== label) get('progress').textContent = label;
    [...get('meter').children].forEach((segment, i) => {
        segment.className = complete[i] ? 'full' : marked ? 'missed' : '';
    });
}

function render() {
    inputs.clear();
    const rows = paper.map(row);
    get('singles').replaceChildren(...rows.slice(0, 6));
    get('contexts').replaceChildren(...rows.slice(6));
    const errors = paper.length - score(paper, state.answers);
    const editing = state.firstScore !== null && !state.submitted;
    form.classList.toggle('marked', state.submitted);
    form.classList.toggle('needs-correction', state.submitted && errors > 0);
    nextRound.hidden = !state.submitted;
    action.hidden = state.submitted && !errors;
    action.textContent = state.submitted ? '订正错题'
        : editing ? '检查订正' : '提交批改';
    message.textContent = state.submitted
        ? (errors ? '还有 ' + errors + ' 题需要订正。' : '本组练习已完成。')
            + (state.firstScore !== 10 - errors ? '首次答对 ' + state.firstScore + ' 题。' : '')
        : editing ? '只需重填答错的空格。' : '';
    progress();
}

function focusField(input) {
    input.focus({preventScroll: true});
    input.scrollIntoView({block: 'center'});
}

function editable() {
    return [...inputs.values()].filter(input => !input.readOnly);
}

form.addEventListener('input', event => {
    const input = event.target;
    state.answers[input.name] = input.value;
    if (message.classList.contains('error')) {
        message.textContent = '';
        message.classList.remove('error');
    }
    progress();
});

form.addEventListener('keydown', event => {
    if (event.key !== 'Enter' || event.isComposing || event.target.tagName !== 'INPUT') return;
    event.preventDefault();
    if (event.target.readOnly) return;
    const fields = editable();
    const next = fields[fields.indexOf(event.target) + 1];
    if (next) focusField(next);
    else form.requestSubmit();
});

nextRound.addEventListener('click', startRound);
get('retry').addEventListener('click', startRound);

form.addEventListener('submit', event => {
    event.preventDefault();
    if (pending || !state) return;
    message.classList.remove('error');
    if (state.submitted) {
        if (score(paper, state.answers) === paper.length) return;
        state.fixed = [];
        for (const {blanks} of paper) {
            for (const b of blanks) {
                if (correct(b, state.answers[b.base])) state.fixed.push(b.base);
                else state.answers[b.base] = '';
            }
        }
        state.submitted = false;
    } else {
        const empty = editable().find(input => !input.value.trim());
        if (empty) {
            message.classList.add('error');
            message.textContent = '还有空格没填，请先补全。';
            focusField(empty);
            return;
        }
        recordMistakes(state, paper, correct);
        state.firstScore ??= score(paper, state.answers);
        state.submitted = true;
    }
    render();
    if (!state.submitted) focusField(editable()[0]);
    else if (form.querySelector('.wrong')) focusField(form.querySelector('.wrong'));
    else window.scrollTo(0, 0);
});

// A restored history entry must not show the previous worksheet or its answers.
window.addEventListener('pagehide', () => {
    pending?.abort();
    pending = null;
    state = null;
    showLoading();
});
window.addEventListener('pageshow', event => {
    if (event.persisted) startRound();
});

for (let i = 0; i < 10; i++) get('meter').append(document.createElement('span'));
get('sync-retry').addEventListener('click', () => retrySave(state));
window.addEventListener('online', () => retrySave(state));
startRound();
