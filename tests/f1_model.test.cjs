const {test} = require("node:test");
const assert = require("node:assert/strict");
const {readFileSync} = require("node:fs");
const {join} = require("node:path");
const {createHash} = require("node:crypto");
const {runInNewContext} = require("node:vm");

test("offline F1 bundle restores the exact original GLB", () => {
    const root = join(__dirname, "../static/f1-workshop");
    const context = {window: {}};
    runInNewContext(readFileSync(join(root, "rb22-data.js"), "utf8"), context);
    const {decompress} = require(join(root, "vendor/fzstd-0.1.1.js"));
    const bytes = decompress(Buffer.from(context.window.RB22_DATA, "base64"));
    assert.equal(bytes.byteLength, 13966576);
    assert.equal(createHash("sha256").update(bytes).digest("hex"),
        "1e7cd3f85980a26ada6eacfb67b61b71556698c90e9f435b14077e79298d8fe4");
});

test("F1 downloads viewer code first, then waits for both data scripts before building", async () => {
    const {chromium} = require("playwright");
    const browser = await chromium.launch({executablePath: process.env.CHROME_PATH || undefined});
    const root = join(__dirname, "../static/f1-workshop");
    let release;
    const hold = new Promise(resolve => { release = resolve; });
    try {
        const page = await browser.newPage();
        const requests = [];
        await page.addInitScript(() => {
            window.builds = 0;
            window.buildCar = () => {
                window.builds++;
                return new Promise(() => {});
            };
        });
        await page.route("http://f1.test/**", async route => {
            const file = new URL(route.request().url()).pathname.slice(1);
            requests.push(file);
            if (file === "index.html" || file === "workshop.js" || file === "workshop.css") {
                return route.fulfill({path: join(root, file)});
            }
            if (file === "studio-data.js") await hold;
            const body = file === "rb22-data.js" ? "window.modelLoaded = true" : "";
            await route.fulfill({body, contentType: "application/javascript"});
        });
        await page.goto("http://f1.test/index.html", {waitUntil: "domcontentloaded"});
        await page.waitForFunction(() => window.modelLoaded);
        assert.equal(await page.evaluate(() => window.builds), 0);
        for (const asset of ["studio-data.js", "rb22-data.js"]) {
            for (const code of ["car.js", "viewer.js", "workshop.js"]) {
                assert(requests.includes(code) && requests.indexOf(code) < requests.indexOf(asset));
            }
        }
        release();
        await page.waitForFunction(() => window.builds === 1);
    } finally {
        release();
        await browser.close();
    }
});
