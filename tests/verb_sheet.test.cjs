// Run like map_atlas.test.cjs with Playwright on NODE_PATH.
const {test} = require('node:test');
const assert = require('node:assert/strict');
const path = require('node:path');
const {chromium} = require('playwright');

test('type, resume, grade a partial answer, correct only mistakes, then start a new day', async t => {
    const {paperFor, dateSeed} = await import('../static/verb_forms/practice.js');
    const start = dateSeed('2026-12-20');
    const paper = paperFor(start);
    const browser = await chromium.launch({executablePath: process.env.CHROME_PATH || undefined});
    t.after(() => browser.close());
    const page = await browser.newPage({viewport: {width: 390, height: 844}, timezoneId: 'America/Los_Angeles'});
    page.setDefaultTimeout(5000);
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    const root = 'http://practice.test/learningcenter';
    await page.route('**/*', route => {
        const url = new URL(route.request().url());
        if (!url.href.startsWith(root + '/')) return route.abort();
        const file = url.pathname.endsWith('/english/verb-forms') ? 'index.html' : path.basename(url.pathname);
        return route.fulfill({path: path.resolve(__dirname, '../static/verb_forms', file)});
    });
    await page.clock.setFixedTime(new Date('2026-12-20T15:59:59Z'));
    await page.goto(root + '/english/verb-forms');
    const fields = page.locator('input');
    const action = page.locator('#action');
    const progress = page.locator('#progress');
    const blanks = paper.flatMap(q => q.blanks);
    await fields.first().waitFor();
    assert.equal(await fields.count(), 12);
    assert.equal(await page.locator('#singles li').count(), 6);
    assert.equal(await page.locator('#contexts li').count(), 4);
    assert.equal(await page.locator('nav a').evaluate(a => a.href), root + '/english');
    assert.equal(await page.locator('.feedback').count(), 0);
    await action.click();
    assert.equal(await fields.first().evaluate(input => input === document.activeElement), true);
    await page.keyboard.type(blanks[0].answers[0].toUpperCase());
    await page.keyboard.press('Enter');
    assert.equal(await fields.nth(1).evaluate(input => input === document.activeElement), true);
    await page.reload();
    assert.equal(await fields.first().inputValue(), blanks[0].answers[0].toUpperCase());
    for (let i = 1; i < blanks.length; i++) {
        await fields.nth(i).fill(i === 9 ? 'wrong' : blanks[i].answers[0]);
    }
    assert.equal(await progress.textContent(), '已填 10 / 10 题');
    await fields.last().press('Enter');
    assert.equal(await progress.textContent(), '答对 9 / 10 题');
    assert.equal(await page.locator('input.wrong').count(), 1);
    assert.match(await page.locator('.feedback.error').innerText(), new RegExp(blanks[9].answers[0]));
    await page.reload();
    await action.click();
    assert.equal(await page.locator('input:not([readonly])').count(), 1);
    assert.equal(await fields.nth(9).inputValue(), '');
    await fields.nth(9).fill(' ' + blanks[9].answers[0] + ' ');
    await action.click();
    assert.equal(await progress.textContent(), '答对 10 / 10 题');
    assert.match(await page.locator('#message').textContent(), /首次答对 9 题/);
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    const next = page.getByRole('button', {name: '再练一组'});
    await next.click();
    assert.equal(await page.locator('#round').textContent(), '第 2 组');
    assert.equal(await progress.textContent(), '已填 0 / 10 题');
    assert.equal(await page.locator('.feedback, input[readonly]').count(), 0);
    assert.equal(await next.count(), 0);
    await page.reload();
    assert.deepEqual(await fields.evaluateAll(els => els.map(el => el.name)),
        paperFor(start + 1).flatMap(q => q.blanks.map(b => b.base)));
    for (const field of await fields.all()) await field.fill('wrong');
    await action.click();
    assert.equal(await action.textContent(), '订正错题');
    assert.equal(await progress.textContent(), '答对 0 / 10 题');
    await next.click();
    await fields.first().fill('draft');
    await page.reload();
    assert.equal(await page.locator('#round').textContent(), '第 3 组');
    assert.equal(await fields.first().inputValue(), 'draft');
    assert.deepEqual(await fields.evaluateAll(els => els.map(el => el.name)),
        paperFor(start + 2).flatMap(q => q.blanks.map(b => b.base)));
    await page.clock.setFixedTime(new Date('2026-12-20T16:00:00Z'));
    await page.reload();
    await fields.first().waitFor();
    assert.equal(await progress.textContent(), '已填 0 / 10 题');
    assert.equal(await fields.first().inputValue(), '');
    assert.equal(await page.locator('#round').textContent(), '第 1 组');
    assert.deepEqual(await fields.evaluateAll(els => els.map(el => el.name)),
        paperFor(start + 3).flatMap(q => q.blanks.map(b => b.base)));
    assert.deepEqual(errors, []);
});

test('a completed v1 daily sheet can immediately start another round without losing the old score', async t => {
    const {paperFor, dateSeed} = await import('../static/verb_forms/practice.js');
    const day = '2026-12-20';
    const paper = paperFor(dateSeed(day));
    const answers = Object.fromEntries(paper.flatMap(q => q.blanks.map(b => [b.base, b.answers[0]])));
    const browser = await chromium.launch({executablePath: process.env.CHROME_PATH || undefined});
    t.after(() => browser.close());
    const page = await browser.newPage();
    page.setDefaultTimeout(5000);
    await page.route('http://practice.test/**', route => {
        const file = path.basename(new URL(route.request().url()).pathname);
        return route.fulfill({path: path.resolve(__dirname, '../static/verb_forms', file)});
    });
    await page.clock.setFixedTime(new Date('2026-12-20T02:00:00Z'));
    await page.addInitScript(saved => localStorage.setItem('english.verb-forms.v1', JSON.stringify(saved)),
        {day, firstScore: 8, submitted: true, fixed: [], answers});
    await page.goto('http://practice.test/english/index.html');
    assert.equal(await page.locator('#progress').textContent(), '答对 10 / 10 题');
    assert.match(await page.locator('#message').textContent(), /首次答对 8 题/);
    await page.locator('#next-round').click();
    await page.reload();
    assert.equal(await page.locator('#round').textContent(), '第 2 组');
    assert.equal(await page.locator('#progress').textContent(), '已填 0 / 10 题');
    assert.equal(await page.locator('input[readonly], .feedback').count(), 0);
    assert.equal(await page.locator('input').count(), 12);
});
