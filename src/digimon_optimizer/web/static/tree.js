// Navegação pela árvore de digievoluções. Carrega a árvore inteira uma vez e anda nela no navegador.
const GAME = "cyber_sleuth_ce";
const $ = (id) => document.getElementById(id);
const STAGE_NAMES = { baby: "Baby", in_training: "In-Training", rookie: "Rookie", champion: "Champion",
  ultimate: "Ultimate", mega: "Mega", ultra: "Ultra", armor: "Armor" };
const REQ_ORDER = ["level", "abi", "cam", "hp", "sp", "atk", "def", "int", "spd"];
const REQ_NAMES = { level: t("lv"), abi: "ABI", cam: "CAM", hp: "HP", sp: "SP", atk: "ATK", def: "DEF", int: "INT", spd: "SPD" };
const MAX_COL = 40;  // evita colunas gigantes no 3º nível

let tree = null, byName = new Map(), bySlug = new Map(), current = null, history = [];

const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const cap = (s) => s ? s[0].toUpperCase() + s.slice(1) : "";
const stageName = (s) => STAGE_NAMES[s] || s;
// cada Digimon tem o próprio endereço (/evolution-tree/lilithmon); os links são de verdade (abrir em outra aba
// funciona), mas o clique normal só anda na árvore, sem recarregar
const urlOf = (id) => `${I18N.routes.tree}/${tree.species[id].slug}`;
const link = (id, attrs = "") => `<a class="link" href="${esc(urlOf(id))}" data-id="${esc(id)}"${attrs}>${icon(id)}${esc(tree.species[id].name)}</a>`;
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

// o que o requisito especial pede, em frases: Hacker's Memory, item, DNA ou Mode Change (_special_html do tree_page.py)
function specialHtml(sp) {
  const hasNumbers = REQ_ORDER.some((k) => (sp.requirements || {})[k]);
  const details = [...(sp.special_detail || [])];
  const lines = details.map((c) => {
    if (c.kind === "hm") return t("sp_hm");
    if (c.kind === "item") return t("sp_item", { x: esc(c.item) })
      + `<ul>${c.where.map((w) => `<li><b>${esc(w.game)}:</b> ${esc(w.text)}</li>`).join("")}</ul>`;
    if (c.kind === "dna") return t("sp_dna", { a: link(c.with[0]), b: link(c.with[1]) });
    if (c.kind === "mode") return t(hasNumbers ? "sp_mode_partial" : "sp_mode", { x: link(c.from) });
    return "";
  }).filter(Boolean);
  const kinds = (sp.special_detail || []).map((c) => c.kind);
  // vem de quem só existe depois do Hacker's Memory (KaiserGreymon, Susanomon...)
  if (sp.hackers_memory && !kinds.includes("hm") && !kinds.includes("item")) {
    const { line, origin } = hmLine(sp);
    lines.unshift(line);
    details.push(...origin);
  }
  if (!lines.length && sp.special) lines.push(t("needs_special"));
  if (!lines.length) return "";
  return `<div class="tspecial"><div class="tspecial-h">${t("sp_title")}</div>`
    + `<ul>${lines.map((l) => `<li>${l}</li>`).join("")}</ul>${sourcesHtml(details)}</div>`;
}

// de quem vem e o item que esse pede (KaiserGreymon vem da BurningGreymon, que pede o Beast Spirit of Flame)
function hmLine(sp) {
  for (const x of sp.from) {
    const c = (tree.species[x].special_detail || []).find((d) => d.kind === "item");
    if (c) return { line: t("sp_hm_from", { x: link(x), i: esc(c.item) }), origin: [c] };
  }
  return { line: t("sp_hm_line"), origin: [] };
}

// "Como conseguir X": primeiro bloco dos detalhes (_how_html do tree_page.py)
function howParts(sp) {
  const details = sp.special_detail || [];
  const partner = details.filter((c) => c.kind === "mode").map((c) => c.from);
  return { details, dna: details.find((c) => c.kind === "dna"), mode: details.find((c) => c.kind === "mode"),
    origin: sp.from.filter((x) => !partner.includes(x)).sort(byStageName) };
}

function howHtml(sp) {
  const { dna, origin } = howParts(sp);
  const names = (ids) => ids.map((x) => link(x)).join(t("how_or"));
  let out = "";
  if (origin.length && !dna) out += `<p>${t("how_from", { x: names(origin) })}</p>`;
  else if (!sp.from.length && sp.to.length) out += `<p>${t("how_down", { x: names([...sp.to].sort(byStageName)) })}</p>`;
  const req = reqText(sp, { special: false });
  if (req) out += `<p>${t("how_req", { x: req })}</p>`;
  return `<section class="how" id="how"><h3>${t("how_h", { x: esc(sp.name) })}</h3>${out}${specialHtml(sp)}</section>`;
}

// resumo de uma linha em cima da árvore; o clique leva ao bloco completo
function howBar(sp) {
  const { details, dna, mode, origin } = howParts(sp);
  const name = (x) => esc(tree.species[x].name);
  const some = (ids) => ids.slice(0, 3).map(name).join(t("how_or")) + (ids.length > 3 ? "…" : "");
  const item = details.find((c) => c.kind === "item");
  let x;
  if (dna) x = t("how_dna", { a: name(dna.with[0]), b: name(dna.with[1]) });
  else if (origin.length) x = some(origin);
  else if (mode) x = t("how_mode", { x: name(mode.from) });
  else x = t("how_down_short", { x: some([...sp.to].sort(byStageName)) });
  if (item) x += ` + <b class="how-item">${esc(item.item)}</b>`;
  if (details.some((c) => c.kind === "hm")) x += ` + <b class="how-item">${t("how_hm")}</b>`;
  $("tree-how").innerHTML = `<span><b>${t("how_h", { x: esc(sp.name) })}:</b> ${x}</span><em><i>${t(details.length ? "how_where" : "how_more")}</i> ↓</em>`;
}

function sourcesHtml(details) {
  const urls = new Map(details.flatMap((c) => c.sources || []).map((s) => [s.url, s.name]));
  const links = [...urls].map(([u, n]) => `<a href="${esc(u)}" target="_blank" rel="noopener nofollow">${esc(n)}</a>`);
  return links.length ? `<p class="tsources">${t("sp_sources")} ${links.join(" · ")}</p>` : "";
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
      const extra = Math.max(0, col.length - MAX_COL);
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
  return `<a href="${esc(urlOf(id))}" class="tnode s${stageIdx(sp.stage)}${role === "center" ? " center" : ""}" data-id="${esc(id)}"
    title="${esc(sp.name)}${role === "to" && reqText(sp, { html: false }) ? t("req_title") + esc(reqText(sp, { html: false })) : ""}">
    ${icon(id, "dicon tnode-ic")}
    <span class="tnode-txt">
      <b>${esc(sp.name)}</b>
      <span class="tstage">${esc(stageName(sp.stage))}${sp.special && role !== "to" ? " ★" : ""}</span>
      ${req ? `<span class="treq">${req}</span>` : ""}
    </span>
  </a>`;
}

function column(ids, role, title, extra = 0) {
  return `<div class="tcol ${role}">
    <div class="tcol-title"><span>${title}</span>${role !== "center" ? `<em>${ids.length + extra}</em>` : ""}</div>
    ${ids.map((id) => nodeCard(id, role)).join("")}
    ${extra > 0 ? `<p class="muted tmore">${t("not_shown", { n: extra })}</p>` : ""}
  </div>`;
}


function depth() { return +(document.querySelector('input[name="depth"]:checked')?.value || 2); }

function show(id, { push = true } = {}) {
  if (!tree.species[id]) return;
  const first = !current;
  current = id;
  const sp = tree.species[id];
  const { from, to } = buildColumns(id, depth());
  const cols = [];
  for (let i = from.length - 1; i >= 0; i--) cols.push(column(from[i].ids, "from", i === 0 ? t("col_from") : t("col_back", { n: i + 1 }), from[i].extra));
  if (!from.length) cols.push(`<div class="tcol from empty"><div class="tcol-title"><span>${t("col_from")}</span></div><p class="muted">${t("col_from_none")}</p></div>`);
  cols.push(column([id], "center", t("col_center")));
  to.forEach((c, i) => cols.push(column(c.ids, "to", i === 0 ? t("col_to") : t("col_fwd", { n: i + 1 }), c.extra)));
  if (!to.length) cols.push(`<div class="tcol to empty"><div class="tcol-title"><span>${t("col_to")}</span></div><p class="muted">${t("col_to_none")}</p></div>`);
  clearFocus();
  $("tree-cols").innerHTML = cols.join("");
  $("tree-box").hidden = false;
  $("tree-status").textContent = "";
  $("tree-search").value = sp.name;
  renderDetail(id);
  renderRail(id);
  document.dispatchEvent(new CustomEvent("arvore:detalhes", { detail: id })); // tema-sistermon.js escuta
  if (push) {
    history = [id, ...history.filter((h) => h !== id)].slice(0, 12);
    if (location.pathname !== urlOf(id)) window.history.pushState(null, "", urlOf(id));
  }
  renderHistory();
  syncHead(id);
  measure();
  drawLines();
  if (first) zoom = sheet.matches ? 0.8 : 1;
  applyZoom();
  centerSelected();
  // a árvore nova entra com um fade rápido (o olho acompanha a troca)
  canvasEl.classList.remove("enter"); void canvasEl.offsetWidth; canvasEl.classList.add("enter");
}

// título, endereço oficial (é o que o celular compartilha) e troca de idioma acompanham o Digimon aberto
function syncHead(id) {
  const sp = tree.species[id];
  document.title = sp ? t("tree_doc_title", { x: sp.name }) : t("tree_title");
  // os Agumon de DLC têm como oficial o endereço do Agumon normal
  const canon = document.querySelector('link[rel="canonical"]');
  const main = sp && byName.get(sp.name.toLowerCase());
  if (canon) canon.href = new URL(main ? urlOf(main) : I18N.routes.tree, canon.href).href;
  document.querySelectorAll("[data-lang-switch]").forEach((a) => {
    const u = new URL(a.href);
    const base = I18N.tree_urls[u.pathname.split("/").pop()];  // /lang/pt?next=...
    u.searchParams.set("next", sp ? `${base}/${sp.slug}` : base);
    a.href = u.href;
  });
}

function renderHistory() {
  document.querySelector(".tree-hist").hidden = history.length < 2;
  $("tree-history").innerHTML = history.map((h) =>
    link(h, h === current ? ' aria-current="true"' : "")).join("");
}

function linkList(ids, withReq) {
  if (!ids.length) return `<p class="muted">${t("none_m")}</p>`;
  return `<ul class="tlist">${[...ids].sort(byStageName).map((n) => {
    const s = tree.species[n];
    const req = withReq ? reqText(s) : "";
    return `<li>${link(n)}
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

// Support Skill e skills próprias (Special Moves) da espécie, ao lado dos stats
function ownHtml(sp) {
  const sig = sp.signature || [];
  if (!sp.support && !sig.length) return "";
  const card = (kind, img, name, tag, desc) => `<li class="own-card" data-kind="${kind}">
      <span class="own-ic">${img}</span>
      <div class="own-body"><div class="own-name"><b>${esc(name)}</b><span class="own-tag">${tag}</span></div>
      <p>${esc(desc)}</p></div></li>`;
  const kimg = (k) => `<img src="/static/img/skill/${k}.webp" alt="" title="${esc(t(`kind_${k}`))}" width="20" height="20" decoding="async">`;
  return `<div class="own-skills">
    ${sp.support ? `<h3>${t("support_h")}</h3>
      <ul class="own-list">${card("support", "✦", sp.support.name, t("passive"), sp.support.desc)}</ul>` : ""}
    ${sig.length ? `<h3>${t("signature_h")}</h3>
      <ul class="own-list">${sig.map((m) => card(m.kind, kimg(m.kind), m.name, `${m.sp} SP`, m.desc)).join("")}</ul>
      <p class="muted stats-note">${t("signature_note")}</p>` : ""}
  </div>`;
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
  howBar(sp);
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
    ${howHtml(sp)}
    <dl class="facts">${facts.map(([k, v]) => `<div><dt>${k}</dt><dd>${esc(v)}</dd></div>`).join("")}</dl>
    <div class="detail-top"><div>${statsHtml(sp)}</div>${ownHtml(sp)}</div>
    <div class="detail-grid">
      <div><h3>${t("from_h", { n: sp.from.length })}</h3>${linkList(sp.from, false)}</div>
      <div><h3>${t("to_h", { n: sp.to.length })}</h3>${linkList(sp.to, true)}</div>
      <div><h3>${t("skills_h", { n: sp.skills.length })}</h3>${sp.skills.length
        ? `<ul class="tlist">${sp.skills.map(([n, lv]) => `<li><span class="sname">${skillIcon(n)}${esc(n)}</span> <span class="muted">${t("lv")} ${lv}${lv > sp.max_level ? t("needs_abi") : ""}</span></li>`).join("")}</ul>`
        : `<p class="muted">${t("none_f")}</p>`}</div>
    </div>`;
  $("tree-detail").hidden = false;
}

// barrinha dos detalhes escondidos (tela cheia): um resumo do selecionado e atalhos
const STAGE_SHORT = { baby: "Baby", in_training: "In-Tr.", rookie: "Rookie", champion: "Champ.", ultimate: "Ult.", mega: "Mega", ultra: "Ultra", armor: "Armor" };
function renderRail(id) {
  const sp = tree.species[id], r = sp.requirements || {};
  const chips = [
    `<span class="rail-chip" title="${esc(stageName(sp.stage))}">${esc(STAGE_SHORT[sp.stage] || stageName(sp.stage))}</span>`,
    r.level ? `<span class="rail-chip" title="${esc(t("to_evolve", { x: sp.name }))}">${t("lv")} ${r.level}</span>` : "",
    r.cam ? `<span class="cam-badge">CAM ${r.cam}</span>` : "",
    sp.special ? `<span class="rail-chip star" title="${esc(t("sp_title"))}">★</span>` : "",
  ].filter(Boolean).join("");
  $("det-rail-who").innerHTML = `${icon(id, "dicon")}<span class="rail-name">${esc(sp.name)}</span>${chips}
    <span class="rail-count" title="${esc(t("from_h", { n: sp.from.length }))}">← ${sp.from.length}</span>
    <span class="rail-count" title="${esc(t("to_h", { n: sp.to.length }))}">→ ${sp.to.length}</span>`;
  $("det-rail-links").innerHTML = `
    <a href="${I18N.routes.optimizer}?alvo=${encodeURIComponent(sp.name)}" title="${esc(t("use_target"))}" aria-label="${esc(t("use_target"))}"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="3.5"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3"/></svg></a>
    <a href="${I18N.routes.skills}?digimon=${encodeURIComponent(sp.name)}" title="${esc(t("recommend_skills"))}" aria-label="${esc(t("recommend_skills"))}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3l2.6 5.6 6.1.7-4.5 4.2 1.2 6L12 16.6 6.6 19.5l1.2-6-4.5-4.2 6.1-.7z"/></svg></a>`;
}

// ---------- desenho: tamanho natural, linhas e zoom ----------
// As colunas são HTML; o zoom é um scale() na tela de desenho, e a caixa de fora (stage) tem o tamanho já
// multiplicado, para a rolagem bater. Posições vêm de offsetLeft/Top, que não mudam com o zoom.
let W = 0, H = 0, zoom = 1, edges = [], colOf = new Map(), centerCol = 0;
const ZMIN = 0.3, ZMAX = 1.6;
const wrapEl = $("tree-wrap"), stageEl = $("tree-stage"), canvasEl = $("tree-canvas");
const sheet = matchMedia("(max-width: 640px)");

function measure() { W = canvasEl.offsetWidth; H = canvasEl.offsetHeight; }

function nodePos(el) {
  let x = 0, y = 0;
  for (let e = el; e && e !== canvasEl; e = e.offsetParent) { x += e.offsetLeft; y += e.offsetTop; }
  return { l: x, r: x + el.offsetWidth, y: y + el.offsetHeight / 2, cx: x + el.offsetWidth / 2 };
}

// linhas entre colunas vizinhas: liga cada nó aos nós da coluna ao lado com que tem relação direta
function drawLines() {
  const svg = $("tree-lines");
  svg.setAttribute("width", W); svg.setAttribute("height", H);
  svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
  const cols = [...canvasEl.querySelectorAll(".tcol")];
  colOf = new Map();
  cols.forEach((c, i) => {
    c.querySelectorAll(".tnode").forEach((n) => colOf.set(n.dataset.id, i));
    if (c.classList.contains("center")) centerCol = i;
  });
  edges = [];
  const paths = [];
  for (let i = 0; i + 1 < cols.length; i++) {
    const left = [...cols[i].querySelectorAll(".tnode")], right = [...cols[i + 1].querySelectorAll(".tnode")];
    for (const a of left) for (const b of right) {
      // da esquerda para a direita sempre é "digievolui para"
      if (!tree.species[a.dataset.id].to.includes(b.dataset.id)) continue;
      const p = nodePos(a), q = nodePos(b), mx = (p.r + q.l) / 2;
      const hot = a.dataset.id === current || b.dataset.id === current;
      edges.push({ a: a.dataset.id, b: b.dataset.id });
      paths.push(`<path class="tedge${hot ? " hot" : ""}" data-a="${esc(a.dataset.id)}" data-b="${esc(b.dataset.id)}" d="M${p.r},${p.y} C${mx},${p.y} ${mx},${q.y} ${q.l - 2},${q.y}"/>`);
    }
  }
  // relação dentro da mesma coluna (ex.: GoldNumemon → BlackKingNumemon e PlatinumNumemon, e
  // BlackKingNumemon → PlatinumNumemon): o nó fica na coluna mais próxima do centro, então a ligação
  // vira um arco pelo lado de fora da coluna (direita nas colunas "para", esquerda nas "de")
  cols.forEach((c, i) => {
    if (i === centerCol) return;
    const out = i > centerCol ? 1 : -1;
    const nodes = [...c.querySelectorAll(".tnode")];
    for (const a of nodes) for (const b of nodes) {
      if (a === b || !tree.species[a.dataset.id].to.includes(b.dataset.id)) continue;
      const p = nodePos(a), q = nodePos(b), x = out > 0 ? p.r : p.l;
      const bend = x + out * Math.min(30, 14 + Math.abs(q.y - p.y) / 12);
      const hot = a.dataset.id === current || b.dataset.id === current;
      edges.push({ a: a.dataset.id, b: b.dataset.id });
      paths.push(`<path class="tedge${hot ? " hot" : ""}" data-a="${esc(a.dataset.id)}" data-b="${esc(b.dataset.id)}" d="M${x},${p.y} C${bend},${p.y} ${bend},${q.y} ${x + out * 2},${q.y}"/>`);
    }
  });
  svg.innerHTML = paths.join("");
}

function applyZoom() {
  stageEl.style.width = `${W * zoom}px`;
  stageEl.style.height = `${H * zoom}px`;
  canvasEl.style.transform = `scale(${zoom})`;
  $("tz-pct").textContent = `${Math.round(zoom * 100)}%`;
}

// muda o zoom mantendo parado o ponto (cx, cy) da caixa: o centro, o mouse ou o meio da pinça
function setZoom(z, cx, cy) {
  if (!W) return;
  z = Math.min(ZMAX, Math.max(ZMIN, Math.round(z * 100) / 100));
  const px = cx ?? wrapEl.clientWidth / 2, py = cy ?? wrapEl.clientHeight / 2;
  const ux = (wrapEl.scrollLeft + px - stageEl.offsetLeft) / zoom, uy = (wrapEl.scrollTop + py - stageEl.offsetTop) / zoom;
  zoom = z;
  applyZoom();
  wrapEl.scrollLeft = ux * z + stageEl.offsetLeft - px;
  wrapEl.scrollTop = uy * z + stageEl.offsetTop - py;
}

function fitZoom() {
  if (!W) return;
  setZoom(Math.min(1, (wrapEl.clientWidth - 16) / W, (wrapEl.clientHeight - 16) / H));
  centerSelected();
}

// centraliza o selecionado dentro da caixa (sem mexer na rolagem da página)
function centerSelected(smooth = false) {
  const c = canvasEl.querySelector(".tnode.center");
  if (!c) return;
  const p = nodePos(c);
  const viewH = wrapEl.clientHeight;
  wrapEl.scrollTo({
    left: stageEl.offsetLeft + p.cx * zoom - wrapEl.clientWidth / 2,
    top: stageEl.offsetTop + p.y * zoom - viewH / 2,
    behavior: smooth ? "smooth" : "auto",
  });
}

// ---------- destaque ----------
// O Digimon, as setas dele e o caminho até o selecionado ficam acesos; o resto esmaece forte.
function focusSet(id) {
  const nodes = new Set([id]), keys = new Set();
  const add = (e) => { keys.add(`${e.a}|${e.b}`); nodes.add(e.a); nodes.add(e.b); };
  for (const e of edges) if (e.a === id || e.b === id) add(e);
  const ci = colOf.get(id);
  let frontier = new Set([id]);
  if (ci > centerCol) {
    for (let j = ci; j > centerCol; j--) {
      const next = new Set();
      for (const e of edges) if (frontier.has(e.b) && colOf.get(e.a) === j - 1) { add(e); next.add(e.a); }
      frontier = next;
    }
  } else if (ci < centerCol) {
    for (let j = ci; j < centerCol; j++) {
      const next = new Set();
      for (const e of edges) if (frontier.has(e.a) && colOf.get(e.b) === j + 1) { add(e); next.add(e.b); }
      frontier = next;
    }
  }
  return { nodes, keys };
}

function setFocus(id) {
  const { nodes, keys } = focusSet(id);
  canvasEl.classList.add("focus");
  canvasEl.querySelectorAll(".tnode").forEach((n) => n.classList.toggle("hl", nodes.has(n.dataset.id)));
  canvasEl.querySelectorAll(".tedge").forEach((p) => p.classList.toggle("hl", keys.has(`${p.dataset.a}|${p.dataset.b}`)));
}
function clearFocus() {
  clearTimeout(hoverT); hoverId = "";
  canvasEl.classList.remove("focus");
  canvasEl.querySelectorAll(".hl").forEach((x) => x.classList.remove("hl"));
}

// o destaque só entra depois de parar um instante em cima (atravessar a árvore não pisca tudo)
// e sai na hora em que o mouse deixa o Digimon
let hoverT = 0, hoverId = "";
function hover(id) {
  if (id === hoverId) return;
  if (!id) { clearFocus(); return; }
  clearTimeout(hoverT);
  hoverId = id;
  hoverT = setTimeout(() => setFocus(id), 120);
}

function go(name) {
  const sp = byName.get(name.trim().toLowerCase());
  if (!sp) { $("tree-status").textContent = t("digimon_not_found", { x: name }); return; }
  show(sp);
}


document.addEventListener("click", (e) => {
  const b = e.target.closest("[data-id]");
  if (!b || !tree || !(b.classList.contains("tnode") || b.classList.contains("link"))) return;
  if (e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;  // abrir em outra aba ou janela
  e.preventDefault();
  if (b.dataset.id === current && b.classList.contains("tnode")) {
    // clicar no selecionado leva aos detalhes, que ficam embaixo da árvore
    if (!$("tree-box").classList.contains("fs")) $("tree-detail").scrollIntoView({ behavior: "smooth", block: "start" });
    return;
  }
  show(b.dataset.id);
  // a lista por estágio fica no fim da página: volta para a árvore
  if (b.closest("#tree-all")) $("tree-box").scrollIntoView({ behavior: "smooth", block: "start" });
});
const canHover = matchMedia("(hover: hover)");
$("tree-cols").addEventListener("mouseover", (e) => { if (canHover.matches && !drag) hover(e.target.closest(".tnode")?.dataset.id || ""); });
$("tree-cols").addEventListener("mouseleave", () => hover(""));
// passar o mouse num Digimon da lista dos detalhes acende ele na árvore (se estiver nela)
$("tree-how").addEventListener("click", (e) => {
  e.preventDefault();
  const box = $("tree-box");
  if (box.classList.contains("fs") && !$("det-pane").offsetWidth) $("det-show").click();
  $("how")?.scrollIntoView({ behavior: "smooth", block: "center" });
});
$("tree-detail").addEventListener("mouseover", (e) => {
  if (!canHover.matches) return;
  const id = e.target.closest(".link[data-id]")?.dataset.id || "";
  hover(colOf.has(id) ? id : "");
});
$("tree-detail").addEventListener("mouseleave", () => hover(""));
$("tree-cols").addEventListener("focusin", (e) => { const n = e.target.closest(".tnode"); if (n?.matches(":focus-visible")) setFocus(n.dataset.id); });
$("tree-cols").addEventListener("focusout", () => clearFocus());
$("tree-form").addEventListener("submit", (e) => { e.preventDefault(); go($("tree-search").value); });
// o "change" nativo também dispara no blur: sem checar o atual, o primeiro clique num card depois da busca
// redesenhava a árvore embaixo do mouse e o clique se perdia
$("tree-search").addEventListener("change", () => { const id = byName.get($("tree-search").value.trim().toLowerCase()); if (id && id !== current) go($("tree-search").value); });
$("tree-depth").addEventListener("change", () => current && show(current, { push: false }));
window.addEventListener("popstate", () => { if (tree && !fromUrl()) reset(); });

// ---------- navegação: zoom, caber na tela, centralizar, tela cheia, arrastar, pinça ----------
$("tz-in").addEventListener("click", () => setZoom(zoom * 1.25));
$("tz-out").addEventListener("click", () => setZoom(zoom / 1.25));
$("tz-pct").addEventListener("click", () => { setZoom(1); centerSelected(true); });
$("tz-fit").addEventListener("click", fitZoom);
$("tz-center").addEventListener("click", () => centerSelected(true));

// em tela cheia os detalhes saem de baixo da árvore e viram um painel à direita (embaixo, no celular)
function setFullscreen(on) {
  const box = $("tree-box"), det = $("tree-detail");
  if (on) $("det-pane").append(det); else box.after(det);
  box.classList.toggle("fs", on);
  document.documentElement.classList.toggle("graph-fs", on);
  $("tz-fs").setAttribute("aria-pressed", String(on));
  $("tz-fs").title = $("tz-fs").ariaLabel = t(on ? "fs_exit" : "fs_enter");
  requestAnimationFrame(() => centerSelected());
}
// em tela cheia dá para minimizar o painel de detalhes (fica guardado no navegador)
const DET_KEY = "dbo:tree:details-min";
function setDetailsMin(min) {
  $("tree-box").classList.toggle("det-min", min);
  try { localStorage.setItem(DET_KEY, min ? "1" : ""); } catch { /* sem localStorage */ }
  requestAnimationFrame(() => centerSelected(true));
}
$("det-hide").addEventListener("click", () => { setDetailsMin(true); $("det-show").focus({ preventScroll: true }); });
$("det-show").addEventListener("click", () => { setDetailsMin(false); $("det-hide").focus({ preventScroll: true }); });
try { if (localStorage.getItem(DET_KEY)) setDetailsMin(true); } catch { /* sem localStorage */ }
$("tz-fs").addEventListener("click", () => setFullscreen(!$("tree-box").classList.contains("fs")));
document.addEventListener("keydown", (e) => {
  if (e.key !== "Escape") return;
  if ($("tree-box").classList.contains("fs")) setFullscreen(false);
});

// Ctrl + roda (ou pinça no touchpad) aproxima no ponto do mouse
wrapEl.addEventListener("wheel", (e) => {
  if (!e.ctrlKey && !e.metaKey) return;
  e.preventDefault();
  const r = wrapEl.getBoundingClientRect();
  setZoom(zoom * Math.exp(-e.deltaY * 0.0025), e.clientX - r.left, e.clientY - r.top);
}, { passive: false });

// pinça com dois dedos no celular (um dedo continua rolando a árvore normalmente)
let pinch = null;
const dist = (a, b) => Math.hypot(a.clientX - b.clientX, a.clientY - b.clientY);
wrapEl.addEventListener("touchstart", (e) => {
  if (e.touches.length === 2) pinch = { d: dist(e.touches[0], e.touches[1]), z: zoom };
}, { passive: true });
wrapEl.addEventListener("touchmove", (e) => {
  if (!pinch || e.touches.length !== 2) return;
  e.preventDefault();
  const [a, b] = e.touches, r = wrapEl.getBoundingClientRect();
  setZoom(pinch.z * dist(a, b) / pinch.d, (a.clientX + b.clientX) / 2 - r.left, (a.clientY + b.clientY) / 2 - r.top);
}, { passive: false });
wrapEl.addEventListener("touchend", (e) => { if (e.touches.length < 2) pinch = null; });

// arrastar com o mouse move a árvore, mesmo começando em cima de um Digimon (aí o clique não conta)
let drag = null, dragged = false;
wrapEl.addEventListener("pointerdown", (e) => {
  if (e.pointerType !== "mouse" || e.button !== 0) return;
  drag = { x: e.clientX, y: e.clientY, l: wrapEl.scrollLeft, t: wrapEl.scrollTop };
  dragged = false;
});
window.addEventListener("pointermove", (e) => {
  if (!drag) return;
  const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
  if (!dragged && Math.hypot(dx, dy) < 5) return;
  if (!dragged) { clearFocus(); wrapEl.classList.add("dragging"); }
  dragged = true;
  wrapEl.scrollLeft = drag.l - dx;
  wrapEl.scrollTop = drag.t - dy;
});
window.addEventListener("pointerup", () => { drag = null; wrapEl.classList.remove("dragging"); });
wrapEl.addEventListener("click", (e) => { if (dragged) { e.stopPropagation(); e.preventDefault(); dragged = false; } }, true);
wrapEl.addEventListener("dragstart", (e) => e.preventDefault());

function slugInPath() {
  const base = I18N.routes.tree + "/";
  return location.pathname.startsWith(base) ? location.pathname.slice(base.length) : "";
}

// abre o Digimon do endereço; links antigos (/evolution-tree#Lilithmon) passam para o endereço novo
function fromUrl() {
  let id = bySlug.get(slugInPath());
  if (!id && location.hash) {
    let name = "";
    try { name = decodeURIComponent(location.hash.slice(1)).toLowerCase(); } catch { /* # quebrado */ }
    id = byName.get(name);
    if (id) window.history.replaceState(null, "", urlOf(id));
  }
  if (id && id !== current) show(id, { push: false });
  return !!id;
}

// sem Digimon no endereço (voltar até o começo): só o convite para escolher um
function reset() {
  if ($("tree-box").classList.contains("fs")) setFullscreen(false);
  current = null;
  $("tree-box").hidden = $("tree-detail").hidden = true;
  $("tree-search").value = "";
  syncHead(null);
  renderHistory();
  const starters = Object.keys(tree.species).filter((id) => tree.species[id].stage === tree.stages[0])
    .sort((a, b) => tree.species[a].name.localeCompare(tree.species[b].name));
  $("tree-status").innerHTML = `${t("tree_pick")} ${starters.map((id) => link(id)).join(" · ")}`;
}

(async function init() {
  const back = backToPath();
  if (back) { $("tree-back").innerHTML = back; $("tree-back").hidden = false; }
  // o endereço de um Digimon já vem com os detalhes no HTML; aqui só falta desenhar a árvore
  if (location.hash) $("tree-status").textContent = t("tree_loading");
  try {
    const r = await fetch(`/api/${GAME}/evolutions?lang=${I18N.lang}`);
    if (!r.ok) throw new Error(r.statusText);
    tree = await r.json();
  } catch (err) {
    $("tree-status").textContent = t("tree_load_err", { x: err.message });
    $("tree-box").hidden = true;
    return;
  }
  const ids = Object.keys(tree.species).sort((a, b) => tree.species[a].name.localeCompare(tree.species[b].name));
  for (const id of ids) {
    const s = tree.species[id], name = s.name.toLowerCase();
    if (!byName.has(name)) byName.set(name, id);  // Agumon é o normal, não um dos de DLC (ids maiores)
    bySlug.set(s.slug, id);
  }
  $("species-list").innerHTML = ids.map((id) => {
    const s = tree.species[id];
    return `<option value="${esc(s.name)}" data-id="${esc(id)}" data-meta="${esc(stageName(s.stage))}"></option>`;
  }).join("");
  if (!fromUrl()) reset();
})();
