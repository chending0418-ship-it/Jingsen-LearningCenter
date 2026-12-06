import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import test from 'node:test';
import {drawPaper, PAPER_SIZE, POINTS} from '../static/map_sprint/paper.js';
import {responseIsCorrect} from '../static/map_sprint/question.js';

const {questions} = JSON.parse(readFileSync(new URL('../static/map_sprint/bank.json', import.meta.url)));
const byId = new Map(questions.map(q => [q.id, q]));
function topicCounts(items) {
    const counts = new Map();
    for (const q of items) counts.set(q.topic, (counts.get(q.topic) || 0) + 1);
    return counts;
}

test('each paper respects topic quotas and every topic receives its exact long-run share', () => {
    const total = questions.length;
    const topics = topicCounts(questions);
    const sum = new Map();
    // Hold the shuffle order fixed and exhaust all possible rounding offsets.
    for (let offset = 0; offset < total; offset++) {
        let first = true;
        const ids = drawPaper(questions, () => {
            if (!first) return 0.42;
            first = false;
            return (offset + 0.5) / total;
        });
        assert.equal(ids.length, 25);
        assert.equal(new Set(ids).size, 25);
        const counts = topicCounts(ids.map(id => byId.get(id)));
        for (const [topic, size] of topics) {
            const count = counts.get(topic) || 0;
            const expected = PAPER_SIZE * size / total;
            assert.ok(count === Math.floor(expected) || count === Math.ceil(expected));
            sum.set(topic, (sum.get(topic) || 0) + count);
        }
    }
    for (const [topic, size] of topics) assert.equal(sum.get(topic), PAPER_SIZE * size);
});

test('draws support a 25-question bank and vary the picked questions and order', () => {
    assert.throws(() => drawPaper(questions.slice(0, 24)));
    const small = questions.slice(0, 25);
    assert.deepEqual(new Set(drawPaper(small)), new Set(small.map(q => q.id)));
    const first = drawPaper(questions, () => 0.1);
    const second = drawPaper(questions, () => 0.9);
    assert.notDeepEqual(new Set(first), new Set(second));
});

test('every field must be correct to earn the ten points for one question', () => {
    assert.equal(POINTS, 10);
    assert.equal(POINTS * PAPER_SIZE, 250);
    assert.equal(responseIsCorrect({text: 'Monday'}, ' MONDAY '), true);
    const multi = {answer: [1, 3]};
    assert.equal(responseIsCorrect(multi, [1]), false);
    assert.equal(responseIsCorrect(multi, [1, 2]), false);
    assert.equal(responseIsCorrect(multi, [1, 3]), true);
    assert.equal(responseIsCorrect(multi, undefined), false);
    const alternative = byId.get('p2-07').fields[0];
    assert.equal(responseIsCorrect(alternative, [1]), true);
    assert.equal(responseIsCorrect(alternative, [2]), true);
});
