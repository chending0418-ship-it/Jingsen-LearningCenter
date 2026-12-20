"use strict";
(async () => {
  const $ = (id) => document.getElementById(id);
  const paths = {
    cockpit: "M3 13l4-1 3-5h5l2 5 4 2v4H3z",
    layers: "M3 8l9-5 9 5-9 5z M3 12l9 5 9-5 M3 16l9 5 9-5",
    help: "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18z M9.5 9a2.6 2.6 0 0 1 5 .7c0 1.7-2.5 2-2.5 3.8 M12 16.5h.01",
    down: "M6 9l6 6 6-6",
    cube: "M3.5 7l8.5-4.5L20.5 7v10L12 21.5 3.5 17z M3.5 7l8.5 5 8.5-5 M12 12v9",
    minus: "M5 12h14",
    plus: "M5 12h14 M12 5v14",
    fit: "M8 3H3v5 M16 3h5v5 M21 16v5h-5 M8 21H3v-5",
    explode: "M3 6l9-4 9 4-9 4z M4 12l8 4 8-4 M4 17l8 4 8-4",
    expand: "M14 4h6v6 M20 4l-6 6 M10 20H4v-6 M4 20l6-6",
    assemble: "M20 4l-6 6 M14 4v6h6 M4 20l6-6 M4 14h6v6",
    search: "M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0z M15.5 15.5l5 5",
    filter: "M3 6h18 M6 12h12 M9 18h6",
    wrench:
      "M14 6a5 5 0 0 0-6 6L3 17a2.5 2.5 0 0 0 4 4l5-6a5 5 0 0 0 6-7l-3 3-3-3 3-3z",
    focus: "M8 3H3v5 M16 3h5v5 M21 16v5h-5 M8 21H3v-5 M8 12l4-3 4 3-4 3z",
    mouse: "M6 9a6 6 0 0 1 12 0v6a6 6 0 0 1-12 0z M12 3v6",
    close: "M5 5l14 14 M19 5L5 19",
    chevron: "M9 6l6 6-6 6",
    aero: "M2 16l7-2 6-6 7-1-4 6-9 3z",
    body: "M2 16l3-5 5-1 3-4 4 1 2 5 3 2v2z",
    wheels:
      "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18z M12 16a4 4 0 1 0 0-8 4 4 0 0 0 0 8z",
    suspension: "M4 19l5-5-1-4 5 1-1-5 5 1 3-4 M5 21l3-3 M17 5l3-3",
    drive: "M3 9h4l2-3h7l2 3h3v9H8l-3-3H3z M10 3h5 M12 3v3",
  };
  function icon(name) {
    return (
      '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="' +
      paths[name] +
      '"/></svg>'
    );
  }
  document
    .querySelectorAll("[data-icon]")
    .forEach((el) => (el.innerHTML = icon(el.dataset.icon)));
  const guide = $("guide");
  $("help").onclick = () => guide.showModal();
  $("close-help").onclick = () => guide.close();
  guide.addEventListener("click", (e) => {
    if (e.target === guide) {
      const b = guide.getBoundingClientRect();
      if (
        e.clientX < b.left ||
        e.clientX > b.right ||
        e.clientY < b.top ||
        e.clientY > b.bottom
      )
        guide.close();
    }
  });
  // The two large data scripts can monopolize a slow HTTP/2 connection.
  // Finish all viewer code first. Script elements also work from file://.
  function loadAsset(src) {
    return new Promise((resolve, reject) => {
      const script = document.createElement("script");
      script.onload = resolve;
      script.onerror = () => reject(new Error("Cannot load " + src));
      script.src = src;
      document.head.appendChild(script);
    });
  }

  let car;
  try {
    await Promise.all([loadAsset("studio-data.js"), loadAsset("rb22-data.js?v=zstd1")]);
    car = await buildCar();
  } catch (error) {
    console.error(error);
    $("render-message").textContent =
      "模型载入失败。请用新版 Chrome、Edge 或 Safari 打开，并将页面与同目录资源保存在一起。";
    document
      .querySelectorAll("main button,main select,main input")
      .forEach((el) => (el.disabled = true));
    return;
  }
  const { parts, axes } = car;
  let selected = parts[0],
    isolated = false,
    viewer = null;
  function select(p, fromModel = false) {
    selected = p;
    if (fromModel) {
      $("system").value = "";
      $("search").value = "";
      renderList();
    }
    viewer?.setSelected(p);
    refresh();
    const row = $("list").querySelector('[data-part="' + p.id + '"]');
    if (fromModel && row) {
      const box = $("list").getBoundingClientRect();
      $("list").scrollTop +=
        row.getBoundingClientRect().top -
        box.top -
        $("list").clientHeight / 2 +
        row.offsetHeight / 2;
    }
  }
  try {
    viewer = createViewer(car, {
      select: (p) => select(p, true),
      freeCamera: () => {
        $("camera").value = "custom";
      },
    });
    $("render-message").hidden = true;
  } catch (error) {
    console.error(error);
    $("render-message").textContent =
      "三维视图需要 WebGL。请在浏览器中开启硬件加速并重新打开本页。";
    $("render-message").hidden = false;
    [
      "spread",
      "explode",
      "isolate",
      "detach",
      "camera",
      "zoom-in",
      "zoom-out",
      "fit",
    ].forEach((id) => ($(id).disabled = true));
  }
  const themes = ["bench", "exhibit", "drawing"];
  function applyTheme(theme) {
    if (!themes.includes(theme)) theme = "bench";
    document.body.dataset.theme = theme;
    $("theme").value = theme;
    viewer?.setTheme(theme);
  }
  applyTheme(
    new URLSearchParams(location.search).get("view") || location.hash.slice(1),
  );
  $("theme").onchange = (e) => {
    applyTheme(e.target.value);
    if (history.replaceState) {
      try {
        const url = new URL(location.href);
        url.searchParams.delete("view");
        url.hash = e.target.value;
        history.replaceState(null, "", url);
      } catch {
        /* Local-file history may be restricted. */
      }
    }
  };
  $("total").textContent = parts.length;
  $("systems").textContent = String(Object.keys(axes).length).padStart(2, "0");
  for (const [key, name] of Object.entries(axes))
    $("system").add(new Option(name, key));
  const rows = new Map();
  function renderList() {
    const list = $("list"),
      query = $("search").value.trim().toLocaleLowerCase(),
      system = $("system").value;
    const fragment = document.createDocumentFragment();
    rows.clear();
    let count = 0;
    for (const [key, title] of Object.entries(axes)) {
      if (system && system !== key) continue;
      const members = parts.filter(
        (p) =>
          p.category === key &&
          [p.name, p.id, p.english, title]
            .join(" ")
            .toLocaleLowerCase()
            .includes(query),
      );
      if (!members.length) continue;
      count += members.length;
      const head = document.createElement("div");
      head.className = "list-group";
      head.innerHTML =
        "<i>" +
        icon(key) +
        "</i><span>" +
        title +
        "</span><small>" +
        members.length +
        "</small>";
      fragment.append(head);
      for (const p of members) {
        const b = document.createElement("button");
        b.type = "button";
        b.className = "part-row";
        b.dataset.part = p.id;
        b.setAttribute("aria-current", String(selected === p));
        const code = document.createElement("span");
        code.className = "row-code";
        code.textContent = p.id;
        const name = document.createElement("span");
        name.textContent = p.name;
        const mark = document.createElement("span");
        mark.className = "row-status";
        mark.hidden = p.target === 0;
        mark.setAttribute("aria-label", "已移开");
        const chev = document.createElement("i");
        chev.className = "row-chevron";
        chev.innerHTML = icon("chevron");
        b.append(code, name, mark, chev);
        fragment.append(b);
        rows.set(p, b);
      }
    }
    if (!count) {
      const msg = document.createElement("p");
      msg.className = "empty";
      msg.textContent = "没有匹配的零件。试试其他名称或编号。";
      fragment.append(msg);
    }
    list.replaceChildren(fragment);
    list.scrollTop = 0;
    $("catalog-count").textContent =
      (query || system ? count + " / " : "") + parts.length + " 件";
  }
  $("list").onclick = (e) => {
    const id = e.target.closest("[data-part]")?.dataset.part;
    if (id) select(parts.find((p) => p.id === id));
  };
  $("search").oninput = renderList;
  $("system").onchange = renderList;
  function refresh() {
    const lifted = parts.filter((p) => p.target > 0).length,
      all = parts.every((p) => p.target === 1);
    const percentage = Math.round(
      (parts.reduce((sum, p) => sum + p.target, 0) / parts.length) * 100,
    );
    $("percentage").textContent = percentage + "%";
    $("spread").value = percentage;
    $("spread").style.setProperty("--progress", percentage + "%");
    $("separated").textContent =
      "已移开 " + lifted + " / " + parts.length + " 件";
    $("explode").querySelector("span").textContent = lifted
      ? "装回整车"
      : "展开整车";
    $("explode").querySelector("i").innerHTML = icon(
      lifted ? "assemble" : "expand",
    );
    $("mode-readout").textContent = isolated
      ? "单件查看"
      : all
        ? "整车展开"
        : lifted
          ? "部分拆解"
          : "整车装配";
    $("part-code").textContent = selected.id;
    $("part-category").textContent = axes[selected.category];
    $("part-name").textContent = selected.name;
    $("description").textContent = selected.description;
    $("state").textContent =
      selected.target === 1
        ? "已拆下"
        : selected.target > 0
          ? "已移开"
          : "已装配";
    $("state").classList.toggle("out", selected.target > 0);
    $("detach").querySelector("span").textContent =
      selected.target > 0 ? "装回零件" : "拆下零件";
    $("isolate").setAttribute("aria-pressed", String(isolated));
    $("isolate").querySelector("span").textContent = isolated
      ? "返回整车"
      : "单件查看";
    for (const [p, b] of rows) {
      b.setAttribute("aria-current", String(p === selected));
      b.querySelector(".row-status").hidden = p.target === 0;
    }
  }
  function changeSolo(on) {
    isolated = on;
    viewer?.solo(on);
    refresh();
  }
  function spread(value) {
    if (isolated) changeSolo(false);
    parts.forEach((p) => (p.target = value));
    viewer?.drawSoon();
    refresh();
  }
  $("explode").onclick = () => spread(parts.some((p) => p.target > 0) ? 0 : 1);
  $("spread").oninput = (e) => spread(Number(e.target.value) / 100);
  $("detach").onclick = () => {
    if (isolated) changeSolo(false);
    selected.target = selected.target > 0 ? 0 : 1;
    viewer?.setSelected(selected);
    viewer?.drawSoon();
    refresh();
  };
  $("isolate").onclick = () => changeSolo(!isolated);
  $("camera").onchange = (e) => viewer?.preset(e.target.value);
  $("fit").onclick = () => viewer?.fit();
  $("zoom-in").onclick = () => viewer?.setZoom(1.2);
  $("zoom-out").onclick = () => viewer?.setZoom(1 / 1.2);
  renderList();
  refresh();
})();
