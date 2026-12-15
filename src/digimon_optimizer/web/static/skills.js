const GAME = "cyber_sleuth_ce";
const $ = (id) => document.getElementById(id);
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const STAGE = { baby: "Baby", in_training: "In-Training", rookie: "Rookie", champion: "Champion", ultimate: "Ultimate", mega: "Mega", ultra: "Ultra" };
const STORE = `dbo:skill-presets-v2:${GAME}`;
const OLD_STORE = `dbo:skill-presets:${GAME}`;  // formato antigo: {todos, fisico, magico, suporte}
let defaults = null, state = null, editing = null, skillNames = new Set(), last = null;
// state = {presets: [{id, name, skills}], default_atk, default_int}

const clone = (x) => JSON.parse(JSON.stringify(x));
const byId = (id) => state.presets.find((p) => p.id === id);
const newId = () => `p${Date.now().toString(36)}${Math.random().toString(36).slice(2, 6)}`;

function loadState() {
  try {
    const s = JSON.parse(localStorage.getItem(STORE));
    if (s && Array.isArray(s.presets) && s.presets.length) return s;
  } catch { /* ignora */ }
  try {  // migra os presets editados na versão antiga
    const o = JSON.parse(localStorage.getItem(OLD_STORE));
    if (o && typeof o === "object") {
      const s = clone(defaults);
      for (const p of s.presets) {
        if (o[p.id]) p.skills = [...new Set([...(o.todos || []), ...o[p.id]])];
      }
      return s;
    }
  } catch { /* ignora */ }
  return clone(defaults);
}

function fixDefaults() {
  // um padrão apagado volta para o padrão de fábrica, se ele ainda existir, ou para o primeiro preset
  const fallback = (k) => byId(defaults[k]) ? defaults[k] : state.presets[0].id;
  if (!byId(state.default_atk)) state.default_atk = fallback("default_atk");
  if (!byId(state.default_int)) state.default_int = fallback("default_int");
}

function saveState(msg) {
  fixDefaults();
  localStorage.setItem(STORE, JSON.stringify(state));
  $("preset-msg").textContent = msg || "Salvo neste navegador.";
  renderSelects();
  if (last) recommend();
}

function options(sel) {
  return state.presets.map((p) => `<option value="${esc(p.id)}"${p.id === sel ? " selected" : ""}>${esc(p.name)}</option>`).join("");
}

function renderSelects() {
  const cur = $("preset").value || "auto";
  $("preset").innerHTML = `<option value="auto">Automático (ATK x INT)</option>` + options(cur);
  if (cur !== "auto" && !byId(cur)) $("preset").value = "auto";
  $("default-atk").innerHTML = options(state.default_atk);
  $("default-int").innerHTML = options(state.default_int);
  if (!byId(editing)) editing = state.presets[0].id;
  $("edit-preset").innerHTML = options(editing);
  $("preset-name").value = byId(editing).name;
  $("del-preset").disabled = state.presets.length < 2;
  updateSide();
}

function updateSide() {
  const id = $("preset").value;
  const p = id === "auto" ? null : byId(id);
  const both = (p ? [p] : [byId(state.default_atk), byId(state.default_int)])
    .some((x) => x.skills.includes("Physical Drain") && x.skills.includes("Spirit Drain"));
  $("side-wrap").hidden = !both;
  $("preset-hint").textContent = id === "auto"
    ? `Pelo stat maior no nível máximo: ATK usa "${byId(state.default_atk).name}", INT usa "${byId(state.default_int).name}".`
    : `${p.skills.length} skill${p.skills.length === 1 ? "" : "s"} na lista.`;
}

function renderPresets() {
  const p = byId(editing);
  $("preset-lists").innerHTML = `
    <div class="preset">
      <ol class="plist">${p.skills.map((s, i, a) => `<li>
        <span>${esc(s)}</span>
        <span class="pbtns">
          <button type="button" data-act="up" data-i="${i}" ${i ? "" : "disabled"} aria-label="Subir ${esc(s)}">↑</button>
          <button type="button" data-act="down" data-i="${i}" ${i < a.length - 1 ? "" : "disabled"} aria-label="Descer ${esc(s)}">↓</button>
          <button type="button" data-act="del" data-i="${i}" aria-label="Remover ${esc(s)}">×</button>
        </span></li>`).join("")}</ol>
      ${p.skills.length ? "" : `<p class="muted">Nenhuma skill ainda.</p>`}
      <div class="row"><input list="skill-list" placeholder="Adicionar skill" aria-label="Adicionar skill em ${esc(p.name)}"><button type="button" data-act="add">+</button></div>
    </div>`;
}

$("preset-lists").addEventListener("click", (e) => {
  const b = e.target.closest("button"); if (!b) return;
  const l = byId(editing).skills, i = +b.dataset.i;
  if (b.dataset.act === "add") {
    const v = $("preset-lists").querySelector("input").value.trim();
    if (!skillNames.has(v)) { $("preset-msg").textContent = `Skill não encontrada: ${v}`; return; }
    if (!l.includes(v)) l.push(v);
  } else if (b.dataset.act === "del") l.splice(i, 1);
  else if (b.dataset.act === "up") [l[i - 1], l[i]] = [l[i], l[i - 1]];
  else if (b.dataset.act === "down") [l[i + 1], l[i]] = [l[i], l[i + 1]];
  renderPresets(); saveState();
  if (b.dataset.act === "add") $("preset-lists").querySelector("input").focus();
});
$("preset-lists").addEventListener("keydown", (e) => {
  if (e.key === "Enter" && e.target.tagName === "INPUT") { e.preventDefault(); e.target.nextElementSibling.click(); }
});
$("edit-preset").addEventListener("change", () => { editing = $("edit-preset").value; renderSelects(); renderPresets(); });
$("preset-name").addEventListener("change", () => {
  const v = $("preset-name").value.trim();
  if (!v) { $("preset-name").value = byId(editing).name; return; }
  byId(editing).name = v; saveState("Nome salvo.");
});
$("new-preset").addEventListener("click", () => {
  const p = { id: newId(), name: `Novo preset ${state.presets.length + 1}`, skills: [] };
  state.presets.push(p); editing = p.id;
  saveState("Preset criado. Dê um nome e adicione as skills."); renderPresets();
  $("preset-name").select();
});
$("dup-preset").addEventListener("click", () => {
  const src = byId(editing);
  const p = { id: newId(), name: `${src.name} (cópia)`, skills: [...src.skills] };
  state.presets.push(p); editing = p.id;
  saveState("Preset duplicado."); renderPresets();
  $("preset-name").select();
});
$("del-preset").addEventListener("click", () => {
  if (state.presets.length < 2) return;
  const p = byId(editing);
  if (!confirm(`Apagar o preset "${p.name}"?`)) return;
  state.presets = state.presets.filter((x) => x.id !== p.id);
  editing = state.presets[0].id;
  const was = p.id === state.default_atk ? "default_atk" : p.id === state.default_int ? "default_int" : null;
  fixDefaults();
  saveState(was ? `"${p.name}" apagado. Ele era o padrão para ${was === "default_atk" ? "ATK" : "INT"}, que voltou para "${byId(state[was]).name}".` : `"${p.name}" apagado.`);
  renderPresets();
});
$("default-atk").addEventListener("change", () => { state.default_atk = $("default-atk").value; saveState("Padrão para ATK salvo."); });
$("default-int").addEventListener("change", () => { state.default_int = $("default-int").value; saveState("Padrão para INT salvo."); });
$("reset-presets").addEventListener("click", () => {
  if (!confirm("Voltar aos presets padrão? Os presets que você criou ou editou serão apagados.")) return;
  state = clone(defaults); editing = state.presets[0].id;
  saveState("Presets padrão restaurados."); renderPresets();
});
$("preset").addEventListener("change", () => { updateSide(); if (last) recommend(); });
$("side").addEventListener("change", () => { if (last) recommend(); });
$("reco-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  await recommend();
  // no celular o resultado fica abaixo do formulário: rola até ele
  if (matchMedia("(max-width: 900px)").matches) $("reco-out").scrollIntoView({ block: "start" });
});

async function recommend() {
  const digimon = $("digimon").value.trim();
  if (!digimon) return;
  $("reco-status").hidden = false;
  $("reco-status").innerHTML = `<span class="spinner"></span>Calculando…`;
  const r = await fetch(`/api/${GAME}/recommend-skills`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ digimon, preset: $("preset").value, side: $("side").value, ...state }),
  });
  const d = await r.json();
  if (!r.ok) { $("reco-status").innerHTML = `Erro: ${esc(d.detail ?? r.statusText)}`; $("reco-result").hidden = true; return; }
  last = d;
  history.replaceState(null, "", `/skills?digimon=${encodeURIComponent(d.digimon)}`);
  render(d);
}

function render(d) {
  $("reco-status").hidden = true;
  const el = $("reco-result"); el.hidden = false;
  const lado = (x) => x === "fisico" ? "físico" : "mágico";
  const how = d.auto ? ` <span class="muted">(automático: ${d.guessed_side === "fisico" ? "ATK" : "INT"} maior)</span>` : "";
  const side = d.drain_by_side ? ` · dreno ${lado(d.side)}` : "";
  const row = (x) => {
    const how = x.own_level
      ? `<span class="learn">aprende sozinho no Nv ${x.own_level}</span>`
      : x.sources.length
        ? `herdar de: ${x.sources.map((s) => `<a href="/arvore#${encodeURIComponent(s.name)}">${esc(s.name)}</a> <span class="muted">(${STAGE[s.stage] || s.stage}, Nv ${s.level})</span>`).join(", ")}${x.source_count > x.sources.length ? ` <span class="muted">+${x.source_count - x.sources.length}</span>` : ""}`
        : `<span class="warn">nenhum Digimon ensina</span>`;
    return `<li><b>${esc(x.skill)}</b><br><small>${how}</small></li>`;
  };
  const eq = d.skills.filter((x) => x.equip), extra = d.skills.filter((x) => !x.equip);
  el.innerHTML = `
    <h2>${esc(d.digimon)} · ${esc(d.preset_name)}${how}${side}</h2>
    <p class="muted">${STAGE[d.stage] || d.stage} · no Nv ${d.max_level}: ATK ${d.atk}, INT ${d.int} · ${d.signature_skills} signature${d.signature_skills > 1 ? "s" : ""}, então sobram <b>${d.slots}</b> espaços de equipar.</p>
    <p class="jump"><a href="/arvore#${encodeURIComponent(d.digimon)}">Ver ${esc(d.digimon)} na árvore</a></p>
    <h3>Equipar (${eq.length})</h3>
    <ol class="reco">${eq.map(row).join("")}</ol>
    ${extra.length ? `<h3>Reserva (${extra.length})</h3><p class="muted">Não cabem equipadas junto com as de cima. Dá para aprender e trocar quando precisar.</p><ol class="reco" start="${eq.length + 1}">${extra.map(row).join("")}</ol>` : ""}
    <div class="row reco-actions">
      <button type="button" class="primary" id="to-opt">Usar as ${eq.length} skills de equipar no otimizador</button>
      ${extra.length ? `<button type="button" id="to-opt-all">Com as ${d.skills.length} (inclui reserva)</button>` : ""}
    </div>`;
  const go = (list) => location.href = `/otimizador?alvo=${encodeURIComponent(d.digimon)}&skills=${encodeURIComponent(list.map((x) => x.skill).join("|"))}`;
  $("to-opt").onclick = () => go(eq);
  if (extra.length) $("to-opt-all").onclick = () => go(d.skills);
}

(async function init() {
  const [sp, sk, def] = await Promise.all([
    fetch(`/api/${GAME}/species`).then((r) => r.json()),
    fetch(`/api/${GAME}/skills`).then((r) => r.json()),
    fetch(`/api/skill-presets`).then((r) => r.json()),
  ]);
  skillNames = new Set(sk);
  $("species-list").innerHTML = sp.map((s) => `<option value="${esc(s.name)}" label="${esc(s.name)} · ${STAGE[s.stage] || s.stage}"></option>`).join("");
  $("skill-list").innerHTML = sk.map((s) => `<option value="${esc(s)}">`).join("");
  defaults = def;
  state = loadState();
  editing = state.presets[0].id;
  renderSelects();
  renderPresets();
  const q = new URLSearchParams(location.search).get("digimon");
  if (q) { $("digimon").value = q; recommend(); }
})();
