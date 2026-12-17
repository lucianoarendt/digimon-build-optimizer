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
  drawGraph(d.graph);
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
    return `<li class="loop">${t("step_repeat", { n: s.repeat })}${stepText(a)}; ${stepText(b)}. `
      + `<span class="muted">${t("step_loop_total", { exp: fmt(s.exp), abi: s.abi_after })}</span></li>`;
  }
  let h = stepText(s);
  if (s.action !== "finish") {
    h += `. <span class="muted">${t("step_after", { abi: s.abi_after, max: s.max_level_after })}</span>`;
  }
  const tr = Object.entries(s.training || {});
  if (tr.length) h += `<br><span class="train">${t("step_train", { x: tr.map(([k, v]) => `${STAT[k]} +${v}`).join(", ") })}</span>`;
  return `<li>${h}</li>`;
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
  const NW = 176, NH = 46, COLW = 260, ROWH = 80, PADX = 24, PADY = 44, IC = 34;
  const cols = [...new Set(g.nodes.map((n) => n.stage_index))].sort((a, b) => a - b);
  const colOf = Object.fromEntries(cols.map((c, i) => [c, i]));
  // cada skill aprendida ganha uma linha no nó: nós com 2+ skills ficam mais altos
  const SKL = 13, nskills = (n) => new Set(n.learned || []).size;
  const nodeH = (n) => (nskills(n) > 1 ? NH - SKL + nskills(n) * SKL : NH);
  const colY = {};
  const pos = {};
  for (const n of g.nodes) {
    const c = colOf[n.stage_index];
    const y = colY[c] ?? PADY, h = nodeH(n);
    pos[n.id] = { x: PADX + c * COLW, y, c, h };
    colY[c] = y + h + (ROWH - NH);
  }
  const W = PADX * 2 + (cols.length - 1) * COLW + NW;
  const H = Math.max(...Object.values(colY)) + 10;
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
    const cx = p.x + NW / 2, cy = p.y + p.h / 2;
    const sx = dx === 0 ? Infinity : (NW / 2) / Math.abs(dx);
    const sy = dy === 0 ? Infinity : (p.h / 2) / Math.abs(dy);
    const s = Math.min(sx, sy);
    return [cx + dx * s, cy + dy * s];
  };

  const labels = [];
  for (const e of g.edges) {
    const a = pos[e.a], b = pos[e.b];
    const both = e.a_to_b > 0 && e.b_to_a > 0;
    const ax = a.x + NW / 2, ay = a.y + a.h / 2, bx = b.x + NW / 2, by = b.y + b.h / 2;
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
    const lvl = (ls, cam, frac) => {
      if (!ls.length) return;
      const [lx, ly] = at(frac);
      const lo = Math.min(...ls), hi = Math.max(...ls);
      const tx = el("text", { x: lx, y: ly + 12, "text-anchor": "middle", class: "lvl" }, lo === hi ? `${t("lv")} ${lo}` : `${t("lv")} ${lo}–${hi}`);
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
    gEl.appendChild(el("rect", { x: p.x, y: p.y, width: NW, height: p.h, rx: 8, fill: `var(--stage${n.stage_index})` }));
    // ícone à esquerda, recortado com cantos arredondados
    const pad = (NH - IC) / 2, clip = `clip-${n.id}`;
    const cp = el("clipPath", { id: clip });
    cp.appendChild(el("rect", { x: p.x + pad, y: p.y + pad, width: IC, height: IC, rx: 6 }));
    defs.appendChild(cp);
    {
      const im = el("image", { href: iconUrl(n.id), x: p.x + pad, y: p.y + pad, width: IC, height: IC, "clip-path": `url(#${clip})`, class: "nicon" });
      im.addEventListener("error", () => im.remove());
      gEl.appendChild(im);
    }
    const tx = p.x + pad + IC + 8, tw = NW - (pad + IC + 8) - 6;
    const name = el("text", { x: tx, y: p.y + (n.learned ? 20 : 28), "font-weight": 600 }, n.name);
    gEl.appendChild(name);
    if (n.learned) {
      // uma linha por skill: ícone do tipo e nome centralizados na mesma linha (cy), independente da fonte
      const SI = 11;
      [...new Set(n.learned)].forEach((s, i) => {
        const cy = p.y + 31 + i * SKL, u = skillIconUrl(s);
        if (u) gEl.appendChild(el("image", { href: u, x: tx, y: cy - SI / 2, width: SI, height: SI, class: "skicon" }));
        const off = u ? SI + 4 : 0;
        const sk = el("text", { x: tx + off, y: cy, "dominant-baseline": "central", class: "skill" }, (u ? "" : "+ ") + s);
        gEl.appendChild(sk);
        fit(sk, tw - off);
      });
    }
    fit(name, tw);
    if (n.final_abi != null) {
      svg.appendChild(el("text", { x: p.x + NW / 2, y: p.y + p.h + 14, "text-anchor": "middle", class: "lvl" }, t("node_final_abi", { x: n.final_abi })));
    }
    gEl.appendChild(el("title", {}, n.name + (n.learned ? "\n" + t("node_learns", { x: [...new Set(n.learned)].join(", ") }) : "")));
    svg.appendChild(gEl);
  }
  labels.forEach((t) => svg.appendChild(t));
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
if (params.toString()) history.replaceState(null, "", location.pathname);
saveDraft();
loadLists().then(() => { updateLinks(); renderBuilds(); });
