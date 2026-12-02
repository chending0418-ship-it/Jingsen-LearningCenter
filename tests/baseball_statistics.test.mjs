import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { formatStat, summarize } from "../static/baseball/statistics.mjs";

const records = JSON.parse(readFileSync(new URL("../static/baseball/season-records.json", import.meta.url)));
const season = year => records.filter(record => record.year === year);

test("weighted averages include the 2024 season line exactly once", () => {
  const career = summarize("batting", records);
  assert.deepEqual([career.H, career.AB, career.AVG], [44, 116, 44 / 116]);
  const latest = summarize("batting", season(2026));
  assert.equal(formatStat("AVG", latest.AVG), ".434");
  assert.equal(formatStat("SLG", latest.SLG), ".526");
  assert.equal(formatStat("OPS", summarize("batting", season(2025)).OPS), "1.361");
});

test("on-base rates use hits, walks, hit batters and verified sacrifice flies before rounding", () => {
  const disputed = records.find(record => record.event === "Pony Shanghai 2026 Autumn U12");
  const batting = summarize("batting", [disputed]);
  assert.equal(batting.SLG, 0.5);
  assert.equal(batting.OBP, 6 / 8);
  assert.equal(batting.OPS, 1.25);
  const latest = summarize("batting", season(2026));
  assert.equal(latest.OBP, 56 / 100);
  assert.equal(formatStat("OPS", latest.OPS), "1.086");
  const career = summarize("batting", records);
  assert.equal(career.OBP, 80 / 153);
  assert.equal(formatStat("OPS", career.OPS), "1.006");
  assert.equal(summarize("batting", season(2025)).HBP, 0);
});

test("unknown steals and zero-denominator rates stay distinct from recorded zeros", () => {
  assert.equal(summarize("batting", season(2025)).SB, null);
  assert.equal(formatStat("AVG", summarize("batting", season(2024)).AVG), ".000");
  assert.equal(formatStat("AVG", summarize("batting", [{ batting: { H: 0, AB: 0 } }]).AVG), "—");
});

test("innings accumulate in outs and all ERA values share a nine-inning basis", () => {
  const pitching = summarize("pitching", season(2026));
  assert.equal(pitching.outs, 127);
  assert.equal(pitching.IP, "42.1");
  assert.equal(formatStat("ERA", pitching.ERA), "4.89");
  assert.equal(formatStat("WHIP", pitching.WHIP), "1.44");
  assert.equal(summarize("pitching", records).IP, "50.2");
  assert.equal(summarize("pitching", season(2024)), null);
});

test("fielding percentages use total chances and skip absent seasons", () => {
  const fielding = summarize("fielding", season(2026));
  assert.deepEqual([fielding.TC, fielding.PO, fielding.A, fielding.E], [123, 48, 70, 5]);
  assert.equal(formatStat("FPCT", fielding.FPCT), ".959");
  assert.equal(summarize("fielding", season(2024)), null);
  assert.ok(records.every(record => !("catching" in record)));
});
