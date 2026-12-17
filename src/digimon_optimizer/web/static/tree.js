// Navegação pela árvore de digievoluções. Carrega a árvore inteira uma vez e anda nela no navegador.
const GAME = "cyber_sleuth_ce";
const $ = (id) => document.getElementById(id);
const STAGE_NAMES = { baby: "Baby", in_training: "In-Training", rookie: "Rookie", champion: "Champion",
  ultimate: "Ultimate", mega: "Mega", ultra: "Ultra", armor: "Armor" };
const REQ_ORDER = ["level", "abi", "cam", "hp", "sp", "atk", "def", "int", "spd"];
const REQ_NAMES = { level: t("lv"), abi: "ABI", cam: "CAM", hp: "HP", sp: "SP", atk: "ATK", def: "DEF", int: "INT", spd: "SPD" };
const MAX_COL = 40;  // evita colunas gigantes no 3º nível

let tree = null, byName = new Map(), current = null, history = [];

const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const cap = (s) => s ? s[0].toUpperCase() + s.slice(1) : "";
const stageName = (s) => STAGE_NAMES[s] || s;
const icon = (id, cls = "dicon") => `<img class="${cls}" src="/static/img/digimon/${encodeURIComponent(id)}.webp" alt="" loading="lazy" decoding="async">`;
const stageIdx = (s) => Math.max(0, tree.stages.indexOf(s));
const byStageName = (a, b) => stageIdx(tree.species[a].stage) - stageIdx(tree.species[b].stage)
  || tree.species[a].name.localeCompare(tree.species[b].name);

function reqText(sp, { html = true, special = true } = {}) {
  const r = sp.requirements || {};
  const parts = REQ_ORDER.filter((k) => r[k]).map((k) => {
    const txt = `${REQ_NAMES[k]} ${r[k]}`;
    return html && k === "cam" ? `<span class="cam-badge">${txt}</span>` : txt;
  });
  if (sp.special && special) parts.push(html ? `<span class="badge">${t("req_special")}</span>` : t("req_special"));
  return parts.join(html ? " · " : ", ");
}

// o que o requisito especial pede, em frases: Hacker's Memory, item, DNA ou Mode Change
function specialHtml(sp) {
  const name = (id) => `<button type="button" class="link" data-id="${esc(id)}">${icon(id)}${esc(tree.species[id].name)}</button>`;
  const hasNumbers = REQ_ORDER.some((k) => (sp.requirements || {})[k]);
  const lines = (sp.special_detail || []).map((c) => {
    if (c.kind === "hm") return t("sp_hm");
    if (c.kind === "item") return t("sp_item", { x: esc(c.item), n: c.hm_chapter });
    if (c.kind === "dna") return t("sp_dna", { a: name(c.with[0]), b: name(c.with[1]) });
    if (c.kind === "mode") return t(hasNumbers ? "sp_mode_partial" : "sp_mode", { x: name(c.from) });
    return "";
  }).filter(Boolean);
  const kinds = (sp.special_detail || []).map((c) => c.kind);
  // vem de quem só existe depois do Hacker's Memory (KaiserGreymon, Susanomon...)
  if (sp.hackers_memory && !kinds.includes("hm") && !kinds.includes("item")) lines.unshift(t("sp_hm_line"));
  if (!lines.length && sp.special) lines.push(t("needs_special"));
  if (!lines.length) return "";
  return `<div class="tspecial"><div class="tspecial-h">${t("sp_title")}</div>`
    + `<ul>${lines.map((l) => `<li>${l}</li>`).join("")}</ul></div>`;
}

// colunas: [..., de², de¹, centro, para¹, para², ...]; cada nó aparece só na coluna mais próxima do centro
function buildColumns(center, depth) {
  const seen = new Set([center]);
  const side = (key) => {
    const cols = [];
    let frontier = [center];
    for (let d = 0; d < depth; d++) {
      const next = new Set();
      for (const id of frontier) for (const n of tree.species[id][key]) if (!seen.has(n)) next.add(n);
      if (!next.size) break;
      let col = [...next].sort(byStageName);
      const extra = col.length - MAX_COL;
      if (extra > 0) col = col.slice(0, MAX_COL);
      col.forEach((n) => seen.add(n));
      cols.push({ ids: col, extra });
      frontier = col;
    }
    return cols;
  };
  const to = side("to"), from = side("from");
  return { from, to };
}

function nodeCard(id, role) {
  const sp = tree.species[id];
  const req = role === "to" ? reqText(sp) : "";
  return `<button type="button" class="tnode s${stageIdx(sp.stage)}${role === "center" ? " center" : ""}" data-id="${esc(id)}"
    title="${esc(sp.name)}${role === "to" && reqText(sp, { html: false }) ? t("req_title") + esc(reqText(sp, { html: false })) : ""}">
    ${icon(id, "dicon tnode-ic")}
    <span class="tnode-txt">
      <b>${esc(sp.name)}</b>
      <span class="tstage">${esc(stageName(sp.stage))}${sp.special && role !== "to" ? " ★" : ""}</span>
      ${req ? `<span class="treq">${req}</span>` : ""}
    </span>
  </button>`;
}

function column(ids, role, title, extra = 0) {
  return `<div class="tcol ${role}">
    <div class="tcol-title">${title}</div>
    ${ids.map((id) => nodeCard(id, role)).join("")}
    ${extra > 0 ? `<p class="muted tmore">${t("not_shown", { n: extra })}</p>` : ""}
  </div>`;
}

function show(id, { push = true } = {}) {
  if (!tree.species[id]) return;
  current = id;
  const sp = tree.species[id];
  const depth = +$("tree-depth").value;
  const { from, to } = buildColumns(id, depth);
  const cols = [];
  for (let i = from.length - 1; i >= 0; i--) cols.push(column(from[i].ids, "from", i === 0 ? t("col_from") : t("col_back", { n: i + 1 }), from[i].extra));
  if (!from.length) cols.push(`<div class="tcol from empty"><div class="tcol-title">${t("col_from")}</div><p class="muted">${t("col_from_none")}</p></div>`);
  cols.push(column([id], "center", t("col_center")));
  to.forEach((c, i) => cols.push(column(c.ids, "to", i === 0 ? t("col_to") : t("col_fwd", { n: i + 1 }), c.extra)));
  if (!to.length) cols.push(`<div class="tcol to empty"><div class="tcol-title">${t("col_to")}</div><p class="muted">${t("col_to_none")}</p></div>`);
  $("tree-cols").innerHTML = cols.join("");
  $("tree-card").hidden = false;
  $("tree-status").textContent = "";
  $("tree-search").value = sp.name;
  renderDetail(id);
  if (push) {
    history = [id, ...history.filter((h) => h !== id)].slice(0, 12);
    const hash = "#" + encodeURIComponent(sp.name);
    if (location.hash !== hash) window.history.pushState(null, "", hash);
  }
  renderHistory();
  document.title = t("tree_doc_title", { x: sp.name });
  requestAnimationFrame(drawLines);
  centerSelected();
}

// centraliza o selecionado dentro da caixa da árvore, sem mexer na rolagem da página
function centerSelected() {
  const wrap = $("tree-wrap"), c = wrap.querySelector(".tnode.center");
  if (!c) return;
  const w = wrap.getBoundingClientRect(), r = c.getBoundingClientRect();
  wrap.scrollLeft += (r.left + r.width / 2) - (w.left + w.width / 2);
  wrap.scrollTop += (r.top + r.height / 2) - (w.top + w.height / 2);
}

function renderHistory() {
  $("tree-history").innerHTML = history.map((h) =>
    `<button type="button" class="link" data-id="${esc(h)}"${h === current ? ' aria-current="true"' : ""}>${icon(h)}${esc(tree.species[h].name)}</button>`).join("");
}

function linkList(ids, withReq) {
  if (!ids.length) return `<p class="muted">${t("none_m")}</p>`;
  return `<ul class="tlist">${[...ids].sort(byStageName).map((n) => {
    const s = tree.species[n];
    const req = withReq ? reqText(s) : "";
    return `<li><button type="button" class="link" data-id="${esc(n)}">${icon(n)}${esc(s.name)}</button>
      <span class="muted">${esc(stageName(s.stage))}</span>${req ? ` <span class="treq">${req}</span>` : ""}</li>`;
  }).join("")}</ul>`;
}

// maior valor de cada stat no nível 99 entre todas as espécies: escala das barras
let statMax = null;
function statsHtml(sp) {
  if (!sp.stats) return "";
  statMax ||= Object.values(tree.species).reduce((m, s) => {
    for (const [k, v] of Object.entries(s.stats?.lv99 || {})) m[k] = Math.max(m[k] || 1, v);
    return m;
  }, {});
  const fmtN = (n) => n.toLocaleString(I18N.locale);
  const rows = Object.keys(sp.stats.lv99).map((k) => {
    const b = sp.stats.base[k], v = sp.stats.lv99[k], mx = statMax[k] || v || 1;
    return `<tr><th scope="row">${k.toUpperCase()}</th><td class="num-c">${fmtN(b)}</td>
      <td class="num-c"><b>${fmtN(v)}</b></td>
      <td class="bar-c"><span class="sbar"><i style="width:${(100 * v / mx).toFixed(1)}%"></i></span></td></tr>`;
  }).join("");
  return `<h3>${t("stats_h")}</h3>
    <table class="stats-table">
      <thead><tr><th></th><th class="num-c">${t("stats_base")}</th><th class="num-c">${t("stats_99")}</th><th class="bar-c" aria-hidden="true"></th></tr></thead>
      <tbody>${rows}</tbody>
    </table>
    <p class="muted stats-note">${t("stats_note")}</p>`;
}

// veio do otimizador: link de volta para o caminho calculado (que fica guardado na aba)
function backToPath() {
  try {
    const l = JSON.parse(sessionStorage.getItem(`dbo:last:${GAME}`));
    if (!l?.form?.target) return "";
    return `<a href="${I18N.routes.optimizer}">← ${esc(t("back_to_path", { x: l.form.target }))}</a>`;
  } catch { return ""; }
}

function renderDetail(id) {
  const sp = tree.species[id];
  const req = reqText(sp, { special: false });  // o especial vai explicado no quadro logo abaixo
  const facts = [
    [t("f_stage"), stageName(sp.stage)],
    [t("f_attr"), cap(sp.attribute) || "—"],
    [t("f_type"), cap(sp.type) || "—"],
    [t("f_maxlv"), sp.max_level],
    [t("f_memory"), sp.memory],
  ];
  $("tree-detail").innerHTML = `
    <div class="detail-head">
      <h2>${icon(id, "dicon dicon-xl")}${esc(sp.name)}</h2>
      <span class="jump">
        <a class="pick" href="${I18N.routes.optimizer}?alvo=${encodeURIComponent(sp.name)}">${t("use_target")}</a>
        <a href="${I18N.routes.skills}?digimon=${encodeURIComponent(sp.name)}">${t("recommend_skills")}</a>
      </span>
    </div>
    <dl class="facts">${facts.map(([k, v]) => `<div><dt>${k}</dt><dd>${esc(v)}</dd></div>`).join("")}</dl>
    ${statsHtml(sp)}
    <h3>${t("to_evolve", { x: esc(sp.name) })}</h3>
    ${req || !specialHtml(sp) ? `<p>${req || `<span class="muted">${t("no_reqs")}</span>`}</p>` : ""}
    ${specialHtml(sp)}
    <div class="detail-grid">
      <div><h3>${t("from_h", { n: sp.from.length })}</h3>${linkList(sp.from, false)}</div>
      <div><h3>${t("to_h", { n: sp.to.length })}</h3>${linkList(sp.to, true)}</div>
      <div><h3>${t("skills_h", { n: sp.skills.length })}</h3>${sp.skills.length
        ? `<ul class="tlist">${sp.skills.map(([n, lv]) => `<li><span class="sname">${skillIcon(n)}${esc(n)}</span> <span class="muted">${t("lv")} ${lv}${lv > sp.max_level ? t("needs_abi") : ""}</span></li>`).join("")}</ul>`
        : `<p class="muted">${t("none_f")}</p>`}</div>
    </div>`;
  $("tree-detail").hidden = false;
}

// linhas entre colunas vizinhas: liga cada nó aos nós da coluna ao lado com que tem relação direta
function drawLines() {
  const wrap = $("tree-wrap"), svg = $("tree-lines");
  const box = wrap.getBoundingClientRect();
  // o SVG das linhas também conta no tamanho rolável: zera antes de medir,
  // senão a área só cresce e nunca volta a encolher
  svg.setAttribute("width", 0); svg.setAttribute("height", 0);
  const W = wrap.scrollWidth, H = wrap.scrollHeight;
  svg.setAttribute("width", W); svg.setAttribute("height", H);
  svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
  const cols = [...wrap.querySelectorAll(".tcol")];
  const pos = (el) => {
    const r = el.getBoundingClientRect();
    return { l: r.left - box.left + wrap.scrollLeft, r: r.right - box.left + wrap.scrollLeft, y: r.top - box.top + wrap.scrollTop + r.height / 2 };
  };
  const paths = [];
  for (let i = 0; i + 1 < cols.length; i++) {
    const left = [...cols[i].querySelectorAll(".tnode")], right = [...cols[i + 1].querySelectorAll(".tnode")];
    for (const a of left) for (const b of right) {
      // da esquerda para a direita sempre é "digievolui para"
      if (!tree.species[a.dataset.id].to.includes(b.dataset.id)) continue;
      const p = pos(a), q = pos(b), mx = (p.r + q.l) / 2;
      const hot = a.dataset.id === current || b.dataset.id === current;
      paths.push(`<path class="tedge${hot ? " hot" : ""}" data-a="${esc(a.dataset.id)}" data-b="${esc(b.dataset.id)}" d="M${p.r},${p.y} C${mx},${p.y} ${mx},${q.y} ${q.l},${q.y}"/>`);
    }
  }
  svg.innerHTML = paths.join("");
}

function highlight(id) {
  $("tree-lines").querySelectorAll(".tedge").forEach((p) => {
    p.classList.toggle("focus", !!id && (p.dataset.a === id || p.dataset.b === id));
  });
}

function go(name) {
  const sp = byName.get(name.trim().toLowerCase());
  if (!sp) { $("tree-status").textContent = t("digimon_not_found", { x: name }); return; }
  show(sp);
}

document.addEventListener("click", (e) => {
  const b = e.target.closest("[data-id]");
  if (b && tree && (b.classList.contains("tnode") || b.classList.contains("link"))) show(b.dataset.id);
});
$("tree-cols").addEventListener("mouseover", (e) => { const n = e.target.closest(".tnode"); highlight(n && n.dataset.id); });
$("tree-cols").addEventListener("mouseleave", () => highlight(null));
$("tree-form").addEventListener("submit", (e) => { e.preventDefault(); go($("tree-search").value); });
// o "change" nativo também dispara no blur: sem checar o atual, o primeiro clique num card depois da busca
// redesenhava a árvore embaixo do mouse e o clique se perdia
$("tree-search").addEventListener("change", () => { const id = byName.get($("tree-search").value.trim().toLowerCase()); if (id && id !== current) go($("tree-search").value); });
$("tree-depth").addEventListener("change", () => current && show(current, { push: false }));
window.addEventListener("resize", () => current && drawLines());
window.addEventListener("popstate", () => fromHash());

function fromHash() {
  const name = decodeURIComponent(location.hash.slice(1));
  const id = name && byName.get(name.toLowerCase());
  if (id) show(id, { push: false });
  return !!id;
}

(async function init() {
  const back = backToPath();
  if (back) { $("tree-back").innerHTML = back; $("tree-back").hidden = false; }
  $("tree-status").textContent = t("tree_loading");
  try {
    const r = await fetch(`/api/${GAME}/evolutions`);
    if (!r.ok) throw new Error(r.statusText);
    tree = await r.json();
  } catch (err) {
    $("tree-status").textContent = t("tree_load_err", { x: err.message });
    return;
  }
  const ids = Object.keys(tree.species).sort((a, b) => tree.species[a].name.localeCompare(tree.species[b].name));
  for (const id of ids) byName.set(tree.species[id].name.toLowerCase(), id);
  $("species-list").innerHTML = ids.map((id) => {
    const s = tree.species[id];
    return `<option value="${esc(s.name)}" data-id="${esc(id)}" data-meta="${esc(stageName(s.stage))}"></option>`;
  }).join("");
  if (!fromHash()) {
    $("tree-status").textContent = t("tree_pick");
    const starters = ids.filter((id) => tree.species[id].stage === tree.stages[0]);
    $("tree-status").insertAdjacentHTML("beforeend", " " + starters.map((id) =>
      `<button type="button" class="link" data-id="${esc(id)}">${icon(id)}${esc(tree.species[id].name)}</button>`).join(" · "));
  }
})();
