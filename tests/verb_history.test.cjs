// Run with Playwright on NODE_PATH, as for verb_sheet.test.cjs.
const {test, before, after} = require('node:test');
const assert = require('node:assert/strict');
const path = require('node:path');
const {chromium} = require('playwright');

const root = 'http://practice.test';
const url = root + '/admin/learningcenter/verb-forms';
let browser;
before(async () => {
    browser = await chromium.launch({executablePath: process.env.CHROME_PATH || undefined});
});
after(async () => browser?.close());

async function open(t, respond) {
    const page = await browser.newPage({viewport: {width: 1200, height: 800}, timezoneId: 'UTC'});
    page.setDefaultTimeout(4000);
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    t.after(async () => {
        await page.close();
        assert.deepEqual(errors, []);
    });
    await page.route('**/*', route => {
        const req = route.request();
        if (req.url() === root + '/api/admin/verb-forms/mistakes') {
            assert.equal(req.method(), 'GET');
            return respond(route);
        }
        const files = {
            [url]: 'admin_verb_forms.html',
            [root + '/static/admin_learning_theme.css']: 'admin_learning_theme.css'
        };
        if (!files[req.url()]) return route.abort();
        return route.fulfill({path: path.resolve(__dirname, '../static', files[req.url()])});
    });
    await page.goto(url);
    return page;
}

test('group by verb and form, retain original answer pairs and each correction', async t => {
    const record = {
        sequence: 1, base: 'be', form: '过去式', first_answer: 'were', answers: ['was'],
        first_at: '2026-12-21T12:30:00Z', corrected_at: '2026-12-21T12:31:00Z'
    };
    const mistakes = [
        {...record, sequence: 3, form: '过去分词', first_answer: '<img src=x onerror=alert(1)>',
            answers: ['been'], first_at: '2026-12-23T12:10:00Z', corrected_at: null},
        {...record, sequence: 2, first_answer: 'was', answers: ['were'],
            first_at: '2026-12-22T12:10:00Z', corrected_at: null},
        record
    ];
    const page = await open(t, route => route.fulfill({json: {mistakes}}));
    const rows = page.locator('details');
    await rows.first().waitFor();
    assert.equal(await rows.count(), 2);
    assert.match(await page.locator('#totals').innerText(), /1 个动词 · 出错 3 次 · 2 次未订正/);
    assert.equal(await page.locator('img').count(), 0);
    assert.equal(await rows.first().locator('summary bdi').first().innerText(), mistakes[0].first_answer);
    await page.locator('#sort').selectOption('count');
    const first = rows.first();
    const summary = first.locator('summary');
    assert.deepEqual(await summary.locator('bdi').allTextContents(), ['were', 'was']);
    assert.match(await summary.innerText(), /2026-12-22 20:10/);
    assert.match(await summary.innerText(), /1 次未订正/);
    await summary.click();
    const items = first.locator('li');
    assert.deepEqual(await items.first().locator('bdi').allTextContents(), ['was', 'were']);
    assert.match(await items.last().innerText(), /2026-12-21 20:31 已订正/);
    await page.setViewportSize({width: 320, height: 720});
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    await page.locator('#form').selectOption('过去分词');
    assert.equal(await rows.count(), 1);
    assert.match(await rows.first().innerText(), /过去分词/);
});

test('retry errors, show empty states and refresh after a correction', async t => {
    const wrong = {sequence: 1, base: 'fall', form: '过去式', first_answer: 'falled',
        answers: ['fell'], first_at: '2026-12-22T12:35:00Z', corrected_at: null};
    const replies = [{status: 503}, {json: {mistakes: []}}, {json: {mistakes: [wrong]}},
        {json: {mistakes: [{...wrong, corrected_at: '2026-12-22T12:36:00Z'}]}}];
    const page = await open(t, route => route.fulfill(replies.shift()));
    await page.getByRole('button', {name: '重新加载'}).click();
    await page.getByText('还没有错题记录。').waitFor();
    await page.locator('#refresh').click();
    await page.locator('summary .pending').waitFor();
    await page.locator('#form').selectOption('过去分词');
    await page.getByText('这个词形还没有错题。').waitFor();
    await page.locator('#form').selectOption('');
    await page.locator('#refresh').click();
    await page.locator('summary .corrected').waitFor();
    assert.deepEqual(await page.locator('summary bdi').allTextContents(), ['falled', 'fell']);
});
