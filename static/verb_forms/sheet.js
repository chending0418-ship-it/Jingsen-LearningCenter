import {practiceDate, dailyPaper, correct, score} from './practice.js';

const get = id => document.getElementById(id);
const day = practiceDate();
const paper = dailyPaper(day);
const storageKey = 'english.verb-forms.v1';
const date = get('date');
date.dateTime = day;
date.textContent = day.replaceAll('-', ' / ');

function load() {
    try {
        const saved = JSON.parse(localStorage.getItem(storageKey));
        if (saved?.day === day && saved.answers && Array.isArray(saved.fixed)
            && paper.every(q => q.blanks.every(b => typeof saved.answers[b.base] === 'string'))) {
            return saved;
        }
    } catch {
        get('storage-warning').hidden = false;
    }
    return {
        day, firstScore: null, submitted: false, fixed: [],
        answers: Object.fromEntries(paper.flatMap(q => q.blanks.map(b => [b.base, ''])))
    };
}

const state = load();
const form = get('practice');
const action = get('action');
const message = get('message');
const inputs = new Map();

function save() {
    try {
        // An older sheet left open overnight must not replace today's work.
        if (practiceDate() === day) localStorage.setItem(storageKey, JSON.stringify(state));
    } catch {
        get('storage-warning').hidden = false;
    }
}

function updateDay() {
    get('new-day').hidden = practiceDate() === day;
}
window.addEventListener('pageshow', updateDay);
document.addEventListener('visibilitychange', updateDay);
setInterval(updateDay, 60000);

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
    action.textContent = state.submitted ? (errors ? '订正错题' : '返回 English')
        : editing ? '检查订正' : '提交批改';
    message.textContent = state.submitted
        ? (errors ? '还有 ' + errors + ' 题需要订正。' : '今天的练习已完成。')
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
    save();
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

form.addEventListener('submit', event => {
    event.preventDefault();
    if (state.submitted) {
        if (score(paper, state.answers) === paper.length) {
            location.href = '../english';
            return;
        }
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
        state.firstScore ??= score(paper, state.answers);
        state.submitted = true;
    }
    save();
    render();
    if (!state.submitted) focusField(editable()[0]);
    else if (form.querySelector('.wrong')) focusField(form.querySelector('.wrong'));
    else window.scrollTo(0, 0);
});

for (const _ of paper) get('meter').append(document.createElement('span'));
render();
