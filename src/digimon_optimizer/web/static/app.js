const GAME = "cyber_sleuth_ce";
const $ = (id) => document.getElementById(id);
const fmt = (n) => n.toLocaleString(I18N.locale);
const R = I18N.routes;
const LANG_Q = `?lang=${I18N.lang}`;
const STAGE_NAMES = { baby: "Baby", in_training: "In-Training", rookie: "Rookie", champion: "Champion",
  ultimate: "Ultimate", mega: "Mega", ultra: "Ultra" };
const STAT = { hp: "HP", sp: "SP", atk: "ATK", def: "DEF", int: "INT", spd: "SPD" };
const skills = [];
let speciesNames = new Set(), skillNames = new Set(), speciesId = new Map();
const iconUrl = (id) => `/static/img/digimon/${encodeURIComponent(id)}.webp`;
const icon = (id, cls = "dicon") => (id ? `<img class="${cls}" src="${iconUrl(id)}" alt="" loading="lazy" decoding="async">` : "");
const named = (name, id) => `<span class="dname">${icon(id ?? speciesId.get(name))}${esc(name)}</span>`;

async function loadLists() {
  const [sp, sk] = await Promise.all([
    fetch(`/api/${GAME}/species`).then((r) => r.json()),
    fetch(`/api/${GAME}/skills`).then((r) => r.json()),
  ]);
  speciesNames = new Set(sp.map((s) => s.name));
  for (const s of sp) if (!speciesId.has(s.name)) speciesId.set(s.name, s.id);
  skillNames = new Set(sk);
  $("species-list").innerHTML = sp.map((s) => `<option value="${esc(s.name)}" data-id="${esc(s.id)}" data-meta="${esc(STAGE_NAMES[s.stage] || s.stage)}"></option>`).join("");
  $("skill-list").innerHTML = sk.map((s) => `<option value="${esc(s)}" data-icon="${skillIconUrl(s)}">`).join("");
}

function esc(s) {
  return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function renderChips() {
  $("skill-chips").innerHTML = skills.map((s, i) =>
    `<span class="chip">${skillIcon(s)}${esc(s)}<button type="button" aria-label="${esc(t("remove", { x: s }))}" data-i="${i}">×</button></span>`).join("");
}

function addSkill() {
  const v = $("skill-input").value.trim();
  if (!v) return;
  if (!skillNames.has(v)) { alertStatus(esc(t("skill_not_found", { x: v }))); return; }
  if (!skills.includes(v)) skills.push(v);
  $("skill-input").value = "";
  renderChips();
}

$("add-skill").addEventListener("click", addSkill);
$("skill-input").addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); addSkill(); } });
$("skill-chips").addEventListener("click", (e) => {
  const i = e.target.dataset.i;
  if (i !== undefined) { skills.splice(+i, 1); renderChips(); }
});
document.querySelectorAll("input[name=mode]").forEach((r) => r.addEventListener("change", () => {
  const battles = document.querySelector("input[name=mode]:checked").value === "battles";
  $("battle-wrap").hidden = !battles;
  if (battles && $("step_cost").value === "1000") $("step_cost").value = "0";
  if (!battles && $("step_cost").value === "0") $("step_cost").value = "1000";
}));

let perseguicao = null;
function pararPerseguicao() {
  if (perseguicao) { perseguicao.parar(); perseguicao = null; }
}

function alertStatus(html) {
  pararPerseguicao();
  $("intro").hidden = true;
  $("result").hidden = true;
  $("status").hidden = false;
  $("status").innerHTML = html;
  toOutput("status");
}

// ---------- evoluções especiais: uma opção geral e uma por tipo ----------
const SPECIAL_KINDS = ["item", "dna", "mode"];
const kindBoxes = [...document.querySelectorAll(".special-kind")];
const specialKinds = () => kindBoxes.filter((b) => b.checked).map((b) => b.value);
function setSpecialKinds(kinds) {
  for (const b of kindBoxes) b.checked = kinds.includes(b.value);
}
// a geral fica marcada com tudo marcado (Hacker's Memory incluído) e "meio marcada" com só uma parte
function syncSpecial() {
  const boxes = [...kindBoxes, $("hackers_memory")];
  const on = boxes.filter((b) => b.checked).length;
  $("allow_special").checked = on === boxes.length;
  $("allow_special").indeterminate = on > 0 && on < boxes.length;
  $("sp-count").textContent = t("sp_count", { n: on, t: boxes.length });
  $("sp-count").classList.toggle("on", on > 0);
}
// "input" no próprio checkbox roda antes do saveDraft do formulário (que recalcula a geral)
function showTypes(open) {
  $("sp-types").hidden = !open;
  $("sp-toggle").setAttribute("aria-expanded", open);
}
$("sp-toggle").addEventListener("click", () => showTypes($("sp-types").hidden));
$("allow_special").addEventListener("input", () => {
  const on = $("allow_special").checked;
  setSpecialKinds(on ? SPECIAL_KINDS : []);
  $("hackers_memory").checked = on;
});

// sem caminho: oferece liberar evoluções com item/DNA/Mode Change e recalcula na hora
function semCaminho(form, data = {}) {
  if (data.locked === "hackers_memory") {
    alertStatus(`<div class="sem-caminho"><p><b>${esc(t("hm_locked", { x: data.digimon }))}</b></p>`
      + `<button type="button" class="primary" id="liberar-hm">${t("hm_locked_btn")}</button></div>`);
    $("liberar-hm").onclick = () => {
      $("hackers_memory").checked = true;
      saveDraft();  // já atualiza a opção geral
      $("form").requestSubmit();
    };
    return;
  }
  if (SPECIAL_KINDS.every((k) => form.special_kinds.includes(k))) { alertStatus(t("no_path")); return; }
  alertStatus(`<div class="sem-caminho"><p><b>${t("no_path")}</b></p>`
    + `<p class="muted">${t("no_path_why")}</p>`
    + `<button type="button" class="primary" id="liberar-special">${t("no_path_btn")}</button></div>`);
  $("liberar-special").onclick = () => {
    setSpecialKinds(SPECIAL_KINDS);
    saveDraft();
    $("form").requestSubmit();
  };
}

// no celular o resultado fica abaixo do formulário: rola até ele
const narrow = matchMedia("(max-width: 900px)");
function toOutput(id) {
  if (narrow.matches) $(id).scrollIntoView({ block: "start" });
}

// ---------- formulário ----------
function readForm() {
  return {
    target: $("target").value.trim(),
    target_abi: +$("target_abi").value || 0,
    skills: [...skills],
    cam_max: +$("cam_max").value,
    mode: document.querySelector("input[name=mode]:checked").value,
    exp_per_battle: +$("exp_per_battle").value || 0,
    step_cost: +$("step_cost").value || 0,
    count_target_leveling: $("count_target").checked,
    start: $("start").value.trim(),
    start_abi: +$("start_abi").value || 0,
    special_kinds: specialKinds(),
    hackers_memory: $("hackers_memory").checked,
  };
}

function writeForm(f) {
  $("target").value = f.target ?? "";
  $("target_abi").value = f.target_abi ?? 0;
  skills.splice(0, skills.length, ...(f.skills ?? []));
  renderChips();
  $("cam_max").value = f.cam_max ?? 0;
  document.querySelector(`input[name=mode][value=${f.mode === "battles" ? "battles" : "exp"}]`).checked = true;
  $("battle-wrap").hidden = f.mode !== "battles";
  $("exp_per_battle").value = f.exp_per_battle || 45000;
  $("step_cost").value = f.step_cost ?? (f.mode === "battles" ? 0 : 1000);
  $("count_target").checked = !!f.count_target_leveling;
  $("start").value = f.start ?? "";
  $("start_abi").value = f.start_abi ?? 0;
  // builds salvas antes das opções por tipo só têm allow_special (tudo ou nada)
  setSpecialKinds(f.special_kinds ?? (f.allow_special ? SPECIAL_KINDS : []));
  // progresso no jogo, não da build: só muda se quem chamou disse algo
  if (f.hackers_memory !== undefined) $("hackers_memory").checked = !!f.hackers_memory;
  syncSpecial();
}

let last = null;  // {form, data} do último resultado mostrado

$("form").addEventListener("submit", async (e) => {
  e.preventDefault();
  if ($("skill-input").value.trim()) addSkill();
  const form = readForm();
  const target = form.target;
  if (!speciesNames.has(target)) { alertStatus(esc(t("digimon_not_found", { x: target }))); return; }
  const battles = form.mode === "battles";
  const body = {
    target, skills: form.skills,
    target_abi: form.target_abi,
    cam_max: form.cam_max,
    start: form.start ? [form.start] : [],
    start_abi: form.start_abi,
    step_cost: form.step_cost,
    exp_per_battle: battles ? form.exp_per_battle : 0,
    special_kinds: form.special_kinds,
    hackers_memory: form.hackers_memory,
    count_target_leveling: form.count_target_leveling,
  };
  $("go").disabled = true;
  alertStatus(`<span class="spinner"></span>${t("calculating_long")}`);
  if (window.Perseguicao && window.gsap) perseguicao = Perseguicao.iniciar($("status"));
  try {
    const r = await fetch(`/api/${GAME}/optimize${LANG_Q}`, {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
    });
    const data = await r.json();
    if (!r.ok) { alertStatus(esc(t("error", { x: data.detail ?? r.statusText }))); return; }
    if (!data.found) { semCaminho(form, data); return; }
    last = { form, data };
    render(data);
    $("save-name").value = defaultName(form, data);
    toOutput("result");
  } catch (err) {
    alertStatus(esc(t("conn_error", { x: err.message })));
  } finally {
    $("go").disabled = false;
  }
});

function render(d) {
  pararPerseguicao();
  $("intro").hidden = true;
  $("status").hidden = true;
  $("result").hidden = false;
  const stats = [
    d.battles != null ? [fmt(d.battles), t("st_battles")] : null,
    [fmt(d.total_exp), t("st_exp")],
    [fmt(d.transformations), t("st_switches")],
    [d.final_abi, t("st_abi")],
    [d.cam_used, t("st_cam")],
    [`${d.seconds}s`, t("st_time")],
  ].filter(Boolean);
  $("summary").innerHTML = stats.map(([v, l]) => `<div class="stat"><b>${v}</b><span>${l}</span></div>`).join("")
    + d.warnings.map((w) => `<p class="warn">${esc(w)}</p>`).join("");
  const alvo = encodeURIComponent(last.form.target);
  $("jump").innerHTML = `<a href="${R.tree}#${alvo}">${esc(t("see_in_tree", { x: last.form.target }))}</a>`
    + `<a href="${R.skills}?digimon=${alvo}">${t("recommend_skills")}</a>`;
  $("steps").innerHTML = d.steps.map(stepHtml).join("");
  drawPath(d);
  saveLast();
}

// O último caminho fica na aba: ir à árvore (ou às skills) e voltar não obriga a calcular de novo.
const LAST = `dbo:last:${GAME}`;
function saveLast() {
  try { if (last) sessionStorage.setItem(LAST, JSON.stringify(last)); } catch { /* sem armazenamento */ }
}
function restoreLast() {
  try {
    const l = JSON.parse(sessionStorage.getItem(LAST));
    if (!l?.data?.graph) return;
    last = l;
    render(l.data);
    $("save-name").value = defaultName(l.form, l.data);
  } catch { /* ignora */ }
}

function stepText(s) {
  const x = named(s.species, s.species_id);
  let h = s.level === 1 ? t("step_lv1", { x }) : t("step_level", { x, lv: s.level, exp: fmt(s.exp) });
  if (s.action === "finish" && s.exp === 0 && s.level > 1) h = t("step_free", { x, lv: s.level });
  if (s.learned.length) h += `, <span class="learn">${t("step_learns", { x: s.learned.map((n) => `<span class="sname">${skillIcon(n)}${esc(n)}</span>`).join(", ") })}</span>`;
  if (s.action === "finish") return h + t("step_done");
  h += t(s.action === "evolve" ? "step_evolve" : "step_devolve", { x: named(s.to, s.to_id) });
  if (s.cam_required > 0) h += ` <span class="cam-badge">CAM ${s.cam_required}</span>`;
  return h;
}

function stepHtml(s) {
  if (s.kind === "loop") {
    const [a, b] = s.steps;
    return `<li class="loop"${stepKeys(s)}>${t("step_repeat", { n: s.repeat })}${stepText(a)}; ${stepText(b)}. `
      + `<span class="muted">${t("step_loop_total", { exp: fmt(s.exp), abi: s.abi_after })}</span></li>`;
  }
  let h = stepText(s);
  if (s.action !== "finish") {
    h += `. <span class="muted">${t("step_after", { abi: s.abi_after, max: s.max_level_after })}</span>`;
  }
  const tr = Object.entries(s.training || {});
  if (tr.length) h += `<br><span class="train">${t("step_train", { x: tr.map(([k, v]) => `${STAT[k]} +${v}`).join(", ") })}</span>`;
  return `<li${stepKeys(s)}>${h}</li>`;
}

// setas e nós de um passo, para destacá-los no grafo quando o mouse passa no passo
function stepKeys(s) {
  const all = s.kind === "loop" ? s.steps : [s];
  const nodes = new Set(all.flatMap((x) => [x.species_id, x.to_id]).filter(Boolean));
  const keys = new Set(all.filter((x) => x.to_id).map((x) => edgeKey(x.species_id, x.to_id)));
  return ` data-keys="${esc([...keys].join(" "))}" data-nodes="${esc([...nodes].join(" "))}"`;
}

// ---------- grafo ----------
// Colunas = estágio. A posição vertical de cada Digimon segue a média dos vizinhos (menos setas cruzando),
// as setas saem e chegam pelas laterais, e as etiquetas (nível, CAM, ×N) são colocadas onde não cobrem
// nenhum Digimon nem outra etiqueta.
const NS = "http://www.w3.org/2000/svg";
function el(tag, attrs = {}, text) {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  if (text !== undefined) e.textContent = text;
  return e;
}

const GR = { NW: 184, NH: 50, GAP: 120, VGAP: 30, PADX: 26, PADY: 58, IC: 36, SKL: 14 };
const edgeKey = (a, b) => [a, b].sort().join("|");
let graph = null;  // {g, pos, svg} do grafo desenhado: usado pelo destaque e pelos detalhes

// posições: pilha por ordem de aparição e depois algumas passadas puxando cada nó para a altura média
// dos vizinhos das outras colunas, sem deixar dois nós se encostarem
function layoutGraph(g) {
  const { NW, NH, GAP, VGAP, PADX, PADY, SKL } = GR;
  const cols = [...new Set(g.nodes.map((n) => n.stage_index))].sort((a, b) => a - b);
  const colOf = Object.fromEntries(cols.map((c, i) => [c, i]));
  const nskills = (n) => new Set(n.learned || []).size;
  const pos = {};
  const byCol = cols.map(() => []);
  for (const n of g.nodes) {
    const c = colOf[n.stage_index];
    pos[n.id] = { c, x: PADX + c * (NW + GAP), h: NH + Math.max(0, nskills(n) - 1) * SKL, y: 0 };
    byCol[c].push(n.id);
  }
  const nbr = Object.fromEntries(g.nodes.map((n) => [n.id, []]));
  for (const e of g.edges) { nbr[e.a].push(e.b); nbr[e.b].push(e.a); }
  // empilha a coluna na ordem dada, o mais perto possível das alturas desejadas
  // (regressão isotônica: blocos que se empurram são movidos juntos até a média deles)
  const pack = (ids, want) => {
    const off = [];
    let acc = 0;
    for (const id of ids) { off.push(acc); acc += pos[id].h + VGAP; }
    const blocks = [];
    ids.forEach((id, i) => {
      blocks.push({ sum: want[i] - off[i], n: 1 });
      while (blocks.length > 1) {
        const b = blocks[blocks.length - 1], a = blocks[blocks.length - 2];
        if (a.sum / a.n <= b.sum / b.n) break;
        a.sum += b.sum; a.n += b.n; blocks.pop();
      }
    });
    let i = 0;
    for (const b of blocks) for (let k = 0; k < b.n; k++, i++) pos[ids[i]].y = Math.max(PADY, b.sum / b.n) + off[i];
    // o PADY pode ter empurrado o primeiro bloco: refaz o espaçamento mínimo de cima para baixo
    for (let j = 1; j < ids.length; j++) {
      const p = pos[ids[j - 1]];
      pos[ids[j]].y = Math.max(pos[ids[j]].y, p.y + p.h + VGAP);
    }
  };
  byCol.forEach((ids) => pack(ids, ids.map(() => PADY)));
  const cy = (id) => pos[id].y + pos[id].h / 2;
  for (let it = 0; it < 10; it++) {
    const order = it % 2 ? [...byCol.keys()].reverse() : [...byCol.keys()];
    for (const c of order) {
      const want = {};
      for (const id of byCol[c]) {
        const o = nbr[id].filter((x) => pos[x].c !== c);
        want[id] = (o.length ? o.reduce((s, x) => s + cy(x), 0) / o.length : cy(id)) - pos[id].h / 2;
      }
      // reordena pela altura desejada (empate: mantém a ordem atual)
      const ids = byCol[c].map((id, i) => [id, i]).sort((p, q) => want[p[0]] - want[q[0]] || p[1] - q[1]).map((p) => p[0]);
      byCol[c] = ids;
      pack(ids, ids.map((id) => want[id]));
    }
  }
  const top = Math.min(...Object.values(pos).map((p) => p.y));
  for (const p of Object.values(pos)) p.y += PADY - top;
  const W = PADX * 2 + (cols.length - 1) * (NW + GAP) + NW + 40;  // +40: arcos de troca na mesma coluna
  const H = Math.max(...Object.values(pos).map((p) => p.y + p.h)) + 28;
  return { cols, pos, W, H };
}

const targetTag = (n) => (n.final_abi != null ? t("tag_target_abi", { x: n.final_abi }) : t("tag_target"));
let clipN = 0;
// cartão de um Digimon: ícone, nome e linhas embaixo ({skill} = skill aprendida, {text} = texto simples)
function drawCard(defs, n, x, y, lines, tagTxt, extraCls = "") {
  const { NW, NH, IC, SKL } = GR;
  const h = NH + Math.max(0, lines.length - 1) * SKL;
  const gEl = el("g", { class: `node${n.start && tagTxt ? " start" : ""}${n.target && tagTxt ? " target" : ""}${extraCls}`, "data-id": n.id,
    tabindex: 0, role: "button", "aria-label": t("node_open", { x: n.name }) });
  gEl.appendChild(el("rect", { x, y, width: NW, height: h, rx: 10, class: "nbox", fill: `var(--stage${n.stage_index})` }));
  // ícone à esquerda, recortado com cantos arredondados
  const pad = (NH - IC) / 2, clip = `clip-${++clipN}`;
  const cp = el("clipPath", { id: clip });
  cp.appendChild(el("rect", { x: x + pad, y: y + pad, width: IC, height: IC, rx: 7 }));
  defs.appendChild(cp);
  const im = el("image", { href: iconUrl(n.id), x: x + pad, y: y + pad, width: IC, height: IC, "clip-path": `url(#${clip})`, class: "nicon" });
  im.addEventListener("error", () => im.remove());
  gEl.appendChild(im);
  const tx = x + pad + IC + 9, tw = NW - (pad + IC + 9) - 8;
  const name = el("text", { x: tx, y: y + (lines.length ? 19 : NH / 2), "dominant-baseline": "central", class: "nname" }, n.name);
  gEl.appendChild(name);
  // uma linha por item: ícone do tipo e nome centralizados na mesma linha (cy), independente da fonte
  const SI = 11;
  lines.forEach((l, i) => {
    const cy = y + 34 + i * SKL, u = l.skill ? skillIconUrl(l.skill) : "";
    if (u) gEl.appendChild(el("image", { href: u, x: tx, y: cy - SI / 2, width: SI, height: SI, class: "skicon" }));
    const off = u ? SI + 4 : 0;
    const sk = el("text", { x: tx + off, y: cy, "dominant-baseline": "central", class: l.skill ? "skill" : "meta" },
      l.skill ? (u ? "" : "+ ") + l.skill : l.text);
    gEl.appendChild(sk);
    fit(sk, tw - off);
  });
  fit(name, tw);
  // etiqueta de início / alvo em cima da borda (o alvo mostra o ABI final)
  if (tagTxt) {
    const tag = el("g", { class: `ntag ${n.target ? "target" : "start"}` });
    const tt = el("text", { x: x + 20, y, "dominant-baseline": "central" }, tagTxt);
    tag.append(el("rect", { x: x + 12, y: y - 9, width: 10, height: 18, rx: 9 }), tt);
    gEl.appendChild(tag);
    requestAnimationFrame(() => { try { tag.firstChild.setAttribute("width", tt.getComputedTextLength() + 16); } catch { /* fora da tela */ } });
  }
  return gEl;
}

function svgStart(W, H) {
  const svg = $("graph");
  svg.innerHTML = "";
  closeNodePop();
  const defs = el("defs");
  for (const [id, cls] of [["arr", "muted"], ["arr-both", "accent"]]) {
    const m = el("marker", { id, viewBox: "0 0 10 10", refX: 9, refY: 5, markerWidth: 6.5, markerHeight: 6.5, orient: "auto-start-reverse" });
    m.appendChild(el("path", { d: "M0,1 L10,5 L0,9 z", fill: `var(--${cls})` }));
    defs.appendChild(m);
  }
  svg.appendChild(defs);
  if (W) { svg.setAttribute("viewBox", `0 0 ${W} ${H}`); svg.setAttribute("width", W); svg.setAttribute("height", H); }
  return { svg, defs };
}

// pílula de texto (etiqueta numa seta)
function pill(layer, cx, cy, parts, cls, key) {
  const gl = el("g", { class: `elabel${cls ? " " + cls : ""}`, ...(key ? { "data-key": key } : {}) });
  const rect = el("rect", { rx: 9, height: 18, y: cy - 9 });
  const tx = el("text", { x: cx, y: cy, "dominant-baseline": "central", "text-anchor": "middle" });
  for (const [s, c] of parts) tx.appendChild(c ? el("tspan", { class: c }, s) : document.createTextNode(s));
  gl.append(rect, tx);
  layer.appendChild(gl);
  let w;
  try { w = tx.getComputedTextLength(); } catch { w = 0; }
  if (!w) w = tx.textContent.length * 6.3;
  w += 14;
  rect.setAttribute("x", cx - w / 2); rect.setAttribute("width", w);
  return { x: cx - w / 2, y: cy - 9, w, h: 18 };
}

// ---------- linha do tempo ----------
// Uma linha por passo, em ordem, na coluna do estágio: subir de coluna = digievoluir, voltar = devolver.
// Nenhuma seta cruza outra; ciclos repetidos ganham um colchete "×N".
const TL = { GAP: 64, VGAP: 20, PADX: 26, PADY: 52 };
function drawTimeline(d) {
  const g = d.graph, { NW } = GR;
  const node = Object.fromEntries(g.nodes.map((n) => [n.id, n]));
  const cols = [...new Set(g.nodes.map((n) => n.stage_index))].sort((a, b) => a - b);
  const colOf = Object.fromEntries(cols.map((c, i) => [c, i]));
  const colX = (c) => TL.PADX + c * (NW + TL.GAP);
  // linhas: um passo = uma linha; um ciclo = duas linhas com colchete
  const rows = [];
  d.steps.forEach((s) => {
    if (s.kind === "loop") s.steps.forEach((x, i) => rows.push({ ...x, loop: s.repeat, loopFirst: i === 0 }));
    else rows.push(s);
  });
  for (const r of rows) {
    const n = node[r.species_id];
    r.c = colOf[n.stage_index];
    r.x = colX(r.c);
    r.lines = [{ text: r.exp > 0 ? t("tl_level_exp", { lv: r.level, exp: fmt(r.exp) }) : t("tl_level", { lv: r.level }) },
      ...[...new Set(r.learned)].map((x) => ({ skill: x }))];
    r.h = GR.NH + (r.lines.length - 1) * GR.SKL;
  }
  // em escada: o próximo cartão começa logo abaixo do meio do anterior (fica em outra coluna), mas nunca
  // encosta num cartão anterior da mesma coluna, e a seta que entra numa coluna passa abaixo do que já está nela
  const bottom = {};
  let y = TL.PADY;
  rows.forEach((r, i) => {
    const nx = rows[i + 1];
    let yy = Math.max(y, (bottom[r.c] ?? -1e9) + TL.VGAP);
    if (nx && nx.c !== r.c) yy = Math.max(yy, (bottom[nx.c] ?? -1e9) + 14 - r.h / 2);
    r.y = yy;
    bottom[r.c] = yy + r.h;
    y = nx && nx.c !== r.c ? yy + r.h / 2 + 26 : yy + r.h + TL.VGAP;
  });
  y = Math.max(...rows.map((r) => r.y + r.h)) + TL.VGAP;
  const W = colX(cols.length - 1) + NW + TL.PADX + 70, H = y + 10;
  const { svg, defs } = svgStart(W, H);
  graph = { g, svg };
  cols.forEach((c, i) => {
    const x = colX(i);
    svg.appendChild(el("rect", { x: x - 12, y: 8, width: NW + 24, height: H - 16, rx: 14, class: "col-band" }));
    svg.appendChild(el("text", { x: x + NW / 2, y: 30, "text-anchor": "middle", class: "stage-label" }, STAGE_NAMES[g.stages[c]] || g.stages[c]));
  });
  const edgeLayer = el("g", { class: "edges" }), nodeLayer = el("g", { class: "nodes" }), labelLayer = el("g", { class: "labels" });
  svg.append(edgeLayer, nodeLayer, labelLayer);
  rows.forEach((r, i) => {
    const n = node[r.species_id], nx = rows[i + 1];
    const first = i === 0, lastRow = i === rows.length - 1;
    nodeLayer.appendChild(drawCard(defs, n, r.x, r.y, r.lines, first ? t("tag_start") : lastRow ? targetTag(n) : "", " tl"));
    if (!nx) return;
    // seta: sai pela lateral na altura do meio do cartão e desce até o topo do próximo
    const key = edgeKey(r.species_id, nx.species_id), cy = r.y + r.h / 2;
    let dPath, lx;
    if (nx.c === r.c) {
      const x = r.x + NW / 2;
      dPath = `M${x},${r.y + r.h + 1} V${nx.y - 1}`;
      lx = x + 40;
    } else {
      const right = nx.c > r.c, x1 = right ? r.x + NW + 1 : r.x - 1, x2 = nx.x + NW / 2, rad = 16;
      dPath = `M${x1},${cy} H${x2 + (right ? -rad : rad)} Q${x2},${cy} ${x2},${cy + rad} V${nx.y - 1}`;
      lx = (x1 + x2) / 2;
    }
    const e = el("path", { d: dPath, class: `edge${r.action === "devolve" ? " down" : ""}`, "data-key": key, "marker-end": "url(#arr)" });
    edgeLayer.appendChild(e);
    edgeLayer.appendChild(el("path", { d: dPath, class: "edge-hit", "data-key": key }));
    const parts = [];
    if (r.cam_required > 0) parts.push([`CAM ${r.cam_required}`, "cam"]);
    if (Object.keys(r.training || {}).length) parts.push([`${parts.length ? " · " : ""}DigiFarm`, "train"]);
    if (parts.length) pill(labelLayer, lx, nx.c === r.c ? (r.y + r.h + nx.y) / 2 : cy, parts, "", key);
  });
  // colchete à direita das duas linhas de um ciclo, com "×N"
  rows.forEach((r, i) => {
    if (!r.loopFirst) return;
    const b = rows[i + 1], x = Math.max(r.x, b.x) + NW + 14, y1 = r.y + 6, y2 = b.y + b.h - 6;
    labelLayer.appendChild(el("path", { d: `M${x - 6},${y1} H${x} V${y2} H${x - 6}`, class: "loop-br" }));
    pill(labelLayer, x + 26, (y1 + y2) / 2, [[`↻ ${r.loop}×`, ""]], "count");
  });
  focusGraph(null);
}

// mostra o caminho no formato escolhido (linha do tempo ou mapa)
const VIEW = "dbo:path-view";
function drawPath(d) {
  let v = "timeline";
  try { v = localStorage.getItem(VIEW) || v; } catch { /* sem armazenamento */ }
  document.querySelectorAll("#path-view button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.view === v)));
  $("leg-map").hidden = v !== "map";
  $("leg-tl").hidden = v === "map";
  if (v === "map") drawGraph(d.graph); else drawTimeline(d);
}
$("path-view").addEventListener("click", (e) => {
  const b = e.target.closest("button[data-view]");
  if (!b || !last) return;
  try { localStorage.setItem(VIEW, b.dataset.view); } catch { /* sem armazenamento */ }
  drawPath(last.data);
});

function drawGraph(g) {
  const { NW, PADX } = GR;
  const { cols, pos, W: W0, H } = layoutGraph(g);
  let W = W0;  // cresce se um arco ou etiqueta passar da borda direita
  const { svg, defs } = svgStart();
  graph = { g, pos, svg };

  // faixa de fundo e título de cada coluna
  cols.forEach((c, i) => {
    const x = PADX + i * (NW + GR.GAP);
    svg.appendChild(el("rect", { x: x - 12, y: 8, width: NW + 24, height: H - 16, rx: 14, class: "col-band" }));
    svg.appendChild(el("text", { x: x + NW / 2, y: 30, "text-anchor": "middle", class: "stage-label" },
      STAGE_NAMES[g.stages[c]] || g.stages[c]));
  });

  // portas: cada seta ganha sua própria altura na lateral do nó, ordenadas pela altura do outro lado
  const sides = {};
  const port = (id, side, other, key) => ((sides[`${id}:${side}`] ||= []).push({ other, key }));
  const geo = {};
  for (const e of g.edges) {
    const a = pos[e.a], b = pos[e.b], key = edgeKey(e.a, e.b);
    if (a.c === b.c) {
      port(e.a, "r", e.b, key); port(e.b, "r", e.a, key);
    } else {
      const [l, r] = a.c < b.c ? [e.a, e.b] : [e.b, e.a];
      port(l, "r", r, key); port(r, "l", l, key);
    }
  }
  const portY = {};
  for (const [k, list] of Object.entries(sides)) {
    const id = k.split(":")[0], p = pos[id];
    list.sort((u, v) => (pos[u.other].y + pos[u.other].h / 2) - (pos[v.other].y + pos[v.other].h / 2));
    const step = list.length > 1 ? Math.min(12, (p.h - 18) / (list.length - 1)) : 0;
    list.forEach((u, i) => { portY[`${k}:${u.key}`] = p.y + p.h / 2 + (i - (list.length - 1) / 2) * step; });
  }

  // caixas já ocupadas (nós e etiquetas): as etiquetas fogem delas
  const boxes = g.nodes.map((n) => {
    const p = pos[n.id], tag = n.start || n.target ? 11 : 0;
    return { x: p.x - 9, y: p.y - 3 - tag, w: NW + 18, h: p.h + 6 + tag };  // folga lateral: pontas das setas
  });
  const overlap = (r) => boxes.reduce((s, b) => s + Math.max(0, Math.min(r.x + r.w, b.x + b.w) - Math.max(r.x, b.x))
    * Math.max(0, Math.min(r.y + r.h, b.y + b.h) - Math.max(r.y, b.y)), 0);

  const edgeLayer = el("g", { class: "edges" }), nodeLayer = el("g", { class: "nodes" }), labelLayer = el("g", { class: "labels" });
  svg.append(edgeLayer, nodeLayer, labelLayer);
  const labels = [];  // [{key, parts, cls, ts, at}] colocadas depois, quando os nós já ocupam o espaço

  for (const e of g.edges) {
    const a = pos[e.a], b = pos[e.b], key = edgeKey(e.a, e.b);
    const both = e.a_to_b > 0 && e.b_to_a > 0;
    let P;
    if (a.c === b.c) {
      // mesma coluna (Mode Change, por exemplo): arco pela direita
      const x = a.x + NW + 1, y1 = portY[`${e.a}:r:${key}`], y2 = portY[`${e.b}:r:${key}`];
      const R = Math.min(70, 30 + Math.abs(y2 - y1) * 0.12);
      P = [[x, y1], [x + R, y1], [x + R, y2], [x, y2]];
      W = Math.max(W, x + R + 16);
    } else {
      const ab = a.c < b.c;
      const x1 = ab ? a.x + NW + 1 : a.x - 1, x2 = ab ? b.x - 1 : b.x + NW + 1;
      const y1 = portY[`${e.a}:${ab ? "r" : "l"}:${key}`], y2 = portY[`${e.b}:${ab ? "l" : "r"}:${key}`];
      const k = Math.max(36, Math.abs(x2 - x1) * 0.5) * (ab ? 1 : -1);
      P = [[x1, y1], [x1 + k, y1], [x2 - k, y2], [x2, y2]];
    }
    const at = (t) => [0, 1].map((d) => (1 - t) ** 3 * P[0][d] + 3 * (1 - t) ** 2 * t * P[1][d] + 3 * (1 - t) * t * t * P[2][d] + t ** 3 * P[3][d]);
    const attrs = { d: `M${P[0]} C${P[1]} ${P[2]} ${P[3]}`, class: both ? "edge both" : "edge", "data-key": key };
    const marker = both ? "url(#arr-both)" : "url(#arr)";
    if (e.a_to_b) attrs["marker-end"] = marker;
    if (e.b_to_a) attrs["marker-start"] = marker;
    const path = el("path", attrs);
    path.appendChild(el("title", {}, describeEdge(e, g)));
    edgeLayer.appendChild(path);
    // área de toque/hover mais larga que a linha
    edgeLayer.appendChild(el("path", { d: attrs.d, class: "edge-hit", "data-key": key }));

    // ida e volta: conta as voltas completas; só ida: conta as vezes
    const times = Math.max(e.a_to_b, e.b_to_a);
    const lvParts = (ls, cam) => {
      const lo = Math.min(...ls), hi = Math.max(...ls);
      const p = [[lo === hi ? `${t("lv")} ${lo}` : `${t("lv")} ${lo}–${hi}`, ""]];
      if (cam > 0) p.push([` · CAM ${cam}`, "cam"]);
      return p;
    };
    // seta dentro da etiqueta quando há ida e volta: diz a qual sentido o nível se refere
    const dirGlyph = (from, to) => (pos[from].c === pos[to].c ? (pos[to].y > pos[from].y ? "↓" : "↑") : (pos[to].c > pos[from].c ? "→" : "←"));
    const near = (s) => [s, s - 0.08, s + 0.08, s - 0.15, s + 0.15, s - 0.22, s + 0.22];
    if (both) {
      labels.push({ key, at, ts: near(0.27), parts: [...lvParts(e.levels_a_to_b, e.cam_a_to_b), [` ${dirGlyph(e.a, e.b)}`, "dir"]] });
      labels.push({ key, at, ts: near(0.73), parts: [...lvParts(e.levels_b_to_a, e.cam_b_to_a), [` ${dirGlyph(e.b, e.a)}`, "dir"]] });
      if (times > 1) labels.push({ key, at, ts: [0.5, 0.42, 0.58, 0.35, 0.65], parts: [[`×${times}`, ""]], cls: "count" });
    } else {
      const [ls, cam] = e.a_to_b ? [e.levels_a_to_b, e.cam_a_to_b] : [e.levels_b_to_a, e.cam_b_to_a];
      const parts = lvParts(ls, cam);
      if (times > 1) parts.unshift([`×${times}  `, "times"]);
      // perto do Digimon de onde a seta sai
      labels.push({ key, at, ts: near(e.a_to_b ? 0.42 : 0.58), parts });
    }
  }

  for (const n of g.nodes) {
    const p = pos[n.id];
    nodeLayer.appendChild(drawCard(defs, n, p.x, p.y, [...new Set(n.learned || [])].map((x) => ({ skill: x })),
      n.start ? t("tag_start") : n.target ? targetTag(n) : ""));
  }

  // etiquetas: primeira posição ao longo da seta que não cobre nada; se nenhuma serve, a que cobre menos
  for (const L of labels) {
    const gl = el("g", { class: `elabel${L.cls ? " " + L.cls : ""}`, "data-key": L.key });
    const rect = el("rect", { rx: 9, height: 18 });
    const tx = el("text", { "dominant-baseline": "central", "text-anchor": "middle" });
    for (const [s, c] of L.parts) tx.appendChild(c ? el("tspan", { class: c }, s) : document.createTextNode(s));
    gl.append(rect, tx);
    labelLayer.appendChild(gl);
    let w;
    try { w = tx.getComputedTextLength(); } catch { w = 0; }
    if (!w) w = tx.textContent.length * 6.3;
    w += 14;
    let best = null;
    for (const s of L.ts) {
      if (s <= 0.04 || s >= 0.96) continue;
      const [cx, cy] = L.at(s);
      for (const dy of [0, -12, 12]) {
        const r = { x: cx - w / 2, y: cy + dy - 9, w, h: 18 };
        const o = overlap({ x: r.x - 2, y: r.y - 2, w: r.w + 4, h: r.h + 4 });
        if (!best || o < best.o) best = { r, cx, cy: cy + dy, o };
        if (o === 0) break;
      }
      if (best.o === 0) break;
    }
    const { r, cx, cy } = best;
    rect.setAttribute("x", r.x); rect.setAttribute("y", r.y); rect.setAttribute("width", w);
    tx.setAttribute("x", cx); tx.setAttribute("y", cy);
    boxes.push(r);
    W = Math.max(W, r.x + r.w + 10);
  }
  svg.querySelectorAll(".col-band").forEach((b) => b.setAttribute("height", H - 16));
  svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
  svg.setAttribute("width", W);
  svg.setAttribute("height", H);
  focusGraph(null);
}

// destaca um conjunto de nós e setas e apaga o resto; null = tudo normal (ou volta ao nó aberto)
function focusGraph(f) {
  if (!graph) return;
  const sel = !f && openNode ? { nodes: [openNode] } : f;
  const svg = graph.svg;
  svg.classList.toggle("focus", !!sel);
  if (!sel) { svg.querySelectorAll(".hl").forEach((x) => x.classList.remove("hl")); return; }
  const nodes = new Set(sel.nodes || []), keys = new Set(sel.edges || []);
  // um nó sozinho: também as setas dele e os vizinhos
  if (!sel.edges) {
    for (const e of graph.g.edges) {
      if (nodes.has(e.a) || nodes.has(e.b)) keys.add(edgeKey(e.a, e.b));
    }
    for (const k of keys) k.split("|").forEach((id) => nodes.add(id));
  }
  svg.querySelectorAll(".node").forEach((n) => n.classList.toggle("hl", nodes.has(n.dataset.id)));
  svg.querySelectorAll("[data-key]").forEach((x) => x.classList.toggle("hl", keys.has(x.dataset.key)));
}

// encurta o texto com "…" até caber na largura (o nó tem tamanho fixo)
function fit(textEl, w) {
  requestAnimationFrame(() => {
    let s = textEl.textContent;
    try {
      while (s.length > 3 && textEl.getComputedTextLength() > w) { s = s.slice(0, -1); textEl.textContent = s.trimEnd() + "…"; }
    } catch { /* fora da tela */ }
  });
}

function describeEdge(e, g) {
  const name = (id) => g.nodes.find((n) => n.id === id).name;
  const parts = [];
  const lv = (ls) => [...new Set(ls)].join(", ");
  if (e.a_to_b) parts.push(`${t("edge", { a: name(e.a), b: name(e.b), n: e.a_to_b, lv: lv(e.levels_a_to_b) })}${e.cam_a_to_b ? `, CAM ${e.cam_a_to_b}` : ""}`);
  if (e.b_to_a) parts.push(`${t("edge", { a: name(e.b), b: name(e.a), n: e.b_to_a, lv: lv(e.levels_b_to_a) })}${e.cam_b_to_a ? `, CAM ${e.cam_b_to_a}` : ""}`);
  return parts.join("\n");
}

// ---------- detalhes de um Digimon do caminho ----------
// A árvore inteira (requisitos, skills herdáveis, atributo) só é baixada no primeiro clique.
let openNode = null, openEl = null, evoData = null, evoLoading = null;
const loadEvo = () => (evoLoading ||= fetch(`/api/${GAME}/evolutions`).then((r) => r.json()).then((d) => (evoData = d)).catch(() => null));
const cap1 = (s) => (s ? s[0].toUpperCase() + s.slice(1) : "");

function reqHtml(sp) {
  const r = sp.requirements || {};
  const names = { level: t("lv"), abi: "ABI", cam: "CAM", hp: "HP", sp: "SP", atk: "ATK", def: "DEF", int: "INT", spd: "SPD" };
  const parts = Object.keys(names).filter((k) => r[k]).map((k) => (k === "cam" ? `<span class="cam-badge">CAM ${r[k]}</span>` : `${names[k]} ${r[k]}`));
  if (sp.special) parts.push(`<span class="badge">${t("req_special")}</span>`);
  return parts.length ? parts.join(" · ") : `<span class="muted">${t("no_reqs")}</span>`;
}

function nodePopHtml(id) {
  const n = graph.g.nodes.find((x) => x.id === id);
  const sp = evoData?.species?.[id];
  const steps = (last?.data.steps || []).filter((s) => (s.kind === "loop" ? s.steps : [s]).some((x) => x.species_id === id));
  const learned = new Set(n.learned || []), wanted = new Set(last?.form.skills || []);
  const facts = [STAGE_NAMES[n.stage] || n.stage];
  if (sp?.attribute) facts.push(cap1(sp.attribute));
  if (sp?.type) facts.push(cap1(sp.type));
  const role = n.target ? `<span class="pop-role target">${n.final_abi != null ? t("tag_target_abi", { x: n.final_abi }) : t("tag_target")}</span>`
    : n.start ? `<span class="pop-role start">${t("tag_start")}</span>` : "";
  const tree = `${R.tree}#${encodeURIComponent(n.name)}`;
  let body = `<h4>${t("pop_on_path")}</h4><ol class="pop-steps">${steps.map(stepHtml).join("")}</ol>`;
  if (sp) {
    if (!n.start) body += `<h4>${t("to_evolve", { x: esc(n.name) })}</h4><p class="pop-req">${reqHtml(sp)}</p>`;
    if (sp.skills.length) {
      body += `<h4>${t("skills_h", { n: sp.skills.length })}</h4><ul class="pop-skills">${sp.skills.map(([s, lv]) =>
        `<li class="${learned.has(s) ? "got" : wanted.has(s) ? "want" : ""}"><span class="sname">${skillIcon(s)}${esc(s)}</span>`
        + `<span class="muted">${t("lv")} ${lv}</span></li>`).join("")}</ul>`;
    }
  } else {
    body += `<p class="muted"><span class="spinner"></span>${t("tree_loading")}</p>`;
  }
  return `<div class="pop-head">
      ${icon(id, "dicon pop-ic")}
      <div class="pop-title"><b>${esc(n.name)}</b><span class="muted">${facts.map(esc).join(" · ")}</span>${role}</div>
      <button type="button" class="pop-x" aria-label="${esc(t("pop_close"))}">×</button>
    </div>
    <div class="pop-body">${body}</div>
    <div class="pop-foot jump">
      <a class="pick" href="${tree}" data-tree>${t("pop_tree")}</a>
      <a href="${R.skills}?digimon=${encodeURIComponent(n.name)}">${t("recommend_skills")}</a>
    </div>`;
}

function placeNodePop() {
  const pop = $("node-pop");
  if (pop.hidden || !openNode) return;
  if (sheet.matches) { pop.style.left = pop.style.top = ""; return; }
  const box = $("graph-box").getBoundingClientRect();
  const nb = (openEl?.isConnected ? openEl : graph.svg.querySelector(`.node[data-id="${CSS.escape(openNode)}"]`)).querySelector(".nbox").getBoundingClientRect();
  const pw = pop.offsetWidth, gap = 14;
  let left = nb.right - box.left + gap;
  if (left + pw > box.width - 4) left = nb.left - box.left - gap - pw;  // não cabe à direita: vai para a esquerda
  left = Math.max(4, Math.min(left, box.width - pw - 4));
  // de preferência alinhado ao nó; sobe se for passar do fim da tela
  const top = Math.max(4, Math.min(nb.top - box.top - 8, innerHeight - 12 - pop.offsetHeight - box.top));
  pop.style.left = `${left}px`;
  pop.style.top = `${top}px`;
}

function openNodePop(id, elem) {
  if (!graph) return;
  openNode = id;
  openEl = elem;
  const pop = $("node-pop");
  const fill = () => { if (openNode === id) { pop.innerHTML = nodePopHtml(id); placeNodePop(); } };
  fill();
  pop.hidden = false;
  placeNodePop();
  graph.svg.querySelectorAll(".node").forEach((n) => n.classList.toggle("sel", n === elem));
  focusGraph(null);
  if (!evoData) loadEvo().then(fill);
  if (sheet.matches) pop.querySelector(".pop-x").focus({ preventScroll: true });
}

function closeNodePop() {
  const pop = $("node-pop");
  if (!pop) return;
  const was = openNode;
  openNode = null;
  pop.hidden = true;
  if (graph) {
    graph.svg.querySelectorAll(".node.sel").forEach((n) => n.classList.remove("sel"));
    focusGraph(null);
    if (was && openEl?.isConnected) openEl.focus({ preventScroll: true });
  }
  openEl = null;
}

const sheet = matchMedia("(max-width: 640px)");
$("graph").addEventListener("click", (e) => {
  const n = e.target.closest(".node");
  if (n) { if (openEl === n) closeNodePop(); else openNodePop(n.dataset.id, n); }
});
$("graph").addEventListener("keydown", (e) => {
  const n = e.target.closest(".node");
  if (n && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); openNodePop(n.dataset.id, n); }
});
$("graph").addEventListener("mouseover", (e) => {
  const n = e.target.closest(".node"), k = e.target.closest("[data-key]");
  if (n) focusGraph({ nodes: [n.dataset.id] });
  else if (k) focusGraph({ edges: [k.dataset.key], nodes: k.dataset.key.split("|") });
});
$("graph").addEventListener("mouseleave", () => focusGraph(null));
$("graph").addEventListener("focusin", (e) => { const n = e.target.closest(".node"); if (n) focusGraph({ nodes: [n.dataset.id] }); });
$("graph").addEventListener("focusout", () => focusGraph(null));
$("node-pop").addEventListener("click", (e) => {
  if (e.target.closest(".pop-x")) closeNodePop();
  // abrir a árvore: o caminho fica guardado na aba e volta quando o otimizador abrir de novo
  if (e.target.closest("[data-tree]")) saveLast();
});
document.addEventListener("keydown", (e) => { if (e.key === "Escape" && openNode) closeNodePop(); });
document.addEventListener("click", (e) => {
  if (openNode && !e.target.closest("#node-pop") && !e.target.closest("#graph .node")) closeNodePop();
});
$("graph-wrap").addEventListener("scroll", placeNodePop, { passive: true });
window.addEventListener("resize", placeNodePop);

// passar o mouse num passo destaca a troca dele no grafo
$("steps").addEventListener("mouseover", (e) => {
  const li = e.target.closest("li[data-keys]");
  if (li) focusGraph({ edges: li.dataset.keys.split(" ").filter(Boolean), nodes: li.dataset.nodes.split(" ") });
});
$("steps").addEventListener("mouseleave", () => focusGraph(null));

// ---------- builds salvas (localStorage) ----------
const STORE = `dbo:builds:${GAME}`;
const loadBuilds = () => { try { return JSON.parse(localStorage.getItem(STORE)) || []; } catch { return []; } };
const storeBuilds = (b) => localStorage.setItem(STORE, JSON.stringify(b));

function defaultName(f, d) {
  const n = f.skills.length;
  const sk = n ? t(n > 1 ? "name_skills_n" : "name_skills_1", { n }) : t("name_no_skills");
  const how = f.mode === "battles" ? t("name_battles", { n: fmt(d.battles) }) : `${fmt(d.total_exp)} EXP`;
  return `${f.target} · ABI ${d.final_abi} · ${sk} · ${how}`;
}

// id do alvo: o último passo do resultado salvo; builds antigas, pelo nome
function buildTargetId(x) {
  const st = x.result?.steps, last = st?.[st.length - 1];
  return last?.species_id || speciesId.get(x.form?.target);
}

function renderBuilds() {
  const b = loadBuilds();
  $("saved").hidden = b.length === 0;
  $("builds").innerHTML = b.map((x, i) => `<li>
      ${icon(buildTargetId(x), "dicon dicon-lg") || '<span class="dicon dicon-lg"></span>'}
      <span class="build-txt">
        <button type="button" class="link" data-open="${i}" title="${esc(t("open_saved"))}">${esc(x.name)}</button>
        <span class="muted">${new Date(x.saved_at).toLocaleString(I18N.locale, { dateStyle: "short", timeStyle: "short" })}</span>
      </span>
      <button type="button" class="del" data-del="${i}" aria-label="${esc(t("delete", { x: x.name }))}">×</button>
    </li>`).join("");
}

$("save-form").addEventListener("submit", (e) => {
  e.preventDefault();
  if (!last) return;
  const name = $("save-name").value.trim() || defaultName(last.form, last.data);
  const b = loadBuilds();
  const i = b.findIndex((x) => x.name === name);  // mesmo nome = substitui
  const entry = { name, saved_at: Date.now(), form: last.form, result: last.data };
  if (i >= 0) b[i] = entry; else b.unshift(entry);
  try { storeBuilds(b); } catch (err) { $("save-msg").textContent = t("storage_full"); return; }
  $("save-msg").textContent = t(i >= 0 ? "build_updated" : "build_saved");
  renderBuilds();
});

$("builds").addEventListener("click", (e) => {
  const b = loadBuilds();
  const { open, del } = e.target.dataset;
  if (open !== undefined) {
    const x = b[+open];
    writeForm(x.form);
    last = { form: x.form, data: x.result };
    render(x.result);
    $("save-name").value = x.name;
    $("save-msg").textContent = t("build_opened", { d: new Date(x.saved_at).toLocaleString(I18N.locale) });
  } else if (del !== undefined) {
    b.splice(+del, 1);
    storeBuilds(b);
    renderBuilds();
  }
});

// ---------- configurações avançadas, rascunho e links ----------
const DEFAULTS = { cam_max: 0, mode: "battles", exp_per_battle: 45000, step_cost: 0, count_target_leveling: false, start: "", start_abi: 0, special_kinds: [] };
const DRAFT = "dbo:draft";
// "já completei o Hacker's Memory" vale para todas as visitas, não só para esta aba
const HM = "dbo:hackers_memory";

// Resumo das configurações avançadas que fogem do padrão, para mostrar com o bloco fechado.
function updateAdvanced() {
  const f = readForm();
  const parts = [];
  if (f.mode !== "battles") parts.push(t("adv_min_exp"));
  else if (f.exp_per_battle !== DEFAULTS.exp_per_battle) parts.push(t("adv_epb", { x: fmt(f.exp_per_battle) }));
  if (f.cam_max !== DEFAULTS.cam_max) parts.push(t("adv_cam", { x: f.cam_max }));
  if (f.step_cost !== (f.mode === "battles" ? 0 : 1000)) parts.push(t("adv_cost", { x: fmt(f.step_cost) }));
  if (f.count_target_leveling) parts.push(t("adv_count"));
  if (f.start) parts.push(t("adv_start", { x: f.start }));
  if (f.start_abi) parts.push(t("adv_abi", { x: f.start_abi }));
  if (f.special_kinds.length) {
    parts.push(t("adv_special", { x: f.special_kinds.map((k) => t(`adv_sp_${k}`)).join("/") }));
  }
  if (f.hackers_memory) parts.push(t("adv_hm"));
  $("adv-sum").textContent = parts.length ? parts.join(", ") : t("adv_sum");
  $("adv-sum").classList.toggle("on", parts.length > 0);
}

function updateLinks() {
  const tg = $("target").value.trim();
  const known = tg && speciesNames.has(tg);
  $("suggest-skills").href = known ? `${R.skills}?digimon=${encodeURIComponent(tg)}` : R.skills;
  $("suggest-skills").querySelector("b").textContent = known ? t("suggest_for", { x: tg }) : t("suggest");
}

// O rascunho fica na aba: ir à árvore ou às skills e voltar não perde o que foi preenchido.
function saveDraft() {
  try {
    sessionStorage.setItem(DRAFT, JSON.stringify(readForm()));
    localStorage.setItem(HM, $("hackers_memory").checked ? "1" : "0");
  } catch { /* sem armazenamento */ }
  syncSpecial();
  updateAdvanced();
  updateLinks();
}

$("form").addEventListener("input", saveDraft);
$("form").addEventListener("change", saveDraft);
$("skill-chips").addEventListener("click", saveDraft);
$("add-skill").addEventListener("click", saveDraft);

$("example").addEventListener("click", () => {
  writeForm({ ...DEFAULTS, target: "Lilithmon", target_abi: 200,
    skills: ["Acceleration Boost", "Mental Charge", "Safety Guard", "Spirit Drain"] });
  saveDraft();
  $("form").requestSubmit();
});

renderChips();
renderBuilds();
try { $("hackers_memory").checked = localStorage.getItem(HM) === "1"; } catch { /* sem armazenamento */ }
syncSpecial();
try { const d = JSON.parse(sessionStorage.getItem(DRAFT)); if (d) writeForm(d); } catch { /* ignora */ }
// marcado só em parte: mostra os tipos para ficar claro o que está valendo
if ($("allow_special").indeterminate) showTypes(true);

// vindo da árvore de evoluções: /otimizador?alvo=Lilithmon
// vindo da recomendação de skills: /otimizador?alvo=Lilithmon&skills=Spirit Drain|Acceleration Boost
// vindo de "Onde upar": /otimizador?epb=45000&lugar=Kowloon Lv. 5
const params = new URLSearchParams(location.search);
const alvo = params.get("alvo");
if (alvo) { $("target").value = alvo; $("target").focus(); }
const qsk = params.get("skills");
if (qsk) { skills.splice(0, skills.length, ...qsk.split("|").filter(Boolean)); renderChips(); }
const epb = +params.get("epb");
if (epb > 0) {
  document.querySelector("input[name=mode][value=battles]").checked = true;
  $("battle-wrap").hidden = false;
  if ($("step_cost").value === "1000") $("step_cost").value = "0";
  $("exp_per_battle").value = epb;
  const lugar = params.get("lugar");
  if (lugar) $("epb-src").innerHTML = t("epb_from", { x: esc(lugar), url: R.grind });
  $("adv").open = true;
  // mostra onde o valor entrou: rola até o campo e destaca por um instante
  requestAnimationFrame(() => {
    $("battle-wrap").scrollIntoView({ block: "center" });
    $("exp_per_battle").classList.add("flash");
    setTimeout(() => $("exp_per_battle").classList.remove("flash"), 2400);
  });
}
// sem parâmetros (voltando da árvore, por exemplo): mostra de novo o último caminho calculado nesta aba
if (!alvo && !qsk && !(epb > 0)) restoreLast();
if (params.toString()) history.replaceState(null, "", location.pathname);
saveDraft();
loadLists().then(() => { updateLinks(); renderBuilds(); });
