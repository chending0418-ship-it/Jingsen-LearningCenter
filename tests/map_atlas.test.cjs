// Serve the real page and assets in a browser with isolated, synthetic progress.
const {test, before, after} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {chromium} = require('playwright');

const assets = path.resolve(__dirname, '../static/map_sprint');
const bank = JSON.parse(fs.readFileSync(path.join(assets, 'bank.json')));
const base = 'http://map.test/learningcenter/english/map-sprint';
let browser;

before(async () => {
    browser = await chromium.launch({executablePath: process.env.CHROME_PATH || undefined});
});
after(async () => { await browser?.close(); });

async function open(page, progress, hold, serveBank) {
    await page.route('**/*', async route => {
        const url = new URL(route.request().url());
        if (url.origin !== 'http://map.test') return route.abort();
        if (url.pathname.endsWith('/progress')) {
            if (hold) await hold;
            return route.fulfill({status: progress ? 200 : 401, json: progress || {}});
        }
        if (url.pathname.endsWith('/rounds')) return route.fulfill({json: {rounds: {}}});
        if (url.pathname.endsWith('/catalog')) return route.fulfill({json:{
            topics:bank.topics, version:'v1',
            questions:bank.questions.map(({id,topic,alsoFrom}) => ({id,topic,alsoFrom})),
        }});
        if (url.pathname.includes('/bank/') || url.pathname.endsWith('/bank.json')) {
            if (serveBank) return serveBank(route, url);
            if (url.pathname.includes('/bank/')) {
                const id = url.pathname.split('/').pop();
                return route.fulfill({json:bank.questions.filter(q => q.topic === id)});
            }
        }
        if (url.pathname.endsWith('/map-sprint')) return route.fulfill({path: path.join(assets, 'index.html')});
        if (url.pathname.endsWith('/learning_front_theme.css')) {
            return route.fulfill({path: path.join(assets, '../learning_front_theme.css')});
        }
        return route.fulfill({path: path.join(assets, path.basename(url.pathname))});
    });
    await page.goto(base);
    await page.locator(hold ? '.topic-row' : '.topic-row[href]').first().waitFor();
}

test('目录按曾答对统计完成，错题按最近作答统计，定位和筛选不会改写进度', async () => {
    const page = await browser.newPage();
    try {
        const topic = bank.topics[0];
        const questions = bank.questions.filter(q => q.topic === topic.id);
        const wrong = questions[0];
        const time = Date.now();
        const partial = bank.topics[1];
        const state = {
            records: Object.fromEntries(questions.map(q => [q.id, 'correct'])),
            reviews: {[wrong.id]: {wrong: true, at: time}},
            lastTopic: {id: partial.id, at: time}, rounds: {}
        };
        const writes = [];
        page.on('request', r => { if (r.method() === 'POST') writes.push(r.url()); });
        await open(page, state);
        assert.equal(await page.locator('#finished').innerText(), '1');
        assert.equal(await page.locator('#correct-count').innerText(), String(questions.length));
        assert.equal(await page.locator('#mistake-count').innerText(), '1 道待复练');
        assert.equal(await page.locator('#resume').getAttribute('href'), '#' + partial.id);
        await page.getByRole('button', {name: '已完成', exact: true}).click();
        assert.equal(await page.locator('.topic-row').count(), 1);
        await page.locator('[data-locate="' + partial.id + '"]').click();
        const row = page.locator('.topic-row.located');
        assert.equal(await row.getAttribute('href'), '#' + partial.id);
        assert.equal(await row.evaluate(a => a === document.activeElement), true);
        assert.deepEqual(writes, []);
        await row.click();
        await page.getByRole('heading', {name: partial.title, exact: true}).waitFor();
        await page.getByRole('link', {name: '← 返回考点目录'}).click();
        await page.locator('a[href="#mistakes"].act').click();
        await page.locator('[data-question="' + wrong.id + '"]').waitFor();
    } finally { await page.close(); }
});

test('手机可展开分类、选择考点和筛查空目录，访客可找到家庭同步', async () => {
    const page = await browser.newPage({viewport: {width: 375, height: 812}, isMobile: true, hasTouch: true});
    try {
        await open(page, null);
        assert.equal(await page.locator('#finished').innerText(), '0');
        assert.equal(await page.locator('#resume-label').innerText(), '开始练习');
        await page.locator('.mobile-summary').first().tap();
        assert.equal(await page.locator('.mobile-summary').first().getAttribute('aria-expanded'), 'true');
        await page.locator('.band.open .cell').first().tap();
        assert.equal(await page.locator('.topic-row.located').getAttribute('href'), '#' + bank.topics[0].id);
        await page.locator('#group-select').selectOption(bank.topics.at(-1).group);
        await page.getByRole('button', {name: '已完成', exact: true}).tap();
        await page.getByText('此范围内还没有已完成的知识点。').waitFor();
        await page.locator('.sync-details summary').tap();
        await page.locator('#connect').tap();
        assert.equal(await page.locator('#family-password').isVisible(), true);
        assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
    } finally { await page.close(); }
});

test('慢同步时只先展示目录，确认进度后才允许练习', async () => {
    const page = await browser.newPage();
    let release;
    const hold = new Promise(resolve => { release = resolve; });
    try {
        const topic = bank.topics[0];
        const records = Object.fromEntries(bank.questions.filter(q => q.topic === topic.id).map(q => [q.id, 'correct']));
        await open(page, {records, reviews: {}, rounds: {}}, hold);
        assert.equal(await page.locator('#atlas-screen').getAttribute('aria-busy'), 'true');
        assert.equal(await page.locator('#resume').isVisible(), false);
        assert.equal(await page.locator('#resume').getAttribute('href'), null);
        assert.equal(await page.locator('.topic-row[href], .topic-row.done, .topic-row.pending').count(), 0);
        assert.equal(await page.locator('.topic-row .state').first().isVisible(), false);
        release();
        await page.locator('.topic-row[href]').first().waitFor();
        assert.equal(await page.locator('#atlas-screen').getAttribute('aria-busy'), 'false');
        assert.equal(await page.locator('#finished').innerText(), '1');
        assert.equal(await page.locator('#resume').isVisible(), true);
    } finally {
        release();
        await page.close();
    }
});

test('完整题库仍在下载时可做题，慢考点响应不会覆盖后选的考点', async t => {
    const page = await browser.newPage();
    t.after(() => page.close());
    let release, requested;
    const pending = new Promise(resolve => { release = resolve; });
    const started = new Promise(resolve => { requested = resolve; });
    const [first, second, third] = bank.topics;
    const calls = [];
    try {
        await open(page, null, null, async (route, url) => {
            const id = url.pathname.split('/').pop();
            if (id === 'bank.json') {
                await pending;
                return route.fulfill({json:bank});
            }
            assert.equal(url.searchParams.get('v'), 'v1');
            calls.push(id);
            if (id === second.id) { requested(); await pending; }
            return route.fulfill({json:bank.questions.filter(q => q.topic === id)});
        });
        await page.locator('#resume').click();
        const form = page.locator('#question form');
        await form.waitFor();
        assert.equal(await form.getAttribute('data-question'), bank.questions.find(q => q.topic === first.id).id);
        await page.locator('.archive summary').click();
        await page.locator('.archive article').first().waitFor({state:'attached'});
        assert.equal(await page.locator('.archive article').count(), bank.questions.filter(q => q.topic === first.id).length);
        await page.evaluate(id => location.hash = id, second.id);
        await started;
        await page.evaluate(id => location.hash = id, third.id);
        await page.locator('[data-question="' + bank.questions.find(q => q.topic === third.id).id + '"]').waitFor();
        release();
        await page.waitForLoadState('networkidle');
        assert.deepEqual(calls, [first.id, second.id, third.id]);
        assert.equal(await page.locator('.work h2').innerText(), third.title);
    } finally { release(); }
});

test('考点下载失败时可用原版完整题库，深链接题序保持一致', async t => {
    const page = await browser.newPage();
    t.after(() => page.close());
    const topic = bank.topics[1];
    await open(page, null, null, (route, url) => url.pathname.endsWith('/bank.json')
        ? route.fulfill({json:bank}) : route.fulfill({status:503}));
    await page.evaluate(id => location.hash = id, topic.id);
    await page.locator('#question form').waitFor();
    assert.equal(await page.locator('#question form').getAttribute('data-question'), bank.questions.find(q => q.topic === topic.id).id);
});

test('快速离开不启动整库下载，停留后仍能离线切换考点', async t => {
    const page = await browser.newPage();
    t.after(() => page.close());
    const requests = [];
    page.on('request', r => requests.push(new URL(r.url()).pathname));
    await page.clock.install();
    await open(page, null);
    await page.locator('#resume').click();
    await page.locator('#question form').waitFor();
    assert.equal(requests.filter(s => s.endsWith('/catalog')).length, 1);
    assert.equal(requests.filter(s => s.endsWith('/bank.json')).length, 0);
    const offlineCopy = page.waitForResponse(r => r.url().endsWith('/bank.json'));
    await page.clock.fastForward(2500);
    await (await offlineCopy).finished();
    await page.waitForLoadState('networkidle');
    await page.context().setOffline(true);
    await page.evaluate(id => location.hash = id, bank.topics[2].id);
    await page.locator('[data-question="' + bank.questions.find(q => q.topic === bank.topics[2].id).id + '"]').waitFor();
    assert.equal(requests.filter(s => s.includes('/bank/')).length, 1);
});

test('模拟卷首屏复用同一次题库请求，生成和刷新不改动题号与顺序', async t => {
    const page = await browser.newPage();
    t.after(() => page.close());
    let count = 0;
    await page.route('**/*', route => {
        const url = new URL(route.request().url());
        if (url.origin !== 'http://map.test') return route.abort();
        if (url.pathname.endsWith('/bank.json')) count++;
        const file = url.pathname.endsWith('/map-mock') ? 'mock.html'
            : url.pathname.endsWith('/learning_front_theme.css') ? '../learning_front_theme.css' : path.basename(url.pathname);
        return route.fulfill({path: path.join(assets, file)});
    });
    await page.goto(base.replace('map-sprint', 'map-mock'));
    await page.getByRole('button', {name:'生成模拟卷'}).click();
    assert.equal(await page.locator('#screen select option').count(), 25);
    assert.equal(count, 1);
    const ids = () => page.evaluate(() => JSON.parse(sessionStorage.getItem('jingsen.map-mock.v2')).ids);
    const first = await ids();
    await page.reload();
    await page.locator('#screen [data-question]').waitFor();
    assert.equal(count, 2);
    assert.deepEqual(await ids(), first);
});
