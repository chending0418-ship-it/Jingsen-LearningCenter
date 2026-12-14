const {test, before, after} = require('node:test');
const assert = require('node:assert/strict');
const path = require('node:path');
const {chromium} = require('playwright');

let browser;
before(async () => {
    browser = await chromium.launch({executablePath: process.env.CHROME_PATH || undefined});
});
after(async () => browser?.close());

const today = '2026-12-14';
const tasks = ['a', 'b'].map(id => ({id, title:id, planned_date:today, subject_id:'sub_math', version:1}));
function snapshot(done = []) {
    return {
        server_date: today,
        today_pending_tasks: tasks.filter(task => !done.includes(task.id)),
        today_completed_tasks: tasks.filter(task => done.includes(task.id)).map(task => ({
            ...task, completed_local_date:today, completed_at:today + 'T01:00:00Z',
        })),
        reward: {available_points:done.length, today_has_tasks:true, today_completed:done.length === 2},
    };
}

async function open(t, admin, handle) {
    const page = await browser.newPage({viewport:{width:390, height:844}});
    t.after(() => page.close());
    page.setDefaultTimeout(5000);
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    t.after(() => assert.deepEqual(errors, []));
    const url = 'http://todo.test' + (admin ? '/admin/learningcenter/todo' : '/learningcenter/todo');
    await page.route('**/*', route => {
        const request = route.request();
        if (request.url() === url) {
            return route.fulfill({path:path.join(__dirname, '../static', admin ? 'admin_todo.html' : 'todo.html')});
        }
        if (request.url() === 'http://todo.test/static/admin_learning_theme.css') {
            return route.fulfill({path:path.join(__dirname, '../static/admin_learning_theme.css')});
        }
        if (!request.url().startsWith('http://todo.test/')) return route.abort();
        return handle(route, request.url().split('/api/')[1]);
    });
    await page.goto(url);
    return page;
}

test('快速勾选、重复点击和撤销各按服务端结果更新，旧积分响应不会覆盖新值', async t => {
    const calls = [];
    let release;
    const hold = new Promise(resolve => { release = resolve; });
    const page = await open(t, false, async (route, api) => {
        calls.push(api);
        if (api === 'todo/today') return route.fulfill({json:snapshot()});
        if (api === 'todo/reward') {
            await hold;
            return route.fulfill({json:{available_points:99}});
        }
        const done = api.includes('/undo-completion') || api.includes('/a/') ? ['a'] : ['a', 'b'];
        return route.fulfill({json:snapshot(done)});
    });
    await page.waitForSelector('#pending-list button');
    await page.evaluate(() => {
        window.lateReward = refreshReward();
        const [a, b] = document.querySelectorAll('#pending-list button');
        a.click();
        a.click();
        b.click();
    });
    await page.waitForFunction(() => document.querySelectorAll('#completed-list button').length === 2);
    release();
    await page.evaluate(() => window.lateReward);
    assert.equal(await page.textContent('#reward-total'), '2');
    await page.click('#undo-button');
    await page.waitForSelector('#pending-list [data-task-id="b"]');
    assert.equal(await page.textContent('#reward-total'), '1');
    assert.deepEqual(calls.filter(call => call !== 'todo/reward'), [
        'todo/today', 'todo/tasks/a/complete?return_today=true', 'todo/tasks/b/complete?return_today=true',
        'todo/tasks/b/undo-completion?return_today=true',
    ]);
});

test('保存失败后重新读取服务器状态并允许重试', async t => {
    let writes = 0;
    const page = await open(t, false, (route, api) => {
        if (api === 'todo/today') return route.fulfill({json:snapshot()});
        if (++writes === 1) return route.fulfill({status:503});
        return route.fulfill({json:snapshot(['a'])});
    });
    const button = '#pending-list [data-task-id="a"] button';
    await page.click(button);
    await page.waitForSelector('#undo-toast.visible');
    assert.equal(await page.isEnabled(button), true);
    assert.equal(await page.textContent('#reward-total'), '0');
    await page.click(button);
    await page.waitForSelector('#completed-list [data-task-id="a"]');
    assert.equal(writes, 2);
});

test('家长端首屏一次请求，切换任务、日历和统计时复用数据', async t => {
    const calls = [];
    const page = await open(t, true, (route, api) => {
        calls.push(api);
        return route.fulfill({json:{
            server_date:today, tasks, subjects:[{id:'sub_math',name:'数学',color:'#123456',enabled:true}],
            comments:{week:'本周测试',month:''}, points:{available_points:3}, backups:[],
        }});
    });
    await page.waitForSelector('#overview-week button');
    assert.equal(await page.textContent('#metric-total'), '2');
    assert.equal(await page.locator('#month-grid button').count(), 0);
    for (const view of ['tasks','day','week','month','points','settings','subjects','stats']) {
        await page.evaluate(view => switchView(view), view);
    }
    assert.equal(await page.locator('#task-table-body tr').count(), 2);
    assert.equal(await page.locator('#month-grid button').count(), 42);
    assert.equal(await page.inputValue('#report-comment'), '本周测试');
    assert.equal(await page.textContent('#points-available'), '3');
    assert.deepEqual(calls, ['admin/todo/dashboard']);
});
