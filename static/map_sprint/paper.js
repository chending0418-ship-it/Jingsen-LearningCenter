export const PAPER_SIZE = 25;
export const POINTS = 10;

function shuffle(items, random) {
    const copy = [...items];
    for (let i = copy.length - 1; i > 0; i--) {
        const j = Math.floor(random() * (i + 1));
        [copy[i], copy[j]] = [copy[j], copy[i]];
    }
    return copy;
}

export function drawPaper(questions, random = Math.random) {
    const total = questions.length;
    if (total < PAPER_SIZE) throw new Error('题库不足 ' + PAPER_SIZE + ' 题');
    const buckets = new Map();
    for (const q of questions) {
        if (!buckets.has(q.topic)) buckets.set(q.topic, []);
        buckets.get(q.topic).push(q);
    }
    // A random initial remainder rounds each quota up with probability equal to
    // its fractional part. The remainders telescope to exactly PAPER_SIZE seats.
    let remainder = Math.floor(random() * total);
    const drawn = [];
    for (const bucket of shuffle(buckets.values(), random)) {
        const quota = PAPER_SIZE * bucket.length + remainder;
        const count = Math.floor(quota / total);
        remainder = quota % total;
        drawn.push(...shuffle(bucket, random).slice(0, count));
    }
    return shuffle(drawn, random).map(q => q.id);
}
