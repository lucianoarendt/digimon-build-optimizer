const GAME = "cyber_sleuth_ce";
const $ = (id) => document.getElementById(id);
const fmt = (n) => n.toLocaleString("pt-BR");
const STAGE_NAMES = { baby: "Baby", in_training: "In-Training", rookie: "Rookie", champion: "Champion",
  ultimate: "Ultimate", mega: "Mega", ultra: "Ultra" };
const STAT = { hp: "HP", sp: "SP", atk: "ATK", def: "DEF", int: "INT", spd: "SPD" };
const skills = [];
let speciesNames = new Set(), skillNames = new Set();

async function loadLists() {
  const [sp, sk] = await Promise.all([
    fetch(`/api/${GAME}/species`).then((r) => r.json()),
    fetch(`/api/${GAME}/skills`).then((r) => r.json()),
  ]);
  speciesNames = new Set(sp.map((s) => s.name));
  skillNames = new Set(sk);
  $("species-list").innerHTML = sp.map((s) => `<option value="${esc(s.name)}" label="${esc(s.name)} · ${STAGE_NAMES[s.stage] || s.stage}"></option>`).join("");
  $("skill-list").innerHTML = sk.map((s) => `<option value="${esc(s)}">`).join("");
}

function esc(s) {
  return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function renderChips() {
  $("skill-chips").innerHTML = skills.map((s, i) =>
    `<span class="chip">${esc(s)}<button type="button" aria-label="Remover ${esc(s)}" data-i="${i}">×</button></span>`).join("");
}

function addSkill() {
  const v = $("skill-input").value.trim();
  if (!v) return;
  if (!skillNames.has(v)) { alertStatus(`Skill não encontrada: ${v}`); return; }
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

// sem caminho: oferece liberar evoluções com item/quest/DNA e recalcula na hora
function semCaminho(form) {
  if (form.allow_special) { alertStatus("Nenhum caminho encontrado com essas regras."); return; }
  alertStatus(`<div class="sem-caminho"><p><b>Nenhum caminho encontrado com essas regras.</b></p>`
    + `<p class="muted">Isso costuma acontecer quando o alvo, ou alguém no caminho até ele, só digievolui com um item, `
    + `uma quest ou DNA (juntar dois Digimon). Liberar essas evoluções provavelmente resolve.</p>`
    + `<button type="button" class="primary" id="liberar-special">Aceitar evoluções com item, quest ou DNA e recalcular</button></div>`);
  $("liberar-special").onclick = () => {
    $("allow_special").checked = true;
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
    allow_special: $("allow_special").checked,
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
  $("allow_special").checked = !!f.allow_special;
}

let last = null;  // {form, data} do último resultado mostrado

$("form").addEventListener("submit", async (e) => {
  e.preventDefault();
  if ($("skill-input").value.trim()) addSkill();
  const form = readForm();
  const target = form.target;
  if (!speciesNames.has(target)) { alertStatus(`Digimon não encontrado: ${esc(target)}`); return; }
  const battles = form.mode === "battles";
  const body = {
    target, skills: form.skills,
    target_abi: form.target_abi,
    cam_max: form.cam_max,
    start: form.start ? [form.start] : [],
    start_abi: form.start_abi,
    step_cost: form.step_cost,
    exp_per_battle: battles ? form.exp_per_battle : 0,
    allow_special: form.allow_special,
    count_target_leveling: form.count_target_leveling,
  };
  $("go").disabled = true;
  alertStatus(`<span class="spinner"></span>Calculando… buscas grandes levam até uns 20 segundos.`);
  if (window.Perseguicao && window.gsap) perseguicao = Perseguicao.iniciar($("status"));
  try {
    const r = await fetch(`/api/${GAME}/optimize`, {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
    });
    const data = await r.json();
    if (!r.ok) { alertStatus(`Erro: ${esc(data.detail ?? r.statusText)}`); return; }
    if (!data.found) { semCaminho(form); return; }
    last = { form, data };
    render(data);
    $("save-name").value = defaultName(form, data);
    toOutput("result");
  } catch (err) {
    alertStatus(`Erro de conexão: ${esc(err.message)}`);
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
    d.battles != null ? [fmt(d.battles), "batalhas"] : null,
    [fmt(d.total_exp), "EXP total"],
    [fmt(d.transformations), "trocas de espécie"],
    [d.final_abi, "ABI final"],
    [d.cam_used, "maior CAM exigido"],
    [`${d.seconds}s`, "tempo da busca"],
  ].filter(Boolean);
  $("summary").innerHTML = stats.map(([v, l]) => `<div class="stat"><b>${v}</b><span>${l}</span></div>`).join("")
    + d.warnings.map((w) => `<p class="warn">${esc(w)}</p>`).join("");
  const alvo = encodeURIComponent(last.form.target);
  $("jump").innerHTML = `<a href="/arvore#${alvo}">Ver ${esc(last.form.target)} na árvore</a>`
    + `<a href="/skills?digimon=${alvo}">Recomendar skills</a>`;
  $("steps").innerHTML = d.steps.map(stepHtml).join("");
  drawGraph(d.graph);
}

function stepText(s) {
  let t = s.level === 1 ? `<b>${esc(s.species)}</b> no nível 1` : `<b>${esc(s.species)}</b> até nível <b>${s.level}</b> (${fmt(s.exp)} EXP)`;
  if (s.action === "finish" && s.exp === 0 && s.level > 1) t = `<b>${esc(s.species)}</b> upando normalmente até o nível ${s.level} <span class="muted">(EXP não contada)</span>`;
  if (s.learned.length) t += `, <span class="learn">aprende ${s.learned.map(esc).join(", ")}</span>`;
  if (s.action === "finish") return t + ". Pronto!";
  t += `, ${s.action === "evolve" ? "digievolui" : "devolve"} para <b>${esc(s.to)}</b>`;
  if (s.cam_required > 0) t += ` <span class="cam-badge">CAM ${s.cam_required}</span>`;
  return t;
}

function stepHtml(s) {
  if (s.kind === "loop") {
    const [a, b] = s.steps;
    return `<li class="loop">Repita <b>${s.repeat}x</b>: ${stepText(a)}; ${stepText(b)}. `
      + `<span class="muted">${fmt(s.exp)} EXP no total, ABI fica ${s.abi_after}.</span></li>`;
  }
  let t = stepText(s);
  if (s.action !== "finish") {
    t += `. <span class="muted">ABI ${s.abi_after}, nível máx. ${s.max_level_after}</span>`;
  }
  const tr = Object.entries(s.training || {});
  if (tr.length) t += `<br><span class="train">Treino no DigiFarm antes de digievoluir: ${tr.map(([k, v]) => `${STAT[k]} +${v}`).join(", ")}</span>`;
  return `<li>${t}</li>`;
}

// ---------- grafo ----------
const NS = "http://www.w3.org/2000/svg";
function el(tag, attrs = {}, text) {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  if (text !== undefined) e.textContent = text;
  return e;
}

function drawGraph(g) {
  const svg = $("graph");
  svg.innerHTML = "";
  const NW = 150, NH = 40, COLW = 240, ROWH = 74, PADX = 24, PADY = 44;
  const cols = [...new Set(g.nodes.map((n) => n.stage_index))].sort((a, b) => a - b);
  const colOf = Object.fromEntries(cols.map((c, i) => [c, i]));
  const rowsUsed = {};
  const pos = {};
  for (const n of g.nodes) {
    const c = colOf[n.stage_index];
    const r = rowsUsed[c] = (rowsUsed[c] ?? -1) + 1;
    pos[n.id] = { x: PADX + c * COLW, y: PADY + r * ROWH, c };
  }
  const maxRows = Math.max(...Object.values(rowsUsed)) + 1;
  const W = PADX * 2 + (cols.length - 1) * COLW + NW;
  const H = PADY + maxRows * ROWH + 10;
  svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
  svg.setAttribute("width", W);
  svg.setAttribute("height", H);

  const defs = el("defs");
  for (const [id, cls] of [["arr", "muted"], ["arr-both", "accent"]]) {
    const m = el("marker", { id, viewBox: "0 0 10 10", refX: 9, refY: 5, markerWidth: 7, markerHeight: 7, orient: "auto-start-reverse" });
    m.appendChild(el("path", { d: "M0,0 L10,5 L0,10 z", fill: `var(--${cls})` }));
    defs.appendChild(m);
  }
  svg.appendChild(defs);

  cols.forEach((c, i) => {
    svg.appendChild(el("text", { x: PADX + i * COLW + NW / 2, y: 22, "text-anchor": "middle", class: "stage-label" },
      STAGE_NAMES[g.stages[c]] || g.stages[c]));
  });

  // ponto na borda do retângulo, na direção de (dx, dy)
  const border = (p, dx, dy) => {
    const cx = p.x + NW / 2, cy = p.y + NH / 2;
    const sx = dx === 0 ? Infinity : (NW / 2) / Math.abs(dx);
    const sy = dy === 0 ? Infinity : (NH / 2) / Math.abs(dy);
    const s = Math.min(sx, sy);
    return [cx + dx * s, cy + dy * s];
  };

  const labels = [];
  for (const e of g.edges) {
    const a = pos[e.a], b = pos[e.b];
    const both = e.a_to_b > 0 && e.b_to_a > 0;
    const ax = a.x + NW / 2, ay = a.y + NH / 2, bx = b.x + NW / 2, by = b.y + NH / 2;
    const len = Math.hypot(bx - ax, by - ay) || 1;
    const [dx, dy] = [(bx - ax) / len, (by - ay) / len];
    const [x1, y1] = border(a, dx, dy);
    const [x2, y2] = border(b, -dx, -dy);
    // curva leve para não esconder arestas que passam por trás de outros nós
    const bend = a.c === b.c ? 60 : 18;
    const mx = (x1 + x2) / 2 - dy * bend, my = (y1 + y2) / 2 + dx * bend;
    const attrs = { d: `M${x1},${y1} Q${mx},${my} ${x2},${y2}`, class: both ? "edge both" : "edge" };
    const marker = both ? "url(#arr-both)" : "url(#arr)";
    if (e.a_to_b) attrs["marker-end"] = marker;
    if (e.b_to_a) attrs["marker-start"] = marker;
    const path = el("path", attrs);
    const title = el("title", {}, describeEdge(e, g));
    path.appendChild(title);
    svg.appendChild(path);
    // ida e volta: conta as voltas completas; só ida: conta as vezes
    const times = Math.max(e.a_to_b, e.b_to_a);
    const at = (t) => [(1 - t) ** 2 * x1 + 2 * (1 - t) * t * mx + t * t * x2, (1 - t) ** 2 * y1 + 2 * (1 - t) * t * my + t * t * y2];
    if (times > 1) {
      const [lx, ly] = at(0.5);
      svg.appendChild(el("text", { x: lx, y: ly - 6, "text-anchor": "middle", class: "count" }, `×${times}`));
    }
    // nível a atingir antes de trocar, perto do Digimon de onde sai
    const lvl = (ls, cam, t) => {
      if (!ls.length) return;
      const [lx, ly] = at(t);
      const lo = Math.min(...ls), hi = Math.max(...ls);
      const tx = el("text", { x: lx, y: ly + 12, "text-anchor": "middle", class: "lvl" }, lo === hi ? `Nv ${lo}` : `Nv ${lo}–${hi}`);
      if (cam > 0) {
        const c = el("tspan", { class: "cam" }, ` · CAM ${cam}`);
        tx.appendChild(c);
      }
      labels.push(tx);  // desenhados depois dos nós, por cima
    };
    lvl(e.levels_a_to_b, e.cam_a_to_b, 0.3);
    lvl(e.levels_b_to_a, e.cam_b_to_a, 0.7);
  }

  for (const n of g.nodes) {
    const p = pos[n.id];
    const gEl = el("g", { class: `node${n.start ? " start" : ""}${n.target ? " target" : ""}` });
    gEl.appendChild(el("rect", { x: p.x, y: p.y, width: NW, height: NH, rx: 8, fill: `var(--stage${n.stage_index})` }));
    gEl.appendChild(el("text", { x: p.x + NW / 2, y: p.y + (n.learned ? 17 : 25), "text-anchor": "middle", "font-weight": 600 }, n.name));
    if (n.learned) {
      gEl.appendChild(el("text", { x: p.x + NW / 2, y: p.y + 32, "text-anchor": "middle", class: "skill" }, "+ " + [...new Set(n.learned)].join(", ")));
    }
    if (n.final_abi != null) {
      svg.appendChild(el("text", { x: p.x + NW / 2, y: p.y + NH + 14, "text-anchor": "middle", class: "lvl" }, `ABI final ${n.final_abi}`));
    }
    gEl.appendChild(el("title", {}, n.name + (n.learned ? `\nAprende: ${[...new Set(n.learned)].join(", ")}` : "")));
    svg.appendChild(gEl);
  }
  labels.forEach((t) => svg.appendChild(t));
}

function describeEdge(e, g) {
  const name = (id) => g.nodes.find((n) => n.id === id).name;
  const parts = [];
  const lv = (ls) => [...new Set(ls)].join(", ");
  if (e.a_to_b) parts.push(`${name(e.a)} → ${name(e.b)}: ${e.a_to_b}x, no nível ${lv(e.levels_a_to_b)}${e.cam_a_to_b ? `, CAM ${e.cam_a_to_b}` : ""}`);
  if (e.b_to_a) parts.push(`${name(e.b)} → ${name(e.a)}: ${e.b_to_a}x, no nível ${lv(e.levels_b_to_a)}${e.cam_b_to_a ? `, CAM ${e.cam_b_to_a}` : ""}`);
  return parts.join("\n");
}

// ---------- builds salvas (localStorage) ----------
const STORE = `dbo:builds:${GAME}`;
const loadBuilds = () => { try { return JSON.parse(localStorage.getItem(STORE)) || []; } catch { return []; } };
const storeBuilds = (b) => localStorage.setItem(STORE, JSON.stringify(b));

function defaultName(f, d) {
  const sk = f.skills.length ? `${f.skills.length} skill${f.skills.length > 1 ? "s" : ""}` : "sem skills";
  const how = f.mode === "battles" ? `${fmt(d.battles)} batalhas` : `${fmt(d.total_exp)} EXP`;
  return `${f.target} · ABI ${d.final_abi} · ${sk} · ${how}`;
}

function renderBuilds() {
  const b = loadBuilds();
  $("saved").hidden = b.length === 0;
  $("builds").innerHTML = b.map((x, i) => `<li>
      <button type="button" class="link" data-open="${i}" title="Abrir sem recalcular">${esc(x.name)}</button>
      <span class="muted">${new Date(x.saved_at).toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" })}</span>
      <button type="button" class="del" data-del="${i}" aria-label="Apagar ${esc(x.name)}">×</button>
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
  try { storeBuilds(b); } catch (err) { $("save-msg").textContent = "Não coube no armazenamento do navegador."; return; }
  $("save-msg").textContent = i >= 0 ? "Build atualizada." : "Build salva.";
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
    $("save-msg").textContent = `Aberta: salva em ${new Date(x.saved_at).toLocaleString("pt-BR")}.`;
  } else if (del !== undefined) {
    b.splice(+del, 1);
    storeBuilds(b);
    renderBuilds();
  }
});

// ---------- configurações avançadas, rascunho e links ----------
const DEFAULTS = { cam_max: 0, mode: "battles", exp_per_battle: 45000, step_cost: 0, count_target_leveling: false, start: "", start_abi: 0, allow_special: false };
const DRAFT = "dbo:draft";

// Resumo das configurações avançadas que fogem do padrão, para mostrar com o bloco fechado.
function updateAdvanced() {
  const f = readForm();
  const parts = [];
  if (f.mode !== "battles") parts.push("minimiza EXP total");
  else if (f.exp_per_battle !== DEFAULTS.exp_per_battle) parts.push(`batalhas de ${fmt(f.exp_per_battle)} EXP`);
  if (f.cam_max !== DEFAULTS.cam_max) parts.push(`CAM até ${f.cam_max}`);
  if (f.step_cost !== (f.mode === "battles" ? 0 : 1000)) parts.push(`troca custa ${fmt(f.step_cost)}`);
  if (f.count_target_leveling) parts.push("conta o alvo");
  if (f.start) parts.push(`começa em ${f.start}`);
  if (f.start_abi) parts.push(`ABI atual ${f.start_abi}`);
  if (f.allow_special) parts.push("item/quest/DNA");
  $("adv-sum").textContent = parts.length ? parts.join(", ") : "CAM, batalhas, Digimon inicial";
  $("adv-sum").classList.toggle("on", parts.length > 0);
}

function updateLinks() {
  const t = $("target").value.trim();
  const known = t && speciesNames.has(t);
  $("suggest-skills").href = known ? `/skills?digimon=${encodeURIComponent(t)}` : "/skills";
  $("suggest-skills").querySelector("b").textContent = known ? `Sugerir skills para ${t}` : "Sugerir skills";
}

// O rascunho fica na aba: ir à árvore ou às skills e voltar não perde o que foi preenchido.
function saveDraft() {
  try { sessionStorage.setItem(DRAFT, JSON.stringify(readForm())); } catch { /* sem armazenamento */ }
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
try { const d = JSON.parse(sessionStorage.getItem(DRAFT)); if (d) writeForm(d); } catch { /* ignora */ }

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
  if (lugar) $("epb-src").innerHTML = `Média de ${esc(lugar)}. <a href="/onde-upar">Trocar o lugar</a>`;
  $("adv").open = true;
  // mostra onde o valor entrou: rola até o campo e destaca por um instante
  requestAnimationFrame(() => {
    $("battle-wrap").scrollIntoView({ block: "center" });
    $("exp_per_battle").classList.add("flash");
    setTimeout(() => $("exp_per_battle").classList.remove("flash"), 2400);
  });
}
if (params.toString()) history.replaceState(null, "", location.pathname);
saveDraft();
loadLists().then(() => updateLinks());
