// Navegação pela árvore de digievoluções. Carrega a árvore inteira uma vez e anda nela no navegador.
const GAME = "cyber_sleuth_ce";
const $ = (id) => document.getElementById(id);
const STAGE_NAMES = { baby: "Baby", in_training: "In-Training", rookie: "Rookie", champion: "Champion",
  ultimate: "Ultimate", mega: "Mega", ultra: "Ultra", armor: "Armor" };
const REQ_ORDER = ["level", "abi", "cam", "hp", "sp", "atk", "def", "int", "spd"];
const REQ_NAMES = { level: "Nv", abi: "ABI", cam: "CAM", hp: "HP", sp: "SP", atk: "ATK", def: "DEF", int: "INT", spd: "SPD" };
const MAX_COL = 40;  // evita colunas gigantes no 3º nível

let tree = null, byName = new Map(), current = null, history = [];

const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const cap = (s) => s ? s[0].toUpperCase() + s.slice(1) : "";
const stageName = (s) => STAGE_NAMES[s] || s;
const stageIdx = (s) => Math.max(0, tree.stages.indexOf(s));
const byStageName = (a, b) => stageIdx(tree.species[a].stage) - stageIdx(tree.species[b].stage)
  || tree.species[a].name.localeCompare(tree.species[b].name);

function reqText(sp, { html = true } = {}) {
  const r = sp.requirements || {};
  const parts = REQ_ORDER.filter((k) => r[k]).map((k) => {
    const t = `${REQ_NAMES[k]} ${r[k]}`;
    return html && k === "cam" ? `<span class="cam-badge">${t}</span>` : t;
  });
  if (sp.special) parts.push(html ? `<span class="badge">★ especial</span>` : "★ especial");
  return parts.join(html ? " · " : ", ");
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
    title="${esc(sp.name)}${role === "to" && reqText(sp, { html: false }) ? " · requisitos: " + esc(reqText(sp, { html: false })) : ""}">
    <b>${esc(sp.name)}</b>
    <span class="tstage">${esc(stageName(sp.stage))}${sp.special && role !== "to" ? " ★" : ""}</span>
    ${req ? `<span class="treq">${req}</span>` : ""}
  </button>`;
}

function column(ids, role, title, extra = 0) {
  return `<div class="tcol ${role}">
    <div class="tcol-title">${title}</div>
    ${ids.map((id) => nodeCard(id, role)).join("")}
    ${extra > 0 ? `<p class="muted tmore">+${extra} não mostrados</p>` : ""}
  </div>`;
}

function show(id, { push = true } = {}) {
  if (!tree.species[id]) return;
  current = id;
  const sp = tree.species[id];
  const depth = +$("tree-depth").value;
  const { from, to } = buildColumns(id, depth);
  const cols = [];
  for (let i = from.length - 1; i >= 0; i--) cols.push(column(from[i].ids, "from", i === 0 ? "De-digievolui para" : `${i + 1} passos para trás`, from[i].extra));
  if (!from.length) cols.push(`<div class="tcol from empty"><div class="tcol-title">De-digievolui para</div><p class="muted">Nada: é o começo da linha.</p></div>`);
  cols.push(column([id], "center", "Selecionado"));
  to.forEach((c, i) => cols.push(column(c.ids, "to", i === 0 ? "Digievolui para" : `${i + 1} passos à frente`, c.extra)));
  if (!to.length) cols.push(`<div class="tcol to empty"><div class="tcol-title">Digievolui para</div><p class="muted">Nada: fim da linha.</p></div>`);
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
  document.title = `${sp.name} · Árvore de evoluções`;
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
    `<button type="button" class="link" data-id="${esc(h)}"${h === current ? ' aria-current="true"' : ""}>${esc(tree.species[h].name)}</button>`).join("");
}

function linkList(ids, withReq) {
  if (!ids.length) return `<p class="muted">Nenhum.</p>`;
  return `<ul class="tlist">${[...ids].sort(byStageName).map((n) => {
    const s = tree.species[n];
    const req = withReq ? reqText(s) : "";
    return `<li><button type="button" class="link" data-id="${esc(n)}">${esc(s.name)}</button>
      <span class="muted">${esc(stageName(s.stage))}</span>${req ? ` <span class="treq">${req}</span>` : ""}</li>`;
  }).join("")}</ul>`;
}

function renderDetail(id) {
  const sp = tree.species[id];
  const req = reqText(sp);
  const facts = [
    ["Estágio", stageName(sp.stage)],
    ["Atributo", cap(sp.attribute) || "—"],
    ["Tipo", cap(sp.type) || "—"],
    ["Nível máximo", sp.max_level],
    ["Memória", sp.memory],
  ];
  $("tree-detail").innerHTML = `
    <div class="detail-head">
      <h2>${esc(sp.name)}</h2>
      <span class="jump">
        <a class="pick" href="/otimizador?alvo=${encodeURIComponent(sp.name)}">Usar como alvo no otimizador</a>
        <a href="/skills?digimon=${encodeURIComponent(sp.name)}">Recomendar skills</a>
      </span>
    </div>
    <dl class="facts">${facts.map(([k, v]) => `<div><dt>${k}</dt><dd>${esc(v)}</dd></div>`).join("")}</dl>
    <h3>Para digievoluir para ${esc(sp.name)}</h3>
    <p>${req || '<span class="muted">Sem requisitos.</span>'}${sp.special ? ' <span class="muted">Precisa de item, quest ou DNA, além dos números.</span>' : ""}</p>
    <div class="detail-grid">
      <div><h3>Vem de (${sp.from.length})</h3>${linkList(sp.from, false)}</div>
      <div><h3>Vai para (${sp.to.length})</h3>${linkList(sp.to, true)}</div>
      <div><h3>Skills herdáveis (${sp.skills.length})</h3>${sp.skills.length
        ? `<ul class="tlist">${sp.skills.map(([n, lv]) => `<li>${esc(n)} <span class="muted">Nv ${lv}${lv > sp.max_level ? " (precisa de ABI)" : ""}</span></li>`).join("")}</ul>`
        : '<p class="muted">Nenhuma.</p>'}</div>
    </div>`;
  $("tree-detail").hidden = false;
}

// linhas entre colunas vizinhas: liga cada nó aos nós da coluna ao lado com que tem relação direta
function drawLines() {
  const wrap = $("tree-wrap"), svg = $("tree-lines");
  const box = wrap.getBoundingClientRect();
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
  if (!sp) { $("tree-status").textContent = `Digimon não encontrado: ${name}`; return; }
  show(sp);
}

document.addEventListener("click", (e) => {
  const b = e.target.closest("[data-id]");
  if (b && tree && (b.classList.contains("tnode") || b.classList.contains("link"))) show(b.dataset.id);
});
$("tree-cols").addEventListener("mouseover", (e) => { const n = e.target.closest(".tnode"); highlight(n && n.dataset.id); });
$("tree-cols").addEventListener("mouseleave", () => highlight(null));
$("tree-form").addEventListener("submit", (e) => { e.preventDefault(); go($("tree-search").value); });
$("tree-search").addEventListener("change", () => { if (byName.has($("tree-search").value.trim().toLowerCase())) go($("tree-search").value); });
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
  $("tree-status").textContent = "Carregando a árvore…";
  try {
    const r = await fetch(`/api/${GAME}/evolutions`);
    if (!r.ok) throw new Error(r.statusText);
    tree = await r.json();
  } catch (err) {
    $("tree-status").textContent = `Erro ao carregar: ${err.message}`;
    return;
  }
  const ids = Object.keys(tree.species).sort((a, b) => tree.species[a].name.localeCompare(tree.species[b].name));
  for (const id of ids) byName.set(tree.species[id].name.toLowerCase(), id);
  $("species-list").innerHTML = ids.map((id) => {
    const s = tree.species[id];
    return `<option value="${esc(s.name)}" label="${esc(s.name)} · ${esc(stageName(s.stage))}"></option>`;
  }).join("");
  if (!fromHash()) {
    $("tree-status").textContent = "Escolha um Digimon acima, ou comece por um destes:";
    const starters = ids.filter((id) => tree.species[id].stage === tree.stages[0]);
    $("tree-status").insertAdjacentHTML("beforeend", " " + starters.map((id) =>
      `<button type="button" class="link" data-id="${esc(id)}">${esc(tree.species[id].name)}</button>`).join(" · "));
  }
})();
