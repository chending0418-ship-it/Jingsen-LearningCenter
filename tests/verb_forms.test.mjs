import test from 'node:test';
import assert from 'node:assert/strict';
import {verbs, pairs} from '../static/verb_forms/bank.js';
import {correct, dateSeed, paperFor, practiceDate, score} from '../static/verb_forms/practice.js';

const start = dateSeed('2026-12-20');
const bases = paper => paper.flatMap(q => q.blanks.map(b => b.base));

test('photo bank has 130 unique verbs, complete prompts and a pair for each verb', () => {
    const names = verbs.map(row => row[0]);
    assert.equal(new Set(names).size, 130);
    assert.equal(verbs.length, 130);
    for (const [base, past, pp, ...sentences] of verbs) {
        for (const form of [base, past, pp]) assert.match(form, /^[a-z]+(\/[a-z]+)*$/);
        assert.equal(sentences.length, 3);
        for (const s of sentences) assert.equal(s.split('_').length, 2);
    }
    assert.equal(pairs.length, 65);
    const paired = pairs.flatMap(s => [...s.matchAll(/\{(\w+):(?:past|was|pp)\}/g)].map(m => m[1]));
    assert.deepEqual(paired.sort(), names.sort());
});

test('Shanghai midnight changes the paper, independent of device timezone', () => {
    assert.equal(practiceDate(new Date('2026-12-31T15:59:59.999Z')), '2026-12-31');
    assert.equal(practiceDate(new Date('2026-12-31T16:00:00.000Z')), '2027-01-01');
    assert.deepEqual(paperFor(start), paperFor(start));
});

test('all rotations give 6 A + 4 C, ten rounds without repeats, full coverage in eleven', () => {
    const recent = [], recentTexts = [], recentAnswers = [], sentences = new Set();
    for (let i = 0; i < 260; i++) {
        const paper = paperFor(start + i);
        assert.deepEqual(paper.map(q => q.blanks.length), [1,1,1,1,1,1,1,1,2,2]);
        assert.equal(paper.slice(0, 6).filter(q => q.blanks[0].form === '过去式').length, 3);
        for (const q of paper) {
            assert.equal(q.text.split('_').length, q.blanks.length + 1);
            assert.doesNotMatch(q.text, /[{}]/);
            sentences.add(q.text);
        }
        const names = bases(paper);
        recent.push(names);
        recentTexts.push(paper.map(q => q.text));
        recentAnswers.push(paper.flatMap(q => q.blanks.flatMap(b => b.answers)));
        if (recent.length === 11) {
            assert.equal(new Set(recent.flat()).size, 130);
            recent.shift();
            recentTexts.shift();
            recentAnswers.shift();
        }
        assert.equal(new Set(recent.flat()).size, 12 * recent.length);
        assert.equal(new Set(recentTexts.flat()).size, 10 * recent.length);
        assert.equal(new Set(recentAnswers.flat()).size, recentAnswers.flat().length);
    }
    assert.equal(sentences.size, 130 * 3 + 65);
});

test('accept listed alternatives, enforce subject agreement and grade both blanks', () => {
    const papers = Array.from({length: 130}, (_, i) => paperFor(start + i));
    const blanks = papers.flat(2).flatMap(q => q.blanks);
    const find = (base, form) => blanks.find(b => b.base === base && b.form === form);
    const dive = find('dive', '过去式');
    assert.ok(correct(dive, '  DOVE '));
    assert.ok(correct(dive, 'dived'));
    assert.ok(!correct(find('dive', '过去分词'), 'dove'));
    assert.ok(correct(find('prove', '过去分词'), 'proved'));
    assert.ok(correct(find('prove', '过去分词'), 'proven'));
    assert.ok(!correct(find('lie', '过去式'), 'lied'));
    assert.ok(!correct(find('lay', '过去式'), 'lay'));
    const be = blanks.filter(b => b.base === 'be' && b.form === '过去式');
    assert.ok(be.some(b => correct(b, 'was') && !correct(b, 'were')));
    assert.ok(be.some(b => correct(b, 'were') && !correct(b, 'was')));
    for (const paper of papers) {
        const answers = Object.fromEntries(paper.flatMap(q => q.blanks.map(b => [b.base, b.answers[0]])));
        assert.equal(score(paper, answers), 10);
        answers[paper[9].blanks[1].base] = ' ';
        assert.equal(score(paper, answers), 9);
        answers[paper[9].blanks[0].base] = 'wrong';
        assert.equal(score(paper, answers), 9);
    }
});
