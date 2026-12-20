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
