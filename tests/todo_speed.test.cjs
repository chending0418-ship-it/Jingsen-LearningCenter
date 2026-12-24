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

async function open(t, admin, handle, init) {
    const page = await browser.newPage({viewport:{width:390, height:844}});
    t.after(() => page.close());
    page.setDefaultTimeout(5000);
    if (init) await page.addInitScript(init);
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

test('孩子端在待办、逾期和已完成中显示原复习天数，普通任务不显示', async t => {
    const review = {...tasks[0], repeat:'memory_curve', memory_curve_day:22};
    const page = await open(t, false, route => route.fulfill({json:{
        ...snapshot(),
        today_pending_tasks:[review, tasks[1]],
        overdue_tasks:[{...review,id:'late',planned_date:'2026-12-13',memory_curve_day:7}],
        today_completed_tasks:[{...review,id:'done',completed_local_date:today,memory_curve_day:45}],
    }}));
    assert.equal(await page.textContent('#pending-list .curve-day'), '记忆曲线 · 第 22 天');
    assert.equal(await page.locator('[data-task-id="b"] .curve-day').count(), 0);
    assert.equal(await page.textContent('#overdue-list .curve-day'), '记忆曲线 · 第 7 天');
    assert.equal(await page.textContent('#overdue-list .overdue-badge'), '逾期 1 天');
    assert.equal(await page.textContent('#completed-list .curve-day'), '记忆曲线 · 第 45 天');
});

test('家长端概览、任务管理及日视图显示同一复习天数', async t => {
    const page = await open(t, true, route => route.fulfill({json:{
        server_date:today, subjects:[], comments:{}, points:{}, backups:[],
        tasks:[{...tasks[0], repeat:'memory_curve', memory_curve_day:45}, tasks[1]],
    }}));
    await page.waitForSelector('#overview-task-list .mini-task');
    assert.match(await page.innerText('#overview-task-list'), /记忆曲线 · 第 45 天/);
    await page.evaluate(() => switchView('tasks'));
    const mobileDay = page.locator('#row-a .task-curve-mobile');
    assert.equal(await mobileDay.innerText(), '记忆曲线 · 第 45 天');
    const {x, width} = await mobileDay.boundingBox();
    assert.ok(x >= 0 && x + width <= page.viewportSize().width);
    await page.setViewportSize({width:1440,height:900});
    assert.equal(await mobileDay.isVisible(), false);
    assert.equal(await page.textContent('#row-a td:nth-child(4)'), '记忆曲线 · 第 45 天');
    assert.equal(await page.textContent('#row-b td:nth-child(4)'), '单次');
    await page.evaluate(() => switchView('day'));
    assert.match(await page.innerText('#day-task-list'), /记忆曲线 · 第 45 天/);
    assert.match(await page.textContent('#memory-curve-hint'), /1、2、4、7、15、22、30、45 天/);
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

function streamOverview() {
    // Hold back the full snapshot and split a Chinese character across chunks.
    const fetchOriginal = window.fetch;
    window.fetch = (url, options) => {
        if (!url.endsWith('/dashboard')) return fetchOriginal(url, options);
        if (options.headers.Accept !== 'application/x-ndjson' || options.cache !== 'no-store') throw Error('fetch');
        const stream = new ReadableStream({
            start(controller) {
                window.pushLine = obj => {
                    const bytes = new TextEncoder().encode(JSON.stringify(obj) + '\n');
                    const split = bytes.findIndex(b => b > 127) + 1;
                    controller.enqueue(bytes.slice(0, split));
                    controller.enqueue(bytes.slice(split));
                };
                window.finish = () => controller.close();
            },
        });
        return Promise.resolve(new Response(stream, {headers:{'Content-Type':'application/x-ndjson'}}));
    };
}

test('分批接收同一份快照，今日概览与完整历史计算结果一致，切换日期保留最后一次点击', async t => {
    const page = await open(t, true, route => route.abort(), streamOverview);
    const subjects = [{id:'sub_math',name:'数学',color:'#123456',enabled:true}];
    const recent = [
        {...tasks[0],id:'z',planned_date:'2026-12-11',title:'逾期任务'},
        {...tasks[1],id:'y',planned_date:'2026-12-13',completed_local_date:'2026-12-15'},
        ...tasks,
    ];
    const full = {server_date:today,subjects,tasks:[
        {...tasks[0],id:'x',planned_date:'2026-11-20',completed_local_date:'2026-11-20'},
        ...recent, {...tasks[1],id:'c',planned_date:'2027-01-01'},
    ],comments:{},points:{},backups:[]};
    await page.evaluate(data => pushLine(data), {today,subjects,tasks:recent});
    await page.waitForSelector('#overview-week button');
    assert.equal(await page.textContent('#metric-total'), '2');
    assert.equal(await page.textContent('#metric-overdue'), '1');
    assert.equal(await page.evaluate(() => state.tasks.length), 0);
    const overview = await page.innerHTML('#view-overview');
    await page.evaluate(() => { switchView('tasks'); openDate('2026-12-16'); });
    await page.evaluate(data => { pushLine(data); finish(); }, full);
    await page.waitForSelector('#view-day.active');
    assert.equal(await page.inputValue('#day-picker'), '2026-12-16');
    assert.deepEqual(await page.evaluate(() => state.tasks), full.tasks);
    await page.evaluate(() => switchView('overview'));
    assert.equal(await page.innerHTML('#view-overview'), overview);
});

test('管理概览传输中断，部分任务不进入编辑状态', async t => {
    const page = await open(t, true, route => route.abort(), streamOverview);
    await page.evaluate(data => { pushLine(data); finish(); }, {today,subjects:[],tasks});
    await page.waitForSelector('#api-error.visible');
    assert.equal(await page.evaluate(() => state.tasks.length), 0);
});
