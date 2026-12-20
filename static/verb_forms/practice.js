import {verbs, pairs} from './bank.js';

const byBase = new Map(verbs.map(row => [row[0], row]));
const calendar = new Intl.DateTimeFormat('sv-SE', {timeZone: 'Asia/Shanghai'});

export function practiceDate(now = new Date()) {
    return calendar.format(now);
}

function blank(base, form) {
    // The plural seats in A take "were", the singular I in C takes "was".
    const answers = form === 'was' || form === 'were'
        ? form : byBase.get(base)[form === 'pp' ? 2 : 1];
    return {base, form: form === 'pp' ? '过去分词' : '过去式', answers: answers.split('/')};
}

function single(base, column) {
    const form = column === 3 ? (base === 'be' ? 'were' : 'past') : 'pp';
    return {text: byBase.get(base)[column], blanks: [blank(base, form)]};
}

function double(sentence) {
    const blanks = [];
    const text = sentence.replace(/\{([a-z]+):(past|pp|was)\}/g, (_, base, form) => {
        blanks.push(blank(base, form));
        return '_';
    });
    return {text, blanks};
}

// The original date seed keeps existing worksheets and saved answers intact.
export function dateSeed(date) {
    return Date.parse(date) / 86400000;
}

export function paperFor(sequence) {
    const a = [], c = [];
    // Walk six pairs per round. 23 and 65 are coprime, so the next 65 pairs
    // cover the entire bank once. 65 mod 6 = 5 moves each pair one slot on
    // its next visit, alternating between the two parts.
    for (let slot = 0; slot < 6; slot++) {
        const position = sequence * 6 + slot;
        const pair = double(pairs[position * 23 % pairs.length]);
        const [left, right] = pair.blanks.map(b => b.base);
        if (slot % 2 === 0) {
            // Swap past and participle on each return to Part A.
            const swap = Math.floor(position / (2 * pairs.length)) % 2;
            a.push(single(left, 3 + swap), single(right, 4 - swap));
        } else if (slot === 3) {
            c.unshift(single(left, 5), single(right, 5));
        } else {
            c.push(pair);
        }
    }
    // Mix the forms without changing the current paper on reload.
    let seed = sequence;
    for (let i = a.length - 1; i > 0; i--) {
        seed = (seed * 16807) % 2147483647;
        const j = seed % (i + 1);
        [a[i], a[j]] = [a[j], a[i]];
    }
    return [...a, ...c];
}

export function correct(blank, value) {
    return blank.answers.includes(value.trim().toLowerCase());
}

export function score(paper, answers) {
    return paper.filter(q => q.blanks.every(b => correct(b, answers[b.base] || ''))).length;
}
