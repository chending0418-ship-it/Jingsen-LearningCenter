import { formatStat, summarize } from "./statistics.mjs";

const groups = {
  batting: {
    name: "打击",
    columns: {
      AVG: "打击率",
      H: "安打",
      AB: "打数",
      SLG: "长打率",
      OBP: "上垒率",
      OPS: "上垒率加长打率",
      PA: "打席",
      R: "得分",
      "1B": "一垒安打",
      "2B": "二垒安打",
      "3B": "三垒安打",
      HR: "本垒打",
      RBI: "打点",
      BB: "四坏保送",
      SO: "三振",
      HBP: "触身球",
      TB: "垒打数",
      SB: "盗垒成功",
      CS: "盗垒失败",
    },
    rule: "AVG = H ÷ AB，SLG = TB ÷ AB，OPS = OBP + SLG。原表未单列高飞牺牲打。只有打席数、计数与表内上垒率能唯一确定上垒次数和有效分母时，才用该分数汇总 OBP。",
  },
  pitching: {
    name: "投球",
    columns: {
      ERA: "防御率（每九局）",
      IP: "投球局数",
      SO: "三振",
      WHIP: "每局被安打与保送数",
      BF: "面对打者",
      H: "被安打",
      R: "失分",
      ER: "自责分",
      BB: "四坏保送",
      NP: "投球数",
      "P/BF": "每名打者用球数",
      "S%": "好球率",
    },
    rule: "局数按出局数累加。IP 的 .1 和 .2 分别代表一出局和两出局。ERA = 自责分 × 9 ÷ 实际投球局数，WHIP =（被安打 + 四坏保送）÷ 实际投球局数。好球率按总好球数除以总投球数计算。",
  },
  fielding: {
    name: "守备",
    columns: {
      FPCT: "守备率",
      TC: "守备机会",
      PO: "刺杀",
      A: "助杀",
      E: "失误",
      DP: "参与双杀",
      TP: "参与三杀",
    },
    rule: "FPCT =（刺杀 + 助杀）÷ 守备机会。数据取自 Fielding 分项，捕手专表未纳入。",
  },
};

function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text != null) node.textContent = text;
  if (className) node.className = className;
  return node;
}

function showLatestSeason(year, batting) {
  document.getElementById("hero-label").textContent = year + " 赛季打击率";
  document.getElementById("hero-average").textContent = formatStat("AVG", batting.AVG);
  document.getElementById("hero-counts").textContent = batting.H + " 安打 / " + batting.AB + " 打数";

  // Each diamond is an at-bat. Filled diamonds show the hits, grouped together.
  const chart = document.getElementById("hero-at-bats");
  const columns = Math.max(1, Math.ceil(batting.AB / 4));
  chart.setAttribute("viewBox", "0 0 " + 10 * columns + " 40");
  const paths = [[], []];
  for (let i = 0; i < batting.AB; i++) {
    const x = (i % columns) * 10 + 5;
    const y = Math.floor(i / columns) * 10 + 1;
    paths[Number(i < batting.H)].push("M" + x + " " + y + "l4 4-4 4-4-4z");
  }
  for (const [index, diamonds] of paths.entries()) {
    const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
    path.setAttribute("d", diamonds.join(" "));
    path.setAttribute("fill", index ? "currentColor" : "none");
    path.setAttribute("stroke", "currentColor");
    path.setAttribute("stroke-width", "0.8");
    chart.append(path);
  }
}

function addRow(body, columns, name, period, summary, isTotal = false) {
  const row = body.insertRow();
  if (isTotal) row.className = "bb-total";
  const heading = element("th", name);
  heading.scope = "row";
  if (period) heading.append(element("small", period));
  row.append(heading);
  for (const key of Object.keys(columns)) {
    row.append(element("td", formatStat(key, summary[key])));
  }
}

function statsTable(group, selected, period, allYears) {
  const { columns, name } = groups[group];
  const region = element("div", null, "bb-scroll");
  region.tabIndex = 0;
  region.setAttribute("role", "region");
  region.setAttribute("aria-label", period + name + "统计，可横向滚动");
  const table = element("table", null, "bb-table");
  table.setAttribute("aria-label", period + name + "数据");
  const header = table.createTHead().insertRow();
  const first = element("th", allYears || selected[0].scope === "season" ? "赛季" : "赛事");
  first.scope = "col";
  header.append(first);
  for (const [key, description] of Object.entries(columns)) {
    const th = element("th");
    th.scope = "col";
    const abbreviation = element("abbr", key);
    abbreviation.title = description;
    th.append(abbreviation);
    header.append(th);
  }
  const body = table.createTBody();
  addRow(body, columns, period + "通算", null, summarize(group, selected), true);
  if (allYears) {
    const years = [...new Set(selected.map((row) => row.year))].sort((a, b) => b - a);
    for (const year of years) {
      addRow(
        body,
        columns,
        year + " 赛季",
        null,
        summarize(
          group,
          selected.filter((row) => row.year === year),
        ),
      );
    }
  } else {
    for (const row of selected.filter((row) => row.scope !== "season")) {
      addRow(body, columns, row.event, row.period, summarize(group, [row]));
    }
  }
  region.append(table);
  return region;
}

function showPlayer(records) {
  const select = document.getElementById("bb-year");
  const output = document.getElementById("bb-output");
  const years = [...new Set(records.map((row) => row.year))].sort((a, b) => b - a);
  const battingYear = years.find((year) =>
    records.some((record) => record.year === year && record.batting),
  );
  if (battingYear != null) {
    showLatestSeason(
      battingYear,
      summarize(
        "batting",
        records.filter((row) => row.year === battingYear),
      ),
    );
  }

  for (const year of years) select.add(new Option(year, year));
  select.add(new Option("全部年份", "all"));
  const buttons = document.querySelectorAll(".bb-tabs button");
  let group = "batting";
  function render() {
    const allYears = select.value === "all";
    const period = allYears ? "历年" : select.value;
    const selected = records.filter((row) => row[group] && (allYears || row.year === Number(period)));
    const { name, columns, rule } = groups[group];
    const heading = element("div", null, "bb-thead");
    heading.append(element("h3", period + " · " + name));
    output.replaceChildren(heading);
    if (selected.length) {
      const annual = selected.some((row) => row.scope === "season");
      heading.append(
        element("span", allYears ? "按年份汇总" : annual ? "全年记录" : selected.length + " 项赛事"),
      );
      output.append(element("p", "左右滑动可查看更多指标", "bb-scroll-hint"));
      output.append(statsTable(group, selected, period, allYears));
      if (group === "batting") {
        for (const row of selected.filter((record) => record.battingNote)) {
          output.append(element("p", row.battingNote, "bb-note"));
        }
      }
      if (group === "pitching") {
        output.append(element("p", "ERA 统一折算为每九局自责分，便于跨赛事比较。", "bb-note"));
      }
    } else {
      output.append(
        element("p", period + " 年没有" + name + "记录。可切换统计类别或年份。", "bb-empty"),
      );
    }
    document.getElementById("bb-rule").textContent = rule;
    const legend = document.getElementById("bb-legend");
    legend.replaceChildren();
    for (const [key, description] of Object.entries(columns)) {
      const term = element("div");
      term.append(element("dt", key), element("dd", description));
      legend.append(term);
    }
    for (const button of buttons) {
      button.setAttribute("aria-pressed", String(button.dataset.group === group));
    }
  }

  for (const button of buttons) {
    button.addEventListener("click", () => {
      group = button.dataset.group;
      render();
    });
  }
  select.addEventListener("change", render);
  for (const control of document.querySelectorAll("#stats [hidden]")) control.hidden = false;
  render();
}

async function loadPlayer() {
  const output = document.getElementById("bb-output");
  output.replaceChildren(element("p", "正在读取球员数据…", "bb-status"));
  try {
    const response = await fetch(new URL("./season-records.json", import.meta.url));
    if (!response.ok) throw new Error("Player data unavailable");
    const records = await response.json();
    showPlayer(records);
  } catch {
    const button = element("button", "重新加载");
    button.type = "button";
    button.addEventListener("click", loadPlayer, { once: true });
    output.replaceChildren(element("p", "暂时无法读取球员数据。", "bb-status"), button);
  }
}
loadPlayer();
