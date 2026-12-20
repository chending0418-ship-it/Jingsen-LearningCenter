// Run like map_atlas.test.cjs with Playwright on NODE_PATH.
const {test, before, after} = require('node:test');
const assert = require('node:assert/strict');
const path = require('node:path');
const {chromium} = require('playwright');

const root = 'http://practice.test/learningcenter';
const url = root + '/english/verb-forms';
let browser, paperFor;
before(async () => {
    ({paperFor} = await import('../static/verb_forms/practice.js'));
    browser = await chromium.launch({executablePath: process.env.CHROME_PATH || undefined});
});
after(async () => browser?.close());

async function device(t, draw) {
    const page = await browser.newPage({viewport: {width: 390, height: 844}});
    page.setDefaultTimeout(5000);
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    t.after(async () => {
        await page.close();
        assert.deepEqual(errors, []);
    });
    await page.route('**/*', route => {
        const request = route.request();
        if (request.url() === root + '/api/english/verb-forms/next') {
            assert.equal(request.method(), 'POST');
            assert.equal(request.postData(), null);
            return draw(route);
        }
        if (!request.url().startsWith(root + '/')) return route.abort();
        const file = request.url() === url ? 'index.html' : path.basename(new URL(request.url()).pathname);
        return route.fulfill({path: path.resolve(__dirname, '../static/verb_forms', file)});
    });
    return page;
}

async function assertFresh(page, sequence) {
    const names = paperFor(sequence).flatMap(q => q.blanks.map(b => b.base));
    await page.locator('#singles input').first().waitFor();
    const fields = page.locator('input');
    assert.deepEqual(await fields.evaluateAll(els => els.map(el => el.name)), names);
    assert.equal(await page.locator('#singles li').count(), 6);
    assert.equal(await page.locator('#contexts li').count(), 4);
    assert.equal(await page.locator('.feedback, input[readonly]').count(), 0);
    assert.equal(await page.locator('#progress').textContent(), '已填 0 / 10 题');
    assert.ok(await fields.evaluateAll(els => els.every(el => el.value === '')));
}

test('new devices, reload, navigation and history restoration never resume a local sheet', async t => {
    let sequence = 0;
    const draw = route => route.fulfill({json: {sequence: ++sequence}});
    const phone = await device(t, draw);
    const laptop = await device(t, draw);
    await phone.addInitScript(() => {
        if (location.origin !== 'http://practice.test') return;
        localStorage.setItem('english.verb-forms.v2', JSON.stringify({day: '2026-12-20', sequence: 47, round: 1}));
    });
    await phone.goto(url);
    await assertFresh(phone, 1);
    await phone.locator('input').first().fill('draft');
    await laptop.goto(url);
    await assertFresh(laptop, 2);
    assert.equal(await phone.locator('input').first().inputValue(), 'draft');
    await phone.reload();
    await assertFresh(phone, 3);
    await phone.goto('about:blank');
    await phone.goto(url);
    await assertFresh(phone, 4);
    await phone.evaluate(() => {
        window.dispatchEvent(new PageTransitionEvent('pagehide', {persisted: true}));
        window.dispatchEvent(new PageTransitionEvent('pageshow', {persisted: true}));
    });
    await assertFresh(phone, 5);
    assert.equal(sequence, 5);
});

test('grade, retry mistakes and advance with or without corrections', async t => {
    let sequence = 0;
    const page = await device(t, route => route.fulfill({json: {sequence: ++sequence}}));
    await page.goto(url);
    await assertFresh(page, 1);
    const fields = page.locator('input');
    const action = page.locator('#action');
    const next = page.getByRole('button', {name: '再练一组'});
    const progress = page.locator('#progress');
    const blanks = paperFor(1).flatMap(q => q.blanks);
    assert.equal(await page.locator('nav a').evaluate(a => a.href), root + '/english');
    await action.click();
    assert.equal(await fields.first().evaluate(input => input === document.activeElement), true);
    await page.keyboard.type(blanks[0].answers[0].toUpperCase());
    await page.keyboard.press('Enter');
    assert.equal(await fields.nth(1).evaluate(input => input === document.activeElement), true);
    for (let i = 1; i < blanks.length; i++) {
        await fields.nth(i).fill(i === 9 ? 'wrong' : blanks[i].answers[0]);
    }
    assert.equal(await progress.textContent(), '已填 10 / 10 题');
    await fields.last().press('Enter');
    assert.equal(await progress.textContent(), '答对 9 / 10 题');
    assert.equal(await page.locator('input.wrong').count(), 1);
    assert.match(await page.locator('.feedback.error').innerText(), new RegExp(blanks[9].answers[0]));
    await action.click();
    assert.equal(await page.locator('input:not([readonly])').count(), 1);
    assert.equal(await fields.nth(9).inputValue(), '');
    await fields.nth(9).fill(' ' + blanks[9].answers[0] + ' ');
    await action.click();
    assert.equal(await progress.textContent(), '答对 10 / 10 题');
    assert.match(await page.locator('#message').textContent(), /首次答对 9 题/);
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    assert.equal(sequence, 1);
    await next.click();
    await page.locator('#next-round').waitFor({state: 'hidden'});
    await assertFresh(page, 2);
    for (const field of await fields.all()) await field.fill('wrong');
    await action.click();
    assert.equal(await action.textContent(), '订正错题');
    assert.equal(await progress.textContent(), '答对 0 / 10 题');
    await next.click();
    await page.locator('#next-round').waitFor({state: 'hidden'});
    await assertFresh(page, 3);
});

test('failed requests offer retry, keep graded work and suppress duplicate draws', async t => {
    let calls = 0;
    const page = await device(t, async route => {
        calls++;
        if (calls === 1 || calls === 3) return route.fulfill({status: 503});
        return route.fulfill({json: {sequence: calls / 2}});
    });
    await page.goto(url);
    await page.locator('#retry').click();
    await assertFresh(page, 1);
    for (const field of await page.locator('input').all()) await field.fill('wrong');
    await page.locator('#action').click();
    await page.locator('#next-round').click();
    await page.locator('#message.error').waitFor();
    assert.equal(await page.locator('.feedback').count(), 10);
    await page.locator('#next-round').evaluate(el => { el.click(); el.click(); });
    await page.locator('#next-round').waitFor({state: 'hidden'});
    await assertFresh(page, 2);
    assert.equal(calls, 4);
});
