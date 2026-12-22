// SPDX-License-Identifier: MIT
"use strict";
const $ = (id) => document.getElementById(id),
  all = (q, p = document) => Array.from(p.querySelectorAll(q));
function load(id) {
  const tag = $(id),
    value = JSON.parse(tag.textContent);
  tag.remove();
  return value;
}
const { chapters, apps, topics } = load("catalog"),
  pages = load("pages"),
  diagrams = load("diagrams"),
  assets = load("assets");
const esc = (v) =>
  String(v).replace(
    /[&<>"']/g,
    (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[ch],
  );
const icons = {
  home: "M3 10 12 3l9 7v11h-6v-7H9v7H3Z",
  panel: "M3 4h18v16H3ZM9 4v16",
  tools: "M3 3h7v7H3ZM14 3h7v7h-7ZM3 14h7v7H3ZM14 14h7v7h-7Z",
  book: "M12 6C9 4 6 4 2 4v15c4 0 7 0 10 2 3-2 6-2 10-2V4c-4 0-7 0-10 2Zm0 0v15",
  bookmark: "M6 3h12v18l-6-4-6 4Z",
  search: "M10 3a7 7 0 1 0 .01 0M15 15l6 6",
  sliders: "M5 3v6m0 5v7M3 9h4v5H3ZM12 3v11m0 4v3m-2-7h4v4h-4ZM19 3v3m0 4v11m-2-15h4v4h-4Z",
  plug: "M7 8v4a5 5 0 0 0 10 0V8ZM5 8h14M9 3v5m6-5v5m-3 9v5",
  cube: "M12 2 3 7v10l9 5 9-5V7ZM3 7l9 5 9-5m-9 5v10",
  check: "M9 4H5v17h14V4h-4M9 2h6v4H9Zm0 11 2 2 5-5",
  firmware: "M5 4h14v16H5ZM8 7h8v6H8ZM8 17h1m3 0h1m3 0h1M2 8h3m-3 4h3m-3 4h3M19 8h3m-3 4h3m-3 4h3",
  software: "M2 4h20v13H2ZM8 21h8m-4-4v4M6 12v-2m4 4V7m4 6V9m4 3v-2",
  chip: "M5 5h14v14H5ZM9 9h6v6H9ZM9 2v3m6-3v3m7 4h-3m3 6h-3M9 19v3m6-3v3M2 9h3m-3 6h3",
  database: "M3 6c0-5 18-5 18 0s-18 5-18 0v12c0 5 18 5 18 0V6M3 12c0 5 18 5 18 0",
  history: "M3 4v6h6M3 10a9 9 0 1 1 2 8m7-11v5l3 2",
  patch: "M4 5h6v6H4ZM14 13h6v6h-6ZM10 8h5a2 2 0 0 1 2 2v3M7 11v5h7",
  wave: "M2 12h3l2-8 4 16 3-12 2 7 2-3h4",
  chart: "M4 3v17h17M8 16v-4m5 4V5m5 11V9",
  right: "m9 6 6 6-6 6",
  down: "m6 9 6 6 6-6",
  arrow: "M4 12h16m-6-6 6 6-6 6",
  back: "M20 12H4m6-6-6 6 6 6",
  external: "M6 18 18 6M7 6h11v11",
  close: "M5 5l14 14M5 19 19 5",
  more: "M5 11v2m7-2v2m7-2v2",
  printer: "M6 8V3h12v5M6 17H3V8h18v9h-3M6 14h12v7H6Zm11-3h1",
  moon: "M21 13A9 9 0 0 1 11 3a9 9 0 1 0 10 10Z",
  sun: "M12 7a5 5 0 1 1-.1 0M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1 1m12 12 1 1M5 19l1-1M18 6l1-1",
  link: "M10 14l4-4m-8 1-2 2a5 5 0 0 0 7 7l3-3m-4-10 3-3a5 5 0 1 1 7 7l-3 3",
  file: "M5 3h9l5 5v13H5ZM14 3v6h5M8 13h8m-8 4h6",
  minus: "M5 12h14",
  plus: "M5 12h14M12 5v14",
  copy: "M8 8h12v13H8ZM4 16V3h11",
  download: "M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5",
  expand: "M8 4H4v4m12-4h4v4M4 16v4h4m12-4v4h-4",
};
const icon = (k) =>
  `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${icons[k] || icons.file}"/></svg>`;
all("[data-icon]").forEach((el) => el.insertAdjacentHTML("afterbegin", icon(el.dataset.icon)));
all("button[aria-label]").forEach((el) => (el.title = el.getAttribute("aria-label")));
$("brand").src = assets["control-ui/assets/brand/betty.svg"];
const desk = window.matchMedia("(min-width: 961px)"),
  body = document.body;
function get(k, fallback, session = false) {
  try {
    return (
      JSON.parse((session ? sessionStorage : localStorage).getItem("betty-book-" + k)) ?? fallback
    );
  } catch {
    return fallback;
  }
}
function set(k, v, session = false) {
  try {
    (session ? sessionStorage : localStorage).setItem("betty-book-" + k, JSON.stringify(v));
  } catch {}
}
const settings = get("reading", { theme: "light", scale: "17", expanded: true, wide: false });
function style() {
  body.dataset.theme = settings.theme;
  body.classList.toggle("wide", settings.wide);
  body.style.setProperty("--reading", settings.scale + "px");
  $("theme").innerHTML = icon(settings.theme === "light" ? "moon" : "sun");
  $("theme").title = "Use " + (settings.theme === "light" ? "dark" : "light") + " theme";
  $("scale").value = settings.scale;
  $("expanded").checked = settings.expanded;
  $("wide").checked = settings.wide;
  set("reading", settings);
}
style();
const chapterMap = {},
  order = [],
  sectionNames = {};
for (const [i, c] of chapters.entries()) {
  c.number = String(i + 1).padStart(2, "0");
  c.paths = c.sections.flatMap(([section, list]) => {
    for (const p of list) {
      chapterMap[p] = c;
      sectionNames[p] = section;
    }
    return list;
  });
  order.push(...c.paths);
}
const saved = new Set(get("saved", []).filter((p) => pages[p]));
let current = "",
  currentAnchor = "",
  gallery = 0,
  loading = false,
  toastTime,
  focusObserver;
const link = (p = "", a = "") => "#/" + p + (a ? "#" + encodeURIComponent(a) : "");
const title = (p) =>
  pages[p]?.title ||
  chapters.find((c) => c.id === p)?.title ||
  { tools: "Interactive tools", saved: "Bookmarks", architecture: "Architecture" }[p] ||
  "Overview";
const badge = (p) =>
  ({ doc: "Guide", html: "Tool", wav: "Audio", json: "JSON", txt: "Text" })[pages[p].kind] ||
  pages[p].kind.toUpperCase();
const homeLink = (path, text) => `<a href="${link(path)}">${esc(text)}</a>`;
const notify = (text) => {
  $("notice").textContent = text;
  clearTimeout(toastTime);
  toastTime = setTimeout(() => ($("notice").textContent = ""), 2500);
};
const pageIcon = (p) => pages[p]?.icon || chapterMap[p]?.icon || "file";
function nav() {
  const node = $("nav"),
    prev = node.scrollTop;
  const active = chapterMap[current]?.id || current;
  const expanded = all("details[open]", node).map((e) => e.dataset.id);
  const subsections = (chapter) =>
    chapter.sections
      .map(([name, list], i) => {
        const links = list
          .map(
            (p) =>
              `<a href="${link(p)}" ${p === current ? 'aria-current="page"' : ""}>${esc(title(p))}</a>`,
          )
          .join("");
        if (chapter.paths.length < 15) return `<b>${esc(name)}</b>${links}`;
        const id = chapter.id + "-" + i;
        const open = list.includes(current) || expanded.includes(id);
        return `<details class="subgroup" data-id="${id}" ${open ? "open" : ""}>
      <summary>${icon("right")}<span>${esc(name)}</span><small>${list.length}</small></summary>
      ${links}</details>`;
      })
      .join("");
  const navItem = (key, name, symbol, extra = "") =>
    `<a class="navLink" href="${link(key)}" ${key === current ? 'aria-current="page"' : ""}>${icon(symbol)}${name}${extra}</a>`;
  node.innerHTML =
    navItem("", "Overview", "home") +
    navItem("architecture", "Architecture", "patch") +
    navItem("tools", "Interactive tools", "tools") +
    navItem("saved", "Bookmarks", "bookmark", `<small>${saved.size}</small>`) +
    '<div class="eyebrow">Chapters</div>' +
    chapters
      .map(
        (
          c,
        ) => `<details class="navGroup" data-id="${c.id}" ${active === c.id || expanded.includes(c.id) ? "open" : ""}>
 <summary class="navLink ${active === c.id ? "selected" : ""}">${icon(c.icon)}${esc(c.title)}${icon("right")}</summary>
 <div class="branch"><a href="${link(c.id)}" ${c.id === current ? 'aria-current="page"' : ""}>Chapter overview</a>${subsections(c)}</div></details>`,
      )
      .join("");
  node.scrollTop = prev;
  const selected = node.querySelector("[aria-current]");
  if (
    selected &&
    (selected.getBoundingClientRect().bottom > node.getBoundingClientRect().bottom ||
      selected.getBoundingClientRect().top < node.getBoundingClientRect().top)
  )
    node.scrollTop +=
      selected.getBoundingClientRect().top -
      node.getBoundingClientRect().top -
      node.clientHeight / 3;
}
function tools(list) {
  return (
    '<div class="toolGrid">' +
    list
      .map(
        (p) =>
          `<a class="toolCard" href="${link(p)}"><span class="symbol">${icon(pages[p].icon)}</span><div><strong>${esc(title(p))}</strong><small>${esc(pages[p].intro)}</small></div>${icon("arrow")}</a>`,
      )
      .join("") +
    "</div>"
  );
}
function rows(paths) {
  return paths
    .map(
      (p) =>
        `<a class="row" href="${link(p)}">${icon(pages[p].icon || "file")}<span>${esc(title(p))}</span><small>${badge(p)}</small>${icon("right")}</a>`,
    )
    .join("");
}
const views = [
  ["Perspective", "fit"],
  ["Front", "front"],
  ["Plugs", "access"],
  ["Rear", "rear"],
  ["Inside", "top"],
];
// The architecture browser links back to the same diagrams used in the guides.
const byName = new Map();
for (const [path, item] of Object.entries(pages))
  for (const view of item.figures || []) byName.set(view.name, { ...view, path });
const paths = Object.entries(topics).map(([name, headings]) => ({
  name,
  views: headings.map((h) => byName.get(h)),
}));
const figures = paths.flatMap((g) => g.views);
function architecture() {
  const view = figures.find((v) => v.anchor === currentAnchor) || figures[0];
  const group = paths.find((g) => g.views.includes(view));
  const route = (v) => link("architecture", v.anchor);
  const pos = figures.indexOf(view);
  const page = (delta, name, symbol) => {
    const other = figures[pos + delta];
    return other
      ? `<a href="${route(other)}" aria-label="${name}" title="${esc(other.name)}">${icon(symbol)}</a>`
      : `<span aria-hidden="true">${icon(symbol)}</span>`;
  };
  const tabs = paths
    .map(
      (g) =>
        `<a href="${route(g.views[0])}" ${g === group ? 'aria-current="true"' : ""}>${esc(g.name)}</a>`,
    )
    .join("");
  const links = group.views
    .map(
      (v, i) =>
        `<a href="${route(v)}" ${v === view ? 'aria-current="page"' : ""}><span>${String(i + 1).padStart(2, "0")}</span>${esc(v.name)}</a>`,
    )
    .join("");
  const options = (list, active, dest) =>
    list
      .map(
        (v) =>
          `<option value="${route(dest(v))}" ${v === active ? "selected" : ""}>${esc(v.name)}</option>`,
      )
      .join("");
  return `<div class="archTop"><h1>System architecture</h1>
  <a href="${link("docs/architecture/SYSTEM.md")}">System guide ${icon("arrow")}</a></div>
  <nav class="pathTabs" aria-label="Diagram groups">${tabs}</nav>
  <div class="archGrid">
    <nav class="pathList" aria-label="${esc(group.name)} diagrams">${links}</nav>
    <section class="pathPanel">
      <div class="archPickers">
        <select aria-label="Diagram group" id="choosePath">${options(paths, group, (g) => g.views[0])}</select>
        <select aria-label="Diagram" id="chooseView">${options(group.views, view, (v) => v)}</select>
      </div>
      <header><div><div class="kicker">${esc(view.scope)}</div>
      <h2>${esc(view.name)}</h2></div>
      <div class="pathPager">${page(-1, "Previous diagram", "back")}<small>${pos + 1} / ${figures.length}</small>${page(1, "Next diagram", "arrow")}
      <button id="expandPath" aria-label="Enlarge diagram" title="Enlarge diagram">${icon("expand")}</button></div></header>
      <p>${esc(view.note)}</p>
      <div class="pathDrawing"><img id="pathImage" role="button" tabindex="0" title="Enlarge diagram" alt="${esc(view.name)}"
        src="data:image/svg+xml;base64,${diagrams[view.key].data}">

      </div>
      <footer><span>${esc(title(view.path))}</span><a id="readPath" href="${link(view.path, view.anchor)}">Read section ${icon("arrow")}</a></footer>
    </section>
  </div>`;
}
function overview() {
  return `<section class="hero">
 <div><div class="kicker"><span></span> BTY-12 &nbsp; / &nbsp; DIGITAL AUDIO MIXER</div>
 <h1>Engineering <br>handbook</h1>
 <p>Explore BETTY’s hardware, audio engine and controls, from a single mixer to a six-unit system.</p>
 <a class="primary" href="#/README.md">Project overview ${icon("arrow")}</a>
 <a class="road" href="#/docs/ROADMAP.md">Roadmap ${icon("right")}</a></div>
 <div class="gallery"><button id="photo" aria-label="Enlarge enclosure view"><img id="case" alt="BETTY BTY-12 enclosure"><span>${icon("expand")}</span></button>
 <div class="segments">${views.map(([v], i) => `<button data-view="${i}">${v}</button>`).join("")}</div></div>
 </section>
 <a href="#/architecture" class="archLink"><span class="symbol">${icon("patch")}</span><div><strong>Explore the architecture</strong><small>Follow a signal from its connector to the mix and back out.</small></div><span>${figures.length} diagrams ${icon("arrow")}</span></a>
 <div class="sectionHead"><h2>Interactive tools</h2><a href="#/tools">All tools ${icon("arrow")}</a></div>
 ${tools(apps.slice(0, 3))}
 <div class="sectionHead"><h2>Browse by chapter</h2><small>${order.filter((p) => pages[p].kind === "doc").length} documents · ${Object.keys(diagrams).length} diagrams</small></div>
 <section class="chapterGrid">${chapters.map((c) => `<a href="#/${c.id}"><span class="num">${c.number}</span><div><strong>${esc(c.title)}</strong><p>${esc(c.intro)}</p></div>${icon("right")}</a>`).join("")}</section>`;
}
function changeView(i) {
  gallery = i;
  $("photo").dataset.angle = views[i][1];
  $("case").src = assets["mechanical/assets/" + views[i][1] + "-view.png"];
  $("case").alt = views[i][1] === "access"
    ? "Front clearance with two 18 × 12 mm plug housings in teal and a 24 mm knob grip in gold"
    : "BETTY · " + views[i][0];
  all("[data-view]").forEach((b, n) => b.setAttribute("aria-pressed", n === i));
}
function heading(kicker, label, intro = "") {
  return `<header class="pageHeading"><div class="kicker">${esc(kicker)}</div><h1>${esc(label)}</h1>${intro ? `<p>${esc(intro)}</p>` : ""}</header>`;
}
function chapter(c) {
  return (
    heading("Chapter " + c.number + "  /  " + c.paths.length + " entries", c.title, c.intro) +
    `<div class="chapterBody">${c.sections.map(([name, list]) => `<section><h2>${esc(name)}</h2>${rows(list)}</section>`).join("")}</div>`
  );
}
const currentStates = new Map();
function remember() {
  if (loading || !pages[current]) return;
  const state = { y: scrollY, open: all(".fold", $("main")).map((d) => d.open) };
  currentStates.set(locationKey(), state);
  set("position:" + locationKey(), state, true);
}
const locationKey = () => current + "#" + currentAnchor;
const sections = () => all(".fold", $("main"));
function syncToggle() {
  const items = sections(),
    b = $("foldAll");
  if (!b) return;
  b.hidden = !items.length;
  b.textContent = items.every((d) => d.open) ? "Collapse all" : "Expand all";
}
function folds(p) {
  const article = $("article"),
    stack = [];
  for (const item of Array.from(article.children)) {
    if (/^H[2-6]$/.test(item.tagName)) {
      const depth = +item.tagName[1],
        d = document.createElement("details"),
        s = document.createElement("summary");
      d.className = "fold";
      d.open = settings.expanded;
      while (stack.length && stack.at(-1).depth >= depth) stack.pop();
      if (stack.length) stack.at(-1).d.append(d);
      else item.before(d);
      d.append(s);
      s.append(item);
      s.insertAdjacentHTML("afterbegin", icon("right"));
      const a = document.createElement("a");
      a.href = link(p, item.id);
      a.innerHTML = icon("link");
      a.className = "headingLink";
      a.title = "Copy link to " + item.textContent;
      a.setAttribute("aria-label", a.title);
      s.append(a);
      stack.push({ d, depth });
    } else if (stack.length) stack.at(-1).d.append(item);
  }
  for (const table of all("table", article)) {
    const box = document.createElement("div");
    box.className = "tableScroll";
    box.tabIndex = 0;
    table.before(box);
    box.append(table);
  }
  for (const code of all("pre", article)) {
    const button = document.createElement("button");
    button.className = "copy";
    button.innerHTML = icon("copy");
    button.title = "Copy code";
    button.setAttribute("aria-label", button.title);
    code.prepend(button);
  }
  for (const img of all("img", article)) {
    if (img.dataset.diagram) {
      img.src = "data:image/svg+xml;base64," + diagrams[img.dataset.diagram].data;
      const frame = img.closest("figure");
      frame.className = "signalFigure";
      const open = document.createElement("button");
      open.className = "viewLarger";
      open.innerHTML = icon("expand") + " Enlarge";
      open.onclick = () => enlarge(img);
      frame.querySelector("figcaption").append(open);
    } else if (assets[img.getAttribute("src")]) img.src = assets[img.getAttribute("src")];
    if (!img.closest("a")) {
      img.tabIndex = 0;
      img.setAttribute("role", "button");
      img.title = "Enlarge illustration";
    }
  }
  syncToggle();
}
function pager(p) {
  const i = order.indexOf(p);
  return (
    '<div class="pager">' +
    [order[i - 1], order[i + 1]]
      .map((v, k) =>
        v
          ? `<a href="${link(v)}">${icon(k ? "arrow" : "back")}<span><small>${k ? "Next" : "Previous"}</small>${esc(title(v))}</span></a>`
          : "<span></span>",
      )
      .join("") +
    "</div>"
  );
}
function documentPage(p, item) {
  const c = chapterMap[p],
    source = `<a class="source" href="${esc(p)}" target="_blank" rel="noopener">Source ${icon("external")}</a>`;
  const bar = `<div class="docTools"><a href="${link(c.id)}">${icon(c.icon)}${esc(c.title)}</a><span>/</span><span>${esc(sectionNames[p])}</span><button id="foldAll" hidden></button>${source}</div>`;
  const toc = item.headings?.length
    ? `<aside class="outline"><strong>On this page</strong>${item.headings.map(([level, text, id]) => `<a href="${link(p, id)}" style="--indent:${Math.max(0, level - 2)}">${esc(text)}</a>`).join("")}</aside>`
    : "";
  const picker = toc
    ? `<select id="jump" aria-label="Jump to section"><option value="">On this page…</option>${item.headings.map(([level, t, id]) => `<option value="${esc(id)}">${level > 2 ? "– " : ""}${esc(t)}</option>`).join("")}</select>`
    : "";
  return `<div class="reading ${toc ? "hasToc" : ""}"><div class="paper">${bar}${picker}<article id="article">${item.body}</article>${pager(p)}</div>${toc}</div>`;
}
const registerHints = {
  "hardware/controller/balls.csv": "U2.A9, HOST_DP or J301.A49",
  "hardware/controller/contacts.csv": "J401.A49, HOST_DP or U2.A9",
  "hardware/controller/ownership.csv": "C346, U4 or CORE",
};
function registerSearch(p, rows) {
  const input = $("registerSearch");
  if (!input) return;
  const table = $("registerTable"), body = table.tBodies[0];
  const records = rows.slice(1).map((cells, index) => {
    // Accept both the separate CSV fields and a schematic terminal like J401.A49.
    const names = p.endsWith("/balls.csv") ? [cells[0] + "." + cells[1]] :
      p.endsWith("/contacts.csv") ? [cells[0] + "." + cells[2], cells[1] + "." + cells[2]] : [];
    return { row: body.rows[index], text: cells.concat(names).join(" ").toLowerCase() };
  });
  input.oninput = () => {
    const words = input.value.toLowerCase().trim().split(/\s+/);
    let matches = 0;
    for (const { row, text } of records) {
      row.hidden = !words.every((word) => text.includes(word));
      if (!row.hidden) matches++;
    }
    $("registerCount").textContent = matches + " of " + records.length;
    table.parentElement.scrollTop = 0;
  };
  input.oninput();
}
function assetPage(p, item) {
  const ext = item.kind,
    tool = ext === "html",
    launch = tool || ext === "pdf",
    url = esc(p + (tool && currentAnchor ? "#" + encodeURIComponent(currentAnchor) : "")),
    tab = `<a class="primary" rel="noopener" href="${url}" target="_blank" ${launch ? "" : "download"}>${launch ? "Open in new tab" : "Download " + ext.toUpperCase()}${icon(launch ? "external" : "download")}</a>`;
  let content = "";
  if (tool)
    content = `<iframe id="tool" src="${url}" title="${esc(item.title)}" allow="fullscreen"></iframe>`;
  else if (["svg", "png"].includes(ext))
    content = `<img class="plate" tabindex="0" role="button" src="${p}" alt="${esc(item.title)}">`;
  else if (ext === "pdf")
    content = `<object class="pdf" data="${p}" type="application/pdf"><p>Open this PDF in a new tab to view or print it.</p></object>`;
  else if (ext === "wav") content = `<audio controls src="${p}" preload="none"></audio>`;
  else if (registerHints[p])
    content = `<label class="registerBar">Find in table
      <input id="registerSearch" type="search" placeholder="${registerHints[p]}" aria-controls="registerTable">
      <output id="registerCount" for="registerSearch" aria-live="polite"></output></label>
      <div class="tableScroll registerRows"><table id="registerTable">
      <thead><tr>${item.raw[0].map((key) => `<th scope="col">${esc(key.replaceAll("_"," "))}</th>`).join("")}</tr></thead>
      <tbody>${item.raw.slice(1).map((cells) => "<tr>" + cells.map((value) => `<td>${esc(value)}</td>`).join("") + "</tr>").join("")}</tbody>
      </table></div>`;
  else if (ext === "csv")
    content = `<div class="tableScroll"><table>${item.raw.map((r, i) => "<tr>" + r.map((cell) => (i ? `<td>${esc(cell)}</td>` : `<th>${esc(cell)}</th>`)).join("") + "</tr>").join("")}</table></div>`;
  else if (item.raw !== undefined) {
    const text = ext === "json" ? JSON.stringify(JSON.parse(item.raw), null, 2) : item.raw;
    content = `<pre class="raw">${esc(text)}</pre>`;
  } else
    content = `<div class="fileCard">${icon("cube")}<div><strong>${esc(p.split("/").pop())}</strong><p>Open this file with a ${ext.toUpperCase()} viewer or CAD application.</p></div></div>`;
  return (
    `<div class="assetTop"><div><div class="kicker">${esc(chapterMap[p].title)} / ${badge(p)}</div><h1>${esc(item.title)}</h1></div>${tool ? '<button id="maximize" data-action="focus" title="Expand workspace" aria-label="Expand workspace">' + icon("expand") + "</button>" : ""}${tab}</div>` +
    (tool
      ? ""
      : `<small class="filePath">${esc(p)} · ${(item.size / 1024).toFixed(1)} KB</small>`) +
    content +
    pager(p)
  );
}
function render() {
  remember();
  loading = true;
  focusObserver?.disconnect();
  let parts = location.hash.replace(/^#\/?/, "").split("#");
  try {
    [current, currentAnchor = ""] = parts.map(decodeURIComponent);
  } catch {
    current = "";
    currentAnchor = "";
  }
  const entry = Object.hasOwn(pages, current) ? pages[current] : null,
    c = chapters.find((k) => k.id === current);
  body.classList.remove("drawer", "focus");
  $("prefs").hidden = true;
  $("settings").setAttribute("aria-expanded", false);
  for (const [id, offset] of [
    ["prevPage", -1],
    ["nextPage", 1],
  ]) {
    const p = order[order.indexOf(current) + offset],
      key = $(id);
    key.hidden = !entry;
    key.disabled = !p;
    key.title = (offset < 0 ? "Previous" : "Next") + (p ? " · " + title(p) : "");
    key.onclick = () => {
      if (p) location.hash = link(p);
    };
  }
  $("save").hidden = !entry;
  $("save").setAttribute("aria-pressed", saved.has(current));
  $("save").title = saved.has(current) ? "Remove bookmark" : "Bookmark page";
  $("save").setAttribute("aria-label", $("save").title);
  $("print").hidden = !!entry && ["html", "pdf", "wav", "step", "dxf"].includes(entry.kind);
  $("crumbs").innerHTML = [
    homeLink("", "Handbook"),
    entry ? homeLink(chapterMap[current].id, chapterMap[current].title) : "",
    `<span>${esc(title(current))}</span>`,
  ]
    .filter(Boolean)
    .join(icon("right"));
  document.title = title(current) + " · BETTY handbook";
  nav();
  const main = $("main");
  main.className = entry?.kind === "doc" ? "reader" : entry ? "asset" : "";
  if (entry) {
    main.innerHTML =
      entry.kind === "doc" ? documentPage(current, entry) : assetPage(current, entry);
    if (entry.kind === "doc") folds(current);
    if (registerHints[current]) registerSearch(current, entry.raw);
    if ($("jump"))
      $("jump").onchange = (e) => {
        const id = e.target.value;
        e.target.value = "";
        if (id) {
          if (currentAnchor === id) render();
          else location.hash = link(current, id);
        }
      };
    set(
      "recent",
      [current, ...get("recent", []).filter((p) => p !== current && pages[p])].slice(0, 6),
    );
  } else if (c) main.innerHTML = chapter(c);
  else if (current === "architecture") {
    main.className = "architecture";
    main.innerHTML = architecture();
    for (const id of ["choosePath", "chooseView"]) {
      $(id).onchange = (e) => {
        location.hash = e.target.value;
      };
    }
    const drawing = $("pathImage");
    // In landscape, fit to the available height until labels reach 13px.
    const setMinimum = () => {
      drawing.style.setProperty("--label-limit", Math.ceil(drawing.naturalHeight * 13 / 16) + 1 + "px");
    };
    drawing.onload = setMinimum;
    if (drawing.complete) setMinimum();
    $("expandPath").onclick = () => enlarge(drawing);
  } else if (current === "tools")
    main.innerHTML =
      heading(
        "Workspace",
        "Interactive tools",
        "Open a tool here or in its own tab. Your checkout contains all the applications.",
      ) + tools(apps);
  else if (current === "saved")
    main.innerHTML =
      heading(
        "Your library",
        "Bookmarks",
        saved.size ? "Stored in this browser." : "Use the bookmark icon on a page to save it here.",
      ) + rows([...saved]);
  else if (!current) {
    main.innerHTML = overview();
    changeView(gallery);
  } else
    main.innerHTML =
      heading(
        "Missing page",
        "Page unavailable",
        "Look for the topic in search or use the chapter list.",
      ) + homeLink("", "Return to overview");
  const state = currentStates.get(locationKey()) || get("position:" + locationKey(), null, true);
  if (state?.open?.length === sections().length)
    sections().forEach((d, i) => (d.open = state.open[i]));
  const target = currentAnchor && $("article")?.querySelector("#" + CSS.escape(currentAnchor));
  if (target) {
    for (
      let parent = target.closest("details");
      parent;
      parent = parent.parentElement.closest("details")
    )
      parent.open = true;
  }
  syncToggle();
  const related = all(".outline a");
  if (related.length) {
    const headers = all("#article :is(h2,h3,h4,h5,h6)");
    focusObserver = new IntersectionObserver(
      () => {
        const nearest =
          headers
            .filter((h) => h.getBoundingClientRect().top <= 142 && h.getClientRects().length)
            .at(-1) || headers[0];
        related.forEach((a, i) => a.classList.toggle("here", headers[i] === nearest));
      },
      { rootMargin: "-76px 0px -65% 0px" },
    );
    headers.forEach((h) => focusObserver.observe(h));
  }
  main.focus({ preventScroll: true });
  if (target) target.scrollIntoView();
  else window.scrollTo(0, state?.y || 0);
  loading = false;
  body.dataset.ready = "true";
}
function normalize(s) {
  return s
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[^a-z0-9]+/g, " ")
    .trim();
}
let index,
  filter = "",
  resultIndex = 0;
function searchIndex() {
  const decode = document.createElement("textarea"),
    entries = [];
  const plain = (s) => {
    decode.innerHTML = s.replace(/<[^>]*>/g, " ");
    return decode.value.replace(/\s+/g, " ").trim();
  };
  for (const p of order) {
    const item = pages[p],
      label = normalize(title(p)),
      file = normalize(p),
      meta = normalize(sectionNames[p] + " " + chapterMap[p].title);
    const blocks = item.body?.split(/(?=<h[2-6] id=")/) || [
      item.intro || item.raw?.toString() || "",
    ];
    entries.push({
      p,
      label,
      file,
      meta,
      blocks: blocks.map((s) => {
        const id = s.match(/^<h[2-6] id="([^"]*)"/)?.[1] || "";
        const name = item.headings?.find((h) => h[2] === id)?.[1] || "";
        const text = item.body ? plain(s) : s;
        return { id, name, text, key: normalize(name), content: normalize(text) };
      }),
    });
  }
  return entries;
}
function chapterMapForFilter() {
  return chapters.find((c) => c.id === filter).paths.map((p) => p);
}
function find() {
  const words = normalize($("query").value),
    terms = words.split(" "),
    res = $("results");
  let hits = [];
  if (!words) {
    const recent = get("recent", []).filter((p) => pages[p]);
    hits = (
      filter
        ? chapterMapForFilter()
        : recent.length
          ? recent
          : [
              "README.md",
              "fpga/docs/FPGA-INTERCONNECT.md",
              "mechanical/board-fit.html",
              "docs/ROADMAP.md",
              "control-ui/README.md",
            ]
    ).map((p) => ({ p }));
  } else {
    index ??= searchIndex();
    for (const { p, label, file, meta, blocks } of index) {
      if (filter && chapterMap[p].id !== filter) continue;
      const titleHit = label.includes(words),
        pathHit = file.includes(words);
      let best = null;
      for (const block of blocks) {
        if (
          !terms.every(
            (w) =>
              block.content.includes(w) ||
              label.includes(w) ||
              file.includes(w) ||
              meta.includes(w),
          )
        )
          continue;
        const score =
          100 * (label === words) +
          52 * titleHit +
          30 * pathHit +
          45 * block.key.includes(words) +
          20 * block.content.includes(words) +
          terms.filter((w) => block.key.includes(w)).length * 5 +
          (pages[p].kind === "doc" ? 4 : 0);
        if (!best || score > best.score) best = { p, score, ...block };
      }
      if (best) hits.push(best);
    }
    hits.sort((a, b) => b.score - a.score);
  }
  hits = hits.filter(({ p }) => !filter || chapterMap[p].id === filter);
  res.innerHTML =
    hits
      .map(({ p, id, name, text }) => {
        let sample = "";
        if (text) {
          const i = text.toLowerCase().indexOf(terms[0]),
            start = Math.max(0, i - 37);
          const matchTerms = terms.map((w) => (w.length < 2 ? "\\b" + w + "\\b" : w));
          sample =
            (start ? "…" : "") +
            esc(text.slice(start, start + 128)).replace(
              new RegExp("(" + matchTerms.join("|") + ")", "ig"),
              "<mark>$1</mark>",
            ) +
            (text.length > start + 128 ? "…" : "");
        }
        return `<a href="${link(p, id)}">${icon(pageIcon(p))}<div><small>${esc(chapterMap[p].title)} · ${badge(p)}</small><strong>${esc(title(p))}${name ? " / " + esc(name) : ""}</strong>${sample ? "<p>" + sample + "</p>" : ""}</div></a>`;
      })
      .join("") || '<p class="empty">No matches. Try another term or chapter.</p>';
  res.scrollTop = 0;
  resultIndex = 0;
  res.firstElementChild?.classList.add("hot");
  $("searchCount").textContent =
    (words || filter ? hits.length + " matching pages" : "Recent and suggested pages") +
    "   ·   ↑ ↓ Navigate   ·   Enter Open   ·   Esc Close";
}
function search() {
  body.classList.remove("drawer");
  side();
  $("query").value = "";
  filter = "";
  $("filters").innerHTML =
    '<select aria-label="Filter by chapter"><option value="">All chapters</option>' +
    chapters.map((c) => `<option value="${c.id}">${esc(c.title)}</option>`).join("") +
    "</select>";
  $("filters").firstChild.onchange = (e) => {
    filter = e.target.value;
    find();
    $("query").focus();
  };
  $("search").showModal();
  $("query").focus();
  find();
}
async function copy(text) {
  try {
    await navigator.clipboard.writeText(text);
    notify("Copied");
  } catch {
    window.prompt("Copy this text", text);
  }
}
let zoom = 1;
function scale(factor) {
  zoom = factor ? Math.min(8, Math.max(1, zoom * factor)) : 1;
  const box = $("pan"),
    img = $("zoomed");
  const cx = (box.scrollLeft + box.clientWidth / 2) / Math.max(1, box.scrollWidth),
    cy = (box.scrollTop + box.clientHeight / 2) / Math.max(1, box.scrollHeight);
  img.style.width =
    Math.min(box.clientWidth, (box.clientHeight * img.naturalWidth) / (img.naturalHeight || 1)) *
      zoom +
    "px";
  $("reset").textContent = zoom === 1 ? "Fit" : Math.round(100 * zoom) + "%";
  box.scrollLeft = cx * box.scrollWidth - box.clientWidth / 2;
  box.scrollTop = cy * box.scrollHeight - box.clientHeight / 2;
}
function enlarge(img) {
  $("caption").textContent = img.alt || title(current);
  $("zoom").showModal();
  $("zoomed").onload = () => scale(0);
  $("zoomed").src = img.src;
}
let drag;
$("pan").onpointerdown = (e) => {
  if (e.pointerType === "touch") return;
  const box = $("pan");
  drag = [e.clientX + box.scrollLeft, e.clientY + box.scrollTop];
  box.setPointerCapture(e.pointerId);
  e.preventDefault();
};
$("pan").onpointermove = (e) => {
  if (drag) {
    $("pan").scrollLeft = drag[0] - e.clientX;
    $("pan").scrollTop = drag[1] - e.clientY;
  }
};
$("pan").onlostpointercapture = () => (drag = null);
$("more").onclick = () => scale(1.45);
$("less").onclick = () => scale(1 / 1.45);
$("reset").onclick = () => scale(0);
$("theme").onclick = () => {
  settings.theme = settings.theme === "light" ? "dark" : "light";
  style();
};
$("settings").onclick = () => {
  $("prefs").hidden = !$("prefs").hidden;
  $("settings").setAttribute("aria-expanded", !$("prefs").hidden);
};
$("scale").onchange = (e) => {
  settings.scale = e.target.value;
  style();
};
for (const k of ["expanded", "wide"])
  $(k).onchange = (e) => {
    settings[k] = e.target.checked;
    style();
  };
$("copy").onclick = () => copy(location.href);
function side() {
  $("sideToggle").setAttribute(
    "aria-expanded",
    desk.matches ? !body.classList.contains("compact") : body.classList.contains("drawer"),
  );
}
$("sideToggle").onclick = () => {
  body.classList.toggle(desk.matches ? "compact" : "drawer");
  side();
};
$("shade").onclick = () => {
  body.classList.remove("drawer");
  side();
};
desk.addEventListener("change", () => {
  body.classList.remove("drawer", "compact");
  side();
});
side();
$("save").onclick = () => {
  if (!pages[current]) return;
  if (saved.has(current)) saved.delete(current);
  else saved.add(current);
  set("saved", [...saved]);
  nav();
  $("save").setAttribute("aria-pressed", saved.has(current));
  $("save").title = saved.has(current) ? "Remove bookmark" : "Bookmark page";
  $("save").setAttribute("aria-label", $("save").title);
  notify(saved.has(current) ? "Bookmark saved" : "Bookmark removed");
};
$("find").onclick = $("quickFind").onclick = search;
$("query").oninput = find;
$("print").onclick = () => window.print();
let beforePrint;
window.addEventListener("beforeprint", () => {
  beforePrint = sections().map((d) => d.open);
  sections().forEach((d) => (d.open = true));
  all("img", $("main")).forEach((img) => (img.loading = "eager"));
});
window.addEventListener("afterprint", () => {
  if (beforePrint) sections().forEach((d, i) => (d.open = beforePrint[i]));
  syncToggle();
});
$("main").addEventListener(
  "toggle",
  (e) => {
    if (e.target.classList.contains("fold")) syncToggle();
  },
  true,
);
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") {
    body.classList.remove("focus", "drawer");
    side();
    $("prefs").hidden = true;
    $("settings").setAttribute("aria-expanded", false);
  }
  if (
    $("search").open &&
    ["ArrowDown", "ArrowUp", "Enter"].includes(e.key) &&
    e.target === $("query")
  ) {
    e.preventDefault();
    const hits = all("#results a");
    if (!hits.length) return;
    if (e.key === "Enter") {
      hits[resultIndex].click();
      return;
    }
    hits[resultIndex].classList.remove("hot");
    resultIndex = (resultIndex + (e.key === "ArrowDown" ? 1 : -1) + hits.length) % hits.length;
    hits[resultIndex].classList.add("hot");
    hits[resultIndex].scrollIntoView({ block: "nearest" });
    return;
  }
  if (
    !document.querySelector("dialog[open]") &&
    ((e.key.toLowerCase() === "k" && (e.ctrlKey || e.metaKey)) ||
      (e.key === "/" && !/INPUT|SELECT|TEXTAREA/.test(e.target.tagName)))
  ) {
    e.preventDefault();
    search();
  }
  if (e.target.matches("img[role=button]") && (e.key === "Enter" || e.key === " ")) {
    e.preventDefault();
    enlarge(e.target);
  }
});
document.addEventListener("click", (e) => {
  const el = e.target,
    button = el.closest("button"),
    a = el.closest("a");
  if (!el.closest("#prefs,#settings")) {
    $("prefs").hidden = true;
    $("settings").setAttribute("aria-expanded", false);
  }
  if (button?.hasAttribute("data-close")) button.closest("dialog").close();
  if (el.matches("dialog")) el.close();
  if (a?.classList.contains("headingLink")) {
    e.preventDefault();
    copy(a.href);
    return;
  }
  if (a?.getAttribute("href")?.startsWith("#/")) {
    if ($("search").open) $("search").close();
    body.classList.remove("drawer");
    side();
    if (a.hash === location.hash) {
      e.preventDefault();
      render();
      if (!currentAnchor) scrollTo(0, 0);
    }
  }
  if (button?.id === "foldAll") {
    const items = sections(),
      open = items.some((d) => !d.open);
    items.forEach((d) => (d.open = open));
    syncToggle();
  }
  if (button?.dataset.view) changeView(+button.dataset.view);
  if (button?.id === "photo") enlarge($("case"));
  if (button?.classList.contains("copy"))
    copy(button.parentElement.querySelector("code").textContent);
  if (el.matches("img[role=button]")) enlarge(el);
  if (button?.id === "maximize") {
    const full = body.classList.toggle("focus");
    button.title = full ? "Restore workspace" : "Expand workspace";
    button.setAttribute("aria-label", button.title);
  }
});
window.addEventListener("pagehide", remember);
window.addEventListener("hashchange", () => {
  if (location.hash !== "#main") render();
});
if ("scrollRestoration" in history) history.scrollRestoration = "manual";
render();
