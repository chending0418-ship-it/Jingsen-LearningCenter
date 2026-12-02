// Sum counting statistics first. A missing count makes that total unknown.
function totals(lines) {
  const result = {};
  const fields = new Set(lines.flatMap(Object.keys));
  for (const key of fields) {
    result[key] = lines.some((line) => line[key] == null)
      ? null
      : lines.reduce((sum, line) => sum + line[key], 0);
  }
  return result;
}

function ratio(numerator, denominator, scale = 1) {
  if (numerator == null || !denominator) return null;
  return (numerator * scale) / denominator;
}

function add(a, b) {
  return a == null || b == null ? null : a + b;
}

export function summarize(group, records) {
  const lines = records.map((record) => record[group]).filter(Boolean);
  if (!lines.length) return null;

  const counts = totals(lines);
  if (group === "batting") {
    const AVG = ratio(counts.H, counts.AB);
    const SLG = ratio(counts.TB, counts.AB);
    const freeBases = add(counts.BB, counts.HBP);
    const onBase = add(counts.H, freeBases);
    // The sheet has no SF column. Include only sacrifice flies supported by its counts and rate.
    const verifiedSF = lines.reduce((sum, line) => sum + (line.verifiedSF ?? 0), 0);
    const opportunities = add(add(counts.AB, freeBases), verifiedSF);
    const OBP = ratio(onBase, opportunities);
    return { ...counts, verifiedSF, AVG, SLG, OBP, OPS: add(OBP, SLG) };
  }
  if (group === "pitching") {
    const outs = counts.outs;
    return {
      ...counts,
      IP: outs == null ? null : Math.floor(outs / 3) + "." + (outs % 3),
      ERA: ratio(counts.ER, outs, 27),
      WHIP: ratio(add(counts.H, counts.BB), outs, 3),
      "P/BF": ratio(counts.NP, counts.BF),
      "S%": ratio(counts.strikes, counts.NP, 100),
    };
  }
  return { ...counts, FPCT: ratio(add(counts.PO, counts.A), counts.TC) };
}

export function formatStat(key, value) {
  if (value == null) return "—";
  if (["AVG", "OBP", "SLG", "OPS", "FPCT"].includes(key)) return value.toFixed(3).replace(/^0\./, ".");
  if (["ERA", "WHIP", "P/BF"].includes(key)) return value.toFixed(2);
  if (key === "S%") return value.toFixed(1) + "%";
  return String(value);
}
